"""
KYC (Know Your Customer) Router
Handles identity verification and document management.
"""
import logging
import os
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from datetime import datetime
from models import TokenData, UserRole
from routers.auth import get_current_user, get_super_admin

router = APIRouter(prefix="/api/v1/kyc", tags=["KYC"])
logger = logging.getLogger("lifecycle-kyc")

# Document storage directory
UPLOAD_DIR = os.getenv("KYC_UPLOAD_DIR", "./kyc_documents")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Allowed file types
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

def validate_file(file: UploadFile) -> bool:
    """Validate uploaded file"""
    # Check extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Check size (read first chunk to estimate)
    file.file.seek(0, 2)  # Seek to end
    size = file.file.tell()
    file.file.seek(0)  # Reset
    
    if size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE / 1024 / 1024}MB"
        )
    
    return True

def save_document(file: UploadFile, user_id: int, doc_type: str) -> str:
    """Save uploaded document securely"""
    validate_file(file)
    
    # Generate unique filename
    ext = os.path.splitext(file.filename)[1].lower()
    unique_filename = f"{user_id}_{doc_type}_{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    # Save file
    with open(file_path, "wb") as buffer:
        buffer.write(file.file.read())
    
    logger.info(f"Document saved: {unique_filename} for user_id={user_id}")
    return unique_filename


# In-memory mock DB for KYC submissions
submissions_db = {}

@router.post("/submit")
async def submit_kyc(
    id_document: UploadFile = File(..., description="Government-issued ID (front)"),
    id_document_back: Optional[UploadFile] = File(None, description="ID back side (optional)"),
    proof_of_address: UploadFile = File(..., description="Proof of address (utility bill, bank statement)"),
    selfie: UploadFile = File(..., description="Selfie with ID"),
    kyc_level: int = Form(1, description="KYC level: 1=Basic, 2=Advanced"),
    user: TokenData = Depends(get_current_user)
):
    """
    Submit KYC documents for verification
    """
    try:
        # Save documents
        documents = {
            "id_front": save_document(id_document, user.user_id, "id_front"),
            "proof_of_address": save_document(proof_of_address, user.user_id, "poa"),
            "selfie": save_document(selfie, user.user_id, "selfie")
        }
        
        if id_document_back:
            documents["id_back"] = save_document(id_document_back, user.user_id, "id_back")
        
        # Save to mock DB
        submission = {
            "user_id": user.user_id,
            "email": user.email, # Assuming available or ignored
            "kyc_level": kyc_level,
            "status": "PENDING",
            "documents": list(documents.keys()),
            "submitted_at": datetime.utcnow().isoformat(),
            "reviewed_at": None,
            "rejection_reason": None
        }
        submissions_db[user.user_id] = submission
        
        logger.info(f"KYC submitted by user_id={user.user_id}, level={kyc_level}")
        
        return {
            "message": "KYC documents submitted successfully",
            "status": "PENDING",
            "documents": list(documents.keys()),
            "submitted_at": submission["submitted_at"]
        }
        
    except Exception as e:
        logger.error(f"KYC submission error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to submit KYC documents")

@router.get("/document/{filename}")
async def get_document(
    filename: str,
    admin: TokenData = Depends(get_super_admin) # Keep admin check for document download
):
    """
    Download KYC document (SUPER_ADMIN only)
    """
    file_path = os.path.join(UPLOAD_DIR, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Document not found")
    
    return FileResponse(
        file_path,
        media_type="application/octet-stream",
        filename=filename
    )

# Admin endpoints (approve/reject/pending) removed - migrated to WebSocket

