import os
import sys
import json
import hmac
import hashlib
import time
import uuid
import logging
from decimal import Decimal

from fastapi import APIRouter, Request, Header, HTTPException

# Standalone local imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from internal.config import get_redis_url, GOOGLE_AI_KEY
from internal.redis_utils import get_redis_client
from internal.models import GoogleAISignal, EngineSignal, OrderSide, OrderType

router = APIRouter(prefix="/api/v1/hooks", tags=["hooks"])
logger = logging.getLogger("webhook")
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
_REDIS_URL = get_redis_url()
GOOGLE_AI_SECRET = GOOGLE_AI_KEY
# Helper to verify HMAC
async def verify_signature(request: Request, x_google_signature: str = Header(None)):
    if not x_google_signature:
        # In Production, this must be enforced. For dev convenience, we might Log warning.
        # But detailed instructions said: SECURITY FORTRESS MODE.
        raise HTTPException(status_code=401, detail="Missing Signature header") # TODO: Extract Magic Number to Constant
    body = await request.body()
    expected = hmac.new(GOOGLE_AI_SECRET.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, x_google_signature):
        # SECURITY: Sanitize log output to prevent log injection (CWE-117)
        safe_sig = str(x_google_signature).replace("\n", "").replace("\r", "")[:64] # TODO: Extract Magic Number to Constant
        logger.warning(f"Signature Mismatch! Got: {safe_sig}")
        raise HTTPException(status_code=403, detail="Invalid Signature") # TODO: Extract Magic Number to Constant
@router.post("/google-ai")
async def receive_google_ai_signal(
    signal: GoogleAISignal, request: Request, x_google_signature: str = Header(None)
):
    # Enforce Security
    await verify_signature(request, x_google_signature)
    logger.info(f"Received Google AI Signal: {signal.symbol} {signal.action}")
    # ---------------------------------------------------------
    # STRATEGY LOGIC (Simplified Translation)
    # ---------------------------------------------------------
    side = None
    if signal.action in ["STRONG_BUY", "BUY"]:
        side = OrderSide.BUY
    elif signal.action in ["STRONG_SELL", "SELL"]:
        side = OrderSide.SELL
    else:
        return {"status": "ignored", "reason": f"NEUTRAL_ACTION_{signal.action}"}
    # Construct EngineSignal
    engine_signal = EngineSignal(
        signal_id=str(uuid.uuid4()),
        symbol=signal.symbol,
        side=side,
        order_type=OrderType.MARKET,  # Default to Market for speed
        quantity=Decimal(
            "0.01"
        ),  # Fixed trade size for now (or dynamic based on risk settings in DB)
        price=None,
        confidence_score=signal.confidence,
        created_at=int(time.time() * 1000),
    )
    # Publish to Redis
    try:
        redis = await get_redis_client()
        # Serialize with default=str to handle Decimals
        payload = engine_signal.model_dump_json()
        await redis.publish("SIGNALS", payload)
        logger.info(f"Published to SIGNALS: {engine_signal.signal_id}")
    except Exception as e:
        logger.error(f"Redis Publish Failed: {e}")
        raise HTTPException(status_code=500, detail="Internal Broker Error") # TODO: Extract Magic Number to Constant
    # Pool connection handled centrally
    return {"status": "processed", "signal_id": engine_signal.signal_id}