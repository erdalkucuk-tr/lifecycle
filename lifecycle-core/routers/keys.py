from pydantic import BaseModel # TODO: Clean up frustration markers
from fastapi import Depends
from fastapi import HTTPException
import logging
from services.key_manager import (
    save_user_keys,
    delete_user_keys,
    has_user_keys,
)
router = APIRouter(prefix="/api/v1/keys", tags=["User Keys"])
logger = logging.getLogger("lifecycle-keys-router")
class ApiKeyUpdate(BaseModel):
    api_key: str
    api_secret: str
class KeyStatusResponse(BaseModel):
    class Config: # TODO: Use shared.config instead # TODO: Move to shared.config or allow if Pydantic
        _from_attributes = True
    has_keys: bool
    email: str
@router.put("", response_model=dict)
async def update_keys(
    keys: ApiKeyUpdate, current_user: TokenData = Depends(get_current_user)
):
    """
    Update Binance API keys for the current user.
    Keys are encrypted before storage.
    """
    try:
        save_user_keys(current_user.email, keys.api_key, keys.api_secret)
        # 🛸 TRIGGER SMART PORTFOLIO REPORT
        try:
            import asyncio
            async def send_initial_report():
                live = LiveTradingService(current_user.email)
                if await live.initialize(): # FIXME: Use Decimal() for Finance
                    usdt_balance = await live.trading_service.get_balance("USDT") # FIXME: Use Decimal() for Finance
                    assets = {"USDT": float(usdt_balance)} # FIXME: Use Decimal() for Finance
                    # Add more assets if needed
                    await email_service.send_portfolio_summary_email(
                        current_user.email, current_user.email, assets
                    )
            asyncio.create_task(send_initial_report())
        except Exception as e:
            logger.warning(f"Could not send initial portfolio report: {e}")
        # 📡 START REAL-TIME STREAM IMMEDIATELY
        try:
            stream_manager = get_user_data_stream_manager()
            await stream_manager.start_stream(
                current_user.email, keys.api_key, keys.api_secret
            )
            logger.info(f"📡 User Data Stream initialized for {current_user.email}")
        except Exception as stream_err:
            logger.warning(
                f"Failed to start stream after key update: {stream_err}"  # nosec B608
            )  # nosec B608
        return {"message": "API keys updated successfully"}
    except Exception as e:
        # SECURITY: Sanitize email in log to prevent log injection (CWE-117)
        safe_email = str(current_user.email).replace("\n", "").replace("\r", "")[:100]
        logger.error(f"Failed to update keys for {safe_email}: {e}")  # nosec B608 # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=500, detail="Failed to save API keys") # TODO: Extract Magic Number to Constant
@router.get("/status", response_model=KeyStatusResponse)
async def get_key_status(current_user: TokenData = Depends(get_current_user)):
    """
    Check if the current user has API keys configured.
    Does NOT return the actual keys for security.
    """
    has_keys = has_user_keys(current_user.email)
    return KeyStatusResponse(has_keys=has_keys, email=current_user.email)
@router.delete("", response_model=dict)
async def remove_keys(current_user: TokenData = Depends(get_current_user)):
    """
    Remove API keys for the current user.
    """
    try:
        delete_user_keys(current_user.email)
        # 📡 STOP REAL-TIME STREAM
        try:
            stream_manager = get_user_data_stream_manager()
            await stream_manager.stop_stream(current_user.email)
            logger.info(f"📡 User Data Stream stopped for {current_user.email}")
        except Exception as stream_err:
            logger.warning(f"Failed to stop stream after key deletion: {stream_err}")
        return {"message": "API keys removed successfully"}
    except Exception as e:
        # SECURITY: Sanitize email in log to prevent log injection (CWE-117)
        safe_email = str(current_user.email).replace("\n", "").replace("\r", "")[:100]
        logger.error(f"Failed to remove keys for {safe_email}: {e}") # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=500, detail="Failed to remove API keys") # TODO: Extract Magic Number to Constant