from typing import Any
from typing import Dict
from typing import Optional
from pydantic import BaseModel
from fastapi import HTTPException, APIRouter, Query, Request
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🏛️ LIFECYCLE PARAMETER ADMIN API                          ║
║                    Merkezi Parametre Yönetim Endpoint'leri                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from datetime import datetime
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from internal.config import (
    ParameterService,
    ALL_PARAMETERS,
    PARAMETER_SUMMARY,
    get_immutable_parameters,
    ParameterCategory,
)
router = APIRouter(prefix="/parameters", tags=["parameters"])
# =============================================================================
# PYDANTIC MODELS
# =============================================================================
class ParameterUpdateRequest(BaseModel):
    value: Any
    reason: Optional[str] = None
class BulkUpdateRequest(BaseModel):
    updates: Dict[str, Any]
    reason: Optional[str] = None
class SnapshotCreateRequest(BaseModel):
    name: str
    description: Optional[str] = None
class UserOverrideRequest(BaseModel):
    user_id: int
    parameter_key: str
    value: Any
    expires_at: Optional[datetime] = None
class ParameterResponse(BaseModel):
    class Config: # TODO: Use shared.config instead # TODO: Move to shared.config or allow if Pydantic
        _from_attributes = True
    key: str
    value: Any
    category: str
    data_type: str
    description: Optional[str]
    unit: Optional[str]
    is_immutable: bool
    min_value: Optional[float]
    max_value: Optional[float]
    version: int
    updated_at: Optional[str]
# =============================================================================
# READ ENDPOINTS
# =============================================================================
@router.get("/summary")
async def get_parameter_summary():
    """Parametre özeti - kategori bazlı sayılar"""
    return {
        "summary": PARAMETER_SUMMARY,
        "total_parameters": len(ALL_PARAMETERS),
        "categories": [c.value for c in ParameterCategory],
    }
@router.get("/all")
async def get_all_parameters():
    """Tüm parametreleri getir"""
    return await ParameterService.get_all()
@router.get("/category/{category}")
async def get_parameters_by_cat(category: str):
    """Kategoriye göre parametreleri getir"""
    try:
        _cat = ParameterCategory(category)
    except ValueError:
        raise HTTPException(400, f"Invalid category: {category}") # TODO: Extract Magic Number to Constant
    
    return await ParameterService.get_by_category(category)
@router.get("/immutable")
async def get_immutable_params():
    """DNA (immutable) parametrelerini getir"""
    return {k: v.value for k, v in get_immutable_parameters().items()}
@router.get("/{key}")
async def get_parameter(key: str):
    """Tek bir parametrenin detaylarını getir"""
    info = await ParameterService.get_parameter_info(key)
    if not info:
        raise HTTPException(404, f"Parameter not found: {key}") # TODO: Extract Magic Number to Constant
    return info
@router.get("/{key}/history")
async def get_parameter_history(
    key: str,
    limit: int = Query(50, ge=1, le=500), # TODO: Extract Magic Number to Constant
):
    """Parametre değişiklik geçmişini getir"""
    history = await ParameterService.get_history(key, limit)
    return {"key": key, "history": history}
# =============================================================================
# WRITE ENDPOINTS
# =============================================================================
@router.put("/{key}")
async def update_parameter(
    key: str,
    request: ParameterUpdateRequest,
    req: Request,
    user_id: int = Query(..., description="Admin user ID"),
):
    """Parametre değerini güncelle"""
    ip = req.client.host if req.client else None
    
    success, message = await ParameterService.set(
        key=key,
        value=request.value,
        user_id=user_id,
        reason=request.reason,
        ip_address=ip,
    )
    
    if not success:
        raise HTTPException(400, message) # TODO: Extract Magic Number to Constant
    
    return {"success": True, "key": key, "new_value": request.value}
@router.post("/bulk-update")
async def bulk_update_parameters(
    request: BulkUpdateRequest,
    user_id: int = Query(..., description="Admin user ID"),
):
    """Birden fazla parametreyi güncelle"""
    success_count, errors = await ParameterService.set_bulk(
        updates=request.updates,
        user_id=user_id,
        reason=request.reason,
    )
    
    return {
        "success_count": success_count,
        "error_count": len(errors),
        "errors": errors,
    }
# =============================================================================
# ROLLBACK & SNAPSHOT ENDPOINTS
# =============================================================================
@router.post("/{key}/rollback")
async def rollback_parameter(
    key: str,
    to_version: int = Query(..., ge=1),
    user_id: int = Query(..., description="Admin user ID"),
):
    """Parametreyi belirli bir versiyona geri al"""
    success, message = await ParameterService.rollback(
        key=key,
        to_version=to_version,
        user_id=user_id,
    )
    
    if not success:
        raise HTTPException(400, message) # TODO: Extract Magic Number to Constant
    
    return {"success": True, "key": key, "rolled_back_to": to_version}
@router.post("/snapshots")
async def create_snapshot(
    request: SnapshotCreateRequest,
    user_id: int = Query(..., description="Admin user ID"),
):
    """Mevcut konfigürasyonun snapshot'ını oluştur"""
    snapshot_id = await ParameterService.create_snapshot(
        name=request.name,
        description=request.description,
        user_id=user_id,
    )
    
    return {"success": True, "snapshot_id": snapshot_id}
@router.post("/snapshots/{snapshot_id}/restore")
async def restore_snapshot(
    snapshot_id: int,
    user_id: int = Query(..., description="Admin user ID"),
):
    """Snapshot'tan konfigürasyonu geri yükle"""
    success, message = await ParameterService.restore_snapshot(
        snapshot_id=snapshot_id,
        user_id=user_id,
    )
    
    if not success:
        raise HTTPException(400, message) # TODO: Extract Magic Number to Constant
    
    return {"success": True, "restored_from": snapshot_id}
# =============================================================================
# USER OVERRIDE ENDPOINTS
# =============================================================================
@router.post("/user-overrides")
async def set_user_override(request: UserOverrideRequest):
    """Kullanıcı için parametre override'ı ayarla"""
    success, message = await ParameterService.set_user_override(
        user_id=request.user_id,
        key=request.parameter_key,
        value=request.value,
        expires_at=request.expires_at,
    )
    
    if not success:
        raise HTTPException(400, message) # TODO: Extract Magic Number to Constant
    
    return {"success": True}
@router.get("/user-overrides/{user_id}/{key}")
async def get_user_value(user_id: int, key: str):
    """Kullanıcı için parametre değerini getir"""
    value = await ParameterService.get_user_value(user_id, key)
    return {"user_id": user_id, "key": key, "value": value}
# =============================================================================
# INTEGRITY CHECK
# =============================================================================
@router.get("/dna/verify")
async def verify_dna_integrity():
    """DNA parametrelerinin bütünlüğünü doğrula"""
    is_valid, errors = await ParameterService.verify_dna_integrity()
    
    return {
        "is_valid": is_valid,
        "errors": errors,
        "dna_count": len(get_immutable_parameters()),
    }
# =============================================================================
# EXPORT
# =============================================================================
@router.get("/export/json")
async def export_parameters_json():
    """Tüm parametreleri JSON olarak export et"""
    params = await ParameterService.get_all()
    return params
@router.get("/export/definitions")
async def export_parameter_definitions():
    """Parametre tanımlarını export et (metadata dahil)"""
    return {
        key: {
            "value": param.value,
            "category": param.category.value,
            "data_type": param.data_type.value,
            "description": param.description,
            "unit": param.unit,
            "is_immutable": param.is_immutable,
            "min_value": param.min_value,
            "max_value": param.max_value,
        }
        for key, param in ALL_PARAMETERS.items()
    }