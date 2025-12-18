"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                        LIVE TRADING ROUTER                                   ║
║           Real Order Execution via Binance API                               ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Endpoints:                                                                  ║
║  - GET  /live/balance      - Get real Binance balance                        ║
║  - GET  /live/positions    - Get real positions                              ║
║  - POST /live/order        - Place a real order                              ║
║  - GET  /live/orders       - Get open orders                                 ║
║  - DELETE /live/order/{id} - Cancel an order                                 ║
║  - GET  /live/test         - Test API connection                             ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Literal
from decimal import Decimal
import os
import json
import logging
logger = logging.getLogger("live-trading")

from services.binance_trading import BinanceTradingService, BinanceFuturesService
from services.encryption import get_encryption_service
from constants import LIVE_TRADING_SAFE_MODE, SAFE_MODE_MAX_ORDER_USDT

router = APIRouter(prefix="/api/v1/live", tags=["Live Trading"])

# =============================================================================
# DATA MODELS
# =============================================================================
class OrderRequest(BaseModel):
    symbol: str
    side: Literal["BUY", "SELL"]
    order_type: Literal["MARKET", "LIMIT"]
    quantity: Optional[float] = None
    quote_order_qty: Optional[float] = None  # For buying with USDT amount
    price: Optional[float] = None  # Required for LIMIT orders
    stop_price: Optional[float] = None
    take_profit_price: Optional[float] = None
    market_type: str = "spot"


class OrderResponse(BaseModel):
    success: bool
    order_id: Optional[int] = None
    message: str
    details: Optional[dict] = None


# =============================================================================
# HELPER: Get Binance Service
# =============================================================================
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
KEYS_FILE = os.path.join(DATA_DIR, "exchange_keys.json")


def _load_keys() -> dict:
    """Load exchange keys from file."""
    if os.path.exists(KEYS_FILE):
        with open(KEYS_FILE, "r") as f:
            return json.load(f)
    return {}


def get_binance_service(market_type: str = "spot") -> BinanceTradingService:
    """Get authenticated Binance trading service."""
    keys = _load_keys()
    
    # Find active Binance key
    binance_key = None
    for key_id, key_data in keys.items():
        if key_data.get("exchange") == "binance" and key_data.get("is_active", True):
            binance_key = key_data
            break
    
    if not binance_key:
        raise HTTPException(status_code=400, detail="No active Binance API key configured")
    
    # Decrypt keys
    try:
        api_key = get_encryption_service().decrypt(binance_key["api_key"])
        api_secret = get_encryption_service().decrypt(binance_key["api_secret"])
    except Exception as e:
        logger.error(f"Failed to decrypt Binance API keys: {e}")
        raise HTTPException(status_code=500, detail="Failed to decrypt API keys")
    
    if market_type == "futures":
        from services.binance_trading import BinanceFuturesService
        return BinanceFuturesService(api_key, api_secret)
        
    return BinanceTradingService(api_key, api_secret)


# =============================================================================
# ENDPOINTS
# =============================================================================
@router.get("/test")
async def test_connection():
    """Test Binance API connection."""
    try:
        service = get_binance_service()
        success = await service.test_connection()
        
        if success:
            balance = await service.get_balance("USDT")
            return {
                "status": "connected",
                "message": "Binance API connection successful",
                "usdt_balance": float(balance)
            }
        else:
            return {
                "status": "failed",
                "message": "Binance API connection failed"
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Binance connection test failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/balance")
async def get_balance():
    """Get all non-zero balances from Binance."""
    try:
        service = get_binance_service()
        balances = await service.get_all_balances()
        
        # Convert Decimal to float for JSON serialization
        result = {}
        for asset, balance_info in balances.items():
            result[asset] = {
                "free": float(balance_info["free"]),
                "locked": float(balance_info["locked"]),
                "total": float(balance_info["total"])
            }
        
        return {
            "success": True,
            "balances": result
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get balance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/positions")
async def get_positions(market_type: str = "spot"):
    """Get all current positions with unrealized P&L."""
    try:
        service = get_binance_service(market_type)
        positions = await service.get_positions()
        
        result = []
        for pos in positions:
            result.append({
                "symbol": pos.symbol,
                "quantity": float(pos.quantity),
                "avg_entry_price": float(pos.avg_entry_price),
                "current_price": float(pos.current_price),
                "unrealized_pnl": float(pos.unrealized_pnl),
                "unrealized_pnl_pct": float(pos.unrealized_pnl_pct),
                "leverage": pos.leverage
            })
        
        return {
            "success": True,
            "positions": result
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get positions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/order")
async def place_order(order: OrderRequest) -> OrderResponse:
    """Place a real order on Binance."""
    try:
        service = get_binance_service(order.market_type)
        
        # --- SAFE MODE CHECK ---
        if LIVE_TRADING_SAFE_MODE:
            estimated_value = 0.0
            
            if order.quote_order_qty:
                estimated_value = float(order.quote_order_qty)
            elif order.price and order.quantity:
                estimated_value = float(order.price) * float(order.quantity)
            elif order.order_type == "MARKET" and order.quantity:
                # Need current price for check
                ticker = await service.get_ticker_price(order.symbol.upper())
                estimated_value = float(ticker) * float(order.quantity)
                
            if estimated_value > SAFE_MODE_MAX_ORDER_USDT:
                raise HTTPException(
                    status_code=400, 
                    detail=f"SAFETY GUARD: Order value (${estimated_value:.2f}) exceeds SAFE_MODE limit (${SAFE_MODE_MAX_ORDER_USDT})"
                )
        # -----------------------
        
        if order.market_type == "futures":
            # Call Futures specific order placement
             if isinstance(service, BinanceFuturesService): # Runtime check
                result = await service.place_futures_order(
                    symbol=order.symbol.upper(),
                    side=order.side,
                    position_side="BOTH", # Assuming One-Way Mode for now
                    quantity=Decimal(str(order.quantity)),
                    order_type=order.order_type,
                    price=Decimal(str(order.price)) if order.price else None
                )
             else:
                 raise HTTPException(status_code=500, detail="Service type mismatch for Futures")

        # Spot Logic
        elif order.order_type == "MARKET":
            if order.side == "BUY" and order.quote_order_qty:
                # Buy with USDT amount
                result = await service.place_market_order(
                    symbol=order.symbol.upper(),
                    side="BUY",
                    quantity=Decimal("0"),  # Not used
                    quote_order_qty=Decimal(str(order.quote_order_qty))
                )
            else:
                result = await service.place_market_order(
                    symbol=order.symbol.upper(),
                    side=order.side,
                    quantity=Decimal(str(order.quantity))
                )
        elif order.order_type == "LIMIT":
            if not order.price:
                raise HTTPException(status_code=400, detail="Price required for LIMIT orders")
            result = await service.place_limit_order(
                symbol=order.symbol.upper(),
                side=order.side,
                quantity=Decimal(str(order.quantity)),
                price=Decimal(str(order.price))
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported order type: {order.order_type}")
        
        return OrderResponse(
            success=True,
            order_id=result.order_id,
            message=f"{order.side} {order.order_type} order placed successfully",
            details={
                "symbol": result.symbol,
                "side": result.side,
                "status": result.status,
                "executed_qty": float(result.executed_qty),
                # Futures might return 'updateTime' instead of time in standard dict
                "avg_price": float(result.avg_price) if hasattr(result, 'avg_price') else 0.0
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to place order: {e}")
        return OrderResponse(
            success=False,
            message=str(e)
        )


@router.get("/orders")
async def get_open_orders(symbol: Optional[str] = None, market_type: str = "spot"):
    """Get all open orders."""
    try:
        service = get_binance_service(market_type)
        raw_orders = await service.get_open_orders(symbol.upper() if symbol else None)
        
        # Map to standard format
        orders = []
        for o in raw_orders:
            orders.append({
                "order_id": o.get("orderId"),
                "symbol": o.get("symbol"),
                "side": o.get("side"),
                "order_type": o.get("type"),
                "price": float(o.get("price", 0)),
                "quantity": float(o.get("origQty", 0)),
                "executed_qty": float(o.get("executedQty", 0)),
                "status": o.get("status"),
                "time": o.get("time")
            })
        
        return {
            "success": True,
            "orders": orders
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get open orders: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/order/{symbol}/{order_id}")
async def cancel_order(symbol: str, order_id: int, market_type: str = "spot"):
    """Cancel an open order."""
    try:
        service = get_binance_service(market_type)
        result = await service.cancel_order(symbol.upper(), order_id)
        
        
        return {
            "success": True,
            "message": "Order cancelled successfully",
            "details": result
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cancel order: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stop-loss")
async def place_stop_loss(symbol: str, quantity: float, stop_price: float, limit_price: Optional[float] = None):
    """Place a stop-loss order."""
    try:
        service = get_binance_service()
        result = await service.place_stop_loss_order(
            symbol=symbol.upper(),
            quantity=Decimal(str(quantity)),
            stop_price=Decimal(str(stop_price)),
            limit_price=Decimal(str(limit_price)) if limit_price else None
        )
        
        return {
            "success": True,
            "order_id": result.order_id,
            "message": "Stop-loss order placed successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to place stop-loss: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/take-profit")
async def place_take_profit(symbol: str, quantity: float, stop_price: float, limit_price: Optional[float] = None):
    """Place a take-profit order."""
    try:
        service = get_binance_service()
        result = await service.place_take_profit_order(
            symbol=symbol.upper(),
            quantity=Decimal(str(quantity)),
            stop_price=Decimal(str(stop_price)),
            limit_price=Decimal(str(limit_price)) if limit_price else None
        )
        
        return {
            "success": True,
            "order_id": result.order_id,
            "message": "Take-profit order placed successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to place take-profit: {e}")
        raise HTTPException(status_code=500, detail=str(e))
