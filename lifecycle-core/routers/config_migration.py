from fastapi import APIRouter
from fastapi import Depends
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    CONFIG MIGRATION API ROUTER                               ║
║                    Legacy Constants → Central Config Migration               ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from typing import Dict, Any, List
import logging
logger = logging.getLogger("config_migration_router")
router = APIRouter(prefix="/api/v1/config-migration", tags=["Config Migration"])
@router.get("/scan")
async def scan_legacy_imports(
    migration_service=Depends(get_config_migration_service),
) -> Dict[str, Any]:
    """
    Sistemdeki eski constants import'larını tarar
    Returns:
        - legacy_files: List[dict] (migration gereken dosyalar)
        - migrated_files: List[dict] (zaten migrate edilmiş)
        - migration_progress: float (0-100)
    """
    try:
        result = await migration_service.scan_legacy_imports()
        return result
    except Exception as e:
        logger.error(f"Legacy imports scan error: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/validate")
async def validate_central_config(
    migration_service=Depends(get_config_migration_service),
) -> Dict[str, Any]:
    """
    Merkezi config kullanımını doğrular
    Returns:
        - config_adapter_status: dict
        - central_config_status: dict
        - service_integration: dict
        - validation_errors: List[str]
    """
    try:
        result = await migration_service.validate_central_config_usage()
        return result
    except Exception as e:
        logger.error(f"Central config validation error: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/report")
async def generate_migration_report(
    migration_service=Depends(get_config_migration_service),
) -> Dict[str, Any]:
    """
    Kapsamlı migration raporu oluşturur
    Returns:
        - migration_summary: dict
        - legacy_imports: List[dict]
        - migrated_files: List[dict]
        - validation: dict
        - recommendations: List[dict]
    """
    try:
        result = await migration_service.generate_migration_report()
        return result
    except Exception as e:
        logger.error(f"Migration report generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/suggestions/{file_path:path}")
async def get_migration_suggestions(
    file_path: str, migration_service=Depends(get_config_migration_service)
) -> List[Dict[str, str]]:
    """
    Belirli bir dosya için migration önerileri
    Args:
        file_path: Dosya yolu
    Returns:
        - List[dict] migration önerileri
    """
    try:
        result = await migration_service.get_migration_suggestions(file_path)
        return result
    except Exception as e:
        logger.error(f"Migration suggestions error for {file_path}: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/status")
async def get_migration_status() -> Dict[str, Any]:
    """
    Migration sisteminin genel durumu
    Returns:
        - migration_active: bool
        - central_config_loaded: bool
        - legacy_imports_count: int
        - migration_progress: float
    """
    try:
        # Quick status check - Central config is always loaded now
        central_loaded = True  # Central config is the default now
        status = {
            "migration_active": True,
            "central_config_loaded": central_loaded,
            "migration_system_available": True,
            "status": "active" if central_loaded else "needs_attention",
        }
        return status
    except Exception as e:
        logger.error(f"Migration status error: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
