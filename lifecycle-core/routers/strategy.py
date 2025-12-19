from fastapi import APIRouter, HTTPException, Request
from services.strategy_ema import run_vectorized_strategy
from models import EngineSignal, OrderSide, OrderType
import uuid
import time
import json

router = APIRouter(prefix="/api/v1/strategy", tags=["strategy"])

@router.get("/check")
async def check_strategy(request: Request, symbol: str = "BTC/USDT", execute: bool = False):
    """
    Manually triggers the strategy engine for a specific symbol.
    Returns the calculated Confidence Score.
    """
    try:
        score = await run_vectorized_strategy(symbol)
        
        action = "NEUTRAL"
        side = None
        if score >= 0.7:
             action = "BUY"
             side = OrderSide.BUY
        elif score <= 0.3:
             action = "SELL"
             side = OrderSide.SELL
             
        signal_data = None
        if execute and side:
            # Normalize Confidence for Risk Guard (which expects > 0.6 for validity)
            # Strategy returns 0.0-1.0 (0=Strong Sell, 1=Strong Buy)
            # For BUY: Use score directly (e.g., 0.8)
            # For SELL: Invert score (e.g., 0.2 becomes 0.8)
            final_confidence = score if side == OrderSide.BUY else (1.0 - score)

            # Create Engine Signal
            signal = EngineSignal(
                signal_id=str(uuid.uuid4()),
                symbol=symbol,
                side=side,
                order_type=OrderType.MARKET,
                quantity=None, # Engine calculates or defaults
                price=None,
                confidence_score=final_confidence,
                created_at=int(time.time())
            )
            
            # Serialize
            signal_json = signal.model_dump_json()
            
            # Publish to Redis
            if hasattr(request.app.state, 'redis'):
                 await request.app.state.redis.publish("SIGNALS", signal_json)
                 signal_data = json.loads(signal_json)
            else:
                 raise HTTPException(status_code=503, detail="Redis connection not available")
             
        return {
            "symbol": symbol,
            "confidence_score": score,
            "suggested_action": action,
            "executed": (execute and side is not None),
            "signal_payload": signal_data,
            "strategy": "EMA_CROSS_RSI"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
