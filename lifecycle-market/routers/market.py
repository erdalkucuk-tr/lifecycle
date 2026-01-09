from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import sys
import os

# Ensure local imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from services.market_data_service import get_market_data_service

router = APIRouter(prefix="/api/v1/market", tags=["Market Data"])

@router.get("/ticker")
async def get_ticker(symbol: str):
    """Get 24hr ticker stats for a symbol."""
    service = get_market_data_service()
    data = await service.get_ticker(symbol.upper())
    if not data:
        raise HTTPException(status_code=404, detail="Symbol not found or exchange error")
    return data

@router.get("/price")
async def get_price(symbol: str):
    """Get current price for a symbol."""
    service = get_market_data_service()
    price = await service.get_price(symbol.upper())
    return {"symbol": symbol.upper(), "price": price}

@router.get("/klines")
async def get_klines(symbol: str, interval: str = "1h", limit: int = 100):
    """Get klines (candlesticks)."""
    service = get_market_data_service()
    data = await service.get_klines(symbol.upper(), interval, limit)
    return data

@router.get("/depth")
async def get_depth(symbol: str, limit: int = 10):
    """Get order book depth."""
    service = get_market_data_service()
    data = await service.get_order_book(symbol.upper(), limit)
    return data
