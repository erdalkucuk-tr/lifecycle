from fastapi import APIRouter, HTTPException, BackgroundTasks, Request
from pydantic import BaseModel
from typing import Optional, Dict, Any
import logging
import sys
import os

# Ensure local imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from services.execution_engine import get_execution_engine

router = APIRouter(prefix="/api/v1/order", tags=["executor"])
logger = logging.getLogger("executor-router")

class OrderRequest(BaseModel):
    symbol: str
    side: str
    order_type: str
    quantity: Optional[str] = None
    quote_order_qty: Optional[str] = None
    price: Optional[str] = None
    stop_price: Optional[str] = None
    client_order_id: Optional[str] = None
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    keys_encrypted: bool = False
    is_futures: bool = False
    ai_score: Optional[float] = None
    user_id: Optional[str] = None

@router.post("")
async def execute_order(request: Request):
    """
    Execute an order. Accepts generic JSON payload to match flexible client needs.
    """
    try:
        payload = await request.json()
        engine = get_execution_engine()
        result = await engine.execute_order(payload)
        
        if result.get("status") == "failed":
             raise HTTPException(status_code=400, detail=result.get("error", "Unknown error"))
             
        return result
    except Exception as e:
        logger.error(f"Execution request failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/cancel")
async def cancel_order(request: Request):
    """
    Cancel an order.
    """
    try:
        payload = await request.json()
        engine = get_execution_engine()
        result = await engine.cancel_order(payload)
        return result
    except Exception as e:
        logger.error(f"Cancel request failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
