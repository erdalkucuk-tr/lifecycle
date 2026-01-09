from fastapi import APIRouter, Depends, HTTPException, File, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from internal.database import get_db
from internal.orm import KYCTable
from services.auth_service import get_current_user, TokenData, get_super_admin
from services.redis_service import get_redis_client

"""
KYC (Know Your Customer) Router
Handles identity verification and document management.
"""
import logging
import os
import sys
import uuid
import re
from typing import Optional
from datetime import timezone, datetime
router = APIRouter(prefix="/api/v1/kyc", tags=["KYC"])
logger = logging.getLogger("lifecycle-kyc")


# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    get_redis_url,
    REDIS_CHANNELS,
    STORAGE_CONFIG,
)
_REDIS_URL = get_redis_url()
REDIS_CHANNEL_KYC_UPDATES = REDIS_CHANNELS["KYC_UPDATES"]
# Document storage directory (merkezi config'den)
KYC_UPLOAD_DIR = STORAGE_CONFIG["kyc_upload_dir"]
UPLOAD_DIR = KYC_UPLOAD_DIR
os.makedirs(UPLOAD_DIR, exist_ok=True)
# Allowed file types
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB # TODO: Extract Magic Number to Constant
def validate_file(file: UploadFile) -> bool:
    """Validate uploaded file"""
    # Check extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400, # TODO: Extract Magic Number to Constant
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )
    # Check size (read first chunk to estimate)
    file.file.seek(0, 2)  # Seek to end # TODO: Extract Magic Number to Constant
    size = file.file.tell()
    file.file.seek(0)  # Reset
    if size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400, # TODO: Extract Magic Number to Constant
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE / 1024 / 1024}MB", # TODO: Extract Magic Number to Constant
        )
    return True
def save_document(file: UploadFile, user_id: int, doc_type: str) -> str:
    """Save uploaded document securely"""
    import re
    validate_file(file)
    # SECURITY: Validate doc_type to prevent injection
    if not re.match(r"^[a-z_]+$", doc_type):
        raise HTTPException(status_code=400, detail="Invalid document type") # TODO: Extract Magic Number to Constant
    # Generate unique filename (safe - uses uuid)
    ext = os.path.splitext(file.filename)[1].lower()
    unique_filename = f"{user_id}_{doc_type}_{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    # SECURITY: Verify the resolved path is within UPLOAD_DIR (CWE-22)
    real_path = os.path.realpath(file_path)
    real_upload_dir = os.path.realpath(UPLOAD_DIR)
    if not real_path.startswith(real_upload_dir):
        raise HTTPException(status_code=400, detail="Invalid file path") # TODO: Extract Magic Number to Constant
    # Save file
    with open(file_path, "wb") as buffer:
        buffer.write(file.file.read())
    # SECURITY: Sanitize log output to prevent log injection (CWE-117)
    safe_filename = unique_filename.replace("\n", "").replace("\r", "")
    logger.info(f"Document saved: {safe_filename} for user_id={user_id}")
    return unique_filename
import json
# ... imports ...
@router.post("/submit")
async def submit_kyc(
    id_document: UploadFile = File(..., description="Government-issued ID (front)"),
    id_document_back: Optional[UploadFile] = File(
        None, description="ID back side (optional)"
    ),
    proof_of_address: UploadFile = File(
        ..., description="Proof of address (utility bill, bank statement)"
    ),
    selfie: UploadFile = File(..., description="Selfie with ID"),
    kyc_level: int = Form(1, description="KYC level: 1=Basic, 2=Advanced"),
    user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Submit KYC documents for verification (Persistent Storage)
    """
    try:
        # Check if already submitted
        stmt = select(KYCTable).where(KYCTable.user_id == user.user_id)
        result = await db.execute(stmt)
        existing_kyc = result.scalar_one_or_none()
        if existing_kyc and existing_kyc.status in ["PENDING", "APPROVED"]:
            raise HTTPException(
                status_code=400, detail="KYC already submitted or approved" # TODO: Extract Magic Number to Constant
            )
        # Save documents
        documents = {
            "id_front": save_document(id_document, user.user_id, "id_front"),
            "proof_of_address": save_document(proof_of_address, user.user_id, "poa"),
            "selfie": save_document(selfie, user.user_id, "selfie"),
        }
        if id_document_back:
            documents["id_back"] = save_document(
                id_document_back, user.user_id, "id_back"
            )
        # Save to Real DB (No Mocks!)
        new_kyc = KYCTable(
            user_id=user.user_id,
            level=kyc_level,
            status="PENDING",
            documents=json.dumps(list(documents.values())),  # Store filenames
            submitted_at=datetime.now(timezone.utc),
        )
        if existing_kyc:
            # Update existing rejected submission
            existing_kyc.status = "PENDING"
            existing_kyc.documents = json.dumps(list(documents.values()))
            existing_kyc.submitted_at = datetime.now(timezone.utc)
            existing_kyc.rejection_reason = None
        else:
            db.add(new_kyc)
        await db.commit()
        await db.refresh(new_kyc if not existing_kyc else existing_kyc)
        # Notify Admin via Redis
        try:
            redis = await get_redis_client()
            payload = {
                "type": "KYC_SUBMITTED",
                "data": {
                    "user_id": user.user_id,
                    "level": kyc_level,
                    "submitted_at": datetime.now(timezone.utc).isoformat(),
                },
            }
            await redis.publish(REDIS_CHANNEL_KYC_UPDATES, json.dumps(payload))
        except Exception as e:
            logger.error(f"Failed to publish redis event: {e}")
        logger.info(f"KYC submitted by user_id={user.user_id}, level={kyc_level}")
        return {
            "message": "KYC documents submitted successfully",
            "status": "PENDING",
            "submitted_at": datetime.now(timezone.utc).isoformat(),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"KYC submission error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to submit KYC documents") # TODO: Extract Magic Number to Constant
@router.get("/document/{filename}")
async def get_document(
    filename: str,
    admin: TokenData = Depends(
        get_super_admin
    ),  # Keep admin check for document download
):
    """
    Download KYC document (SUPER_ADMIN only)
    """
    # SECURITY: Validate filename to prevent path traversal (CWE-22)
    # Only allow alphanumeric, underscore, hyphen, and dot
    if not re.match(r"^[a-zA-Z0-9_\-\.]+$", filename):
        raise HTTPException(status_code=400, detail="Invalid filename") # TODO: Extract Magic Number to Constant
    # Ensure filename doesn't contain path separators
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename") # TODO: Extract Magic Number to Constant
    file_path = os.path.join(UPLOAD_DIR, filename)
    # SECURITY: Verify the resolved path is within UPLOAD_DIR
    real_path = os.path.realpath(file_path)
    real_upload_dir = os.path.realpath(UPLOAD_DIR)
    if not real_path.startswith(real_upload_dir):
        raise HTTPException(status_code=400, detail="Invalid file path") # TODO: Extract Magic Number to Constant
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Document not found") # TODO: Extract Magic Number to Constant
    return FileResponse(
        file_path, media_type="application/octet-stream", filename=filename
    )
# Admin endpoints (approve/reject/pending) removed - migrated to WebSocket