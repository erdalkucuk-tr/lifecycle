from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import sys
import os

# Ensure local imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from services.trading_service import get_trading_service

router = APIRouter(prefix="/api/v1/trading", tags=["Trading"])

class OrderCreate(BaseModel):
    symbol: str
    side: str
    order_type: str = "MARKET"
    quantity: Optional[float] = None
    price: Optional[float] = None
    api_key: Optional[str] = None
    api_secret: Optional[str] = None

@router.post("/orders")
async def create_order(order: OrderCreate):
    """Create a new trade order."""
    service = get_trading_service()
    result = await service.create_order(order.model_dump())
    if result.get("status") == "failed":
        raise HTTPException(status_code=400, detail=result.get("error"))
    return result

@router.get("/orders")
async def list_orders(symbol: Optional[str] = None):
    """List recent orders."""
    service = get_trading_service()
    return await service.get_orders(symbol)

@router.get("/positions")
async def get_positions():
    """Get active positions."""
    service = get_trading_service()
    return await service.get_positions()
