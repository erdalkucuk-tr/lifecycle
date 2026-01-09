from fastapi import APIRouter
from fastapi import HTTPException
from decimal import Decimal
from pydantic import BaseModel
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
from typing import Optional, Literal
# Import services to fix NameErrors
# Also import key manager utils
try:
    from services.binance_trading import BinanceTradingService, BinanceFuturesService
    from services.key_manager import has_user_keys, get_user_keys
except ImportError:
    # Fallback/Mock if unavailable in some contexts
    class BinanceTradingService:
        def __init__(self, *args, **kwargs): pass
    class BinanceFuturesService:
        def __init__(self, *args, **kwargs): pass
    def has_user_keys(email): return False
    def get_user_keys(email): return None


from internal.config import (
    LIVE_TRADING_SAFE_MODE,
    SAFE_MODE_MAX_ORDER_USDT,
    SOVEREIGN_EMAIL,
    get_binance_credentials,
)

# Additional service imports
from services.live_trading import get_live_trading_service
from services.binance_keepalive import get_binance_keepalive

# Logging
import logging
logger = logging.getLogger(__name__)

# from constants import LIVE_TRADING_SAFE_MODE, SAFE_MODE_MAX_ORDER_USDT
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
    class Config: # TODO: Use shared.config instead
        _from_attributes = True
    success: bool
    order_id: Optional[int] = None
    message: str
    details: Optional[dict] = None
# =============================================================================
# HELPER: Get Binance Service
# =============================================================================
# from constants import SOVEREIGN_EMAIL
def get_binance_service(
    market_type: str = "spot", user_email: str = SOVEREIGN_EMAIL
) -> BinanceTradingService:
    """
    Get authenticated Binance trading service.
    Priority:
    1. User's encrypted keys from user_keys.json
    2. System-level keys from .env (BINANCE_API_KEY, BINANCE_SECRET_KEY)
    """
    # import constants
    api_key = None
    api_secret = None
    # Try user keys first
    if has_user_keys(user_email):
        keys = get_user_keys(user_email)
        if keys:
            api_key = keys["api_key"]
            api_secret = keys["api_secret"]
    # Fallback to system keys
    # Fallback to system keys (from central config)
    if not api_key or not api_secret:
        # import constants
        creds = get_binance_credentials()
        api_key = creds["api_key"]  # constants.BINANCE_API_KEY
        api_secret = creds["api_secret"]  # constants.BINANCE_API_SECRET
    if not api_key or not api_secret:
        raise HTTPException(
            status_code=400, # TODO: Extract Magic Number to Constant
            detail="No Binance API keys available. Configure in Settings or .env",
        )
    if market_type == "futures":
        return BinanceFuturesService(api_key, api_secret)
    return BinanceTradingService(api_key, api_secret)
# =============================================================================
# ENDPOINTS
# =============================================================================
@router.get("/test")
async def test_connection():
    """Test Binance API connection."""
    try:
        # Use LiveTradingService for consistent initialization logic
        service = get_live_trading_service(SOVEREIGN_EMAIL)
        success = await service.initialize()
        if success:
            # Check balance via the initialized service
            balance = await service.get_balance("USDT")
            return {
                "status": "connected",
                "message": "Binance API connection successful (LiveTradingService)",
                "usdt_balance": Decimal(str(balance)),
            }
        else:
            return {
                "status": "failed",
                "message": "Binance API connection failed during initialization",
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Binance connection test failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/status")
async def get_connection_status():
    """
    Get Binance API connection status.
    Bot durumundan BAĞIMSIZ - her zaman erişilebilir.
    """
    try:
        keepalive = get_binance_keepalive()
        status = keepalive.get_status()
        return {
            "success": True,
            "binance_connected": status["connected"],
            "last_check": status["last_check"],
            "spot_available": status["spot_available"],
            "futures_available": status["futures_available"],
            "message": "Binance API always connected (bot-independent)",
        }
    except Exception as e:
        logger.error(f"Failed to get connection status: {e}")
        return {"success": False, "binance_connected": False, "message": str(e)}
@router.get("/balance")
async def get_balance():
    """Get all non-zero balances from Binance (Aggregated)."""
    try:
        # Use LiveTradingService for aggregated view
        service = get_live_trading_service(SOVEREIGN_EMAIL)
        await service.initialize()
        balances = await service.get_all_balances()
        return {"success": True, "balances": balances}
    except Exception as e:
        logger.error(f"Failed to get balance: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/positions")
async def get_positions(force_refresh: bool = False):
    """Get all current positions (Aggregated Spot + Futures).
    
    Args:
        force_refresh: If True, bypass cache and fetch fresh data from Binance.
                      Use this after manual trades on Binance.com to see immediate updates.
    """
    try:
        service = get_live_trading_service(SOVEREIGN_EMAIL)
        await service.initialize()
        positions = await service.get_positions(force_refresh=force_refresh)
        return {"success": True, "positions": positions}
    except Exception as e:
        logger.error(f"Failed to get positions: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.post("/order")
async def place_order(order: OrderRequest) -> OrderResponse:
    """Place a real order on Binance."""
    try:
        service = get_binance_service(order.market_type)
        # --- SAFE MODE CHECK ---
        if LIVE_TRADING_SAFE_MODE:
            estimated_value = 0.0
            if order.quote_order_qty:
                estimated_value = Decimal(str(order.quote_order_qty))
            elif order.price and order.quantity:
                estimated_value = Decimal(str(order.price)) * Decimal(
                    str(order.quantity)
                )
            elif order.order_type == "MARKET" and order.quantity:
                # Need current price for check
                ticker = await service.get_ticker_price(order.symbol.upper()) # TODO: Add stop_loss parameter
                estimated_value = Decimal(str(ticker)) * Decimal(str(order.quantity))
            if estimated_value > SAFE_MODE_MAX_ORDER_USDT:
                raise HTTPException(
                    status_code=400, # TODO: Extract Magic Number to Constant
                    detail=f"SAFETY GUARD: Order value (${estimated_value:.2f}) exceeds SAFE_MODE limit (${SAFE_MODE_MAX_ORDER_USDT})",
                )
        # -----------------------
        if order.market_type == "futures":
            # Call Futures specific order placement
            if isinstance(service, BinanceFuturesService):  # Runtime check
                result = await service.place_futures_order( # TODO: Add stop_loss parameter
                    symbol=order.symbol.upper(), # TODO: Add stop_loss parameter
                    side=order.side,
                    position_side="BOTH",  # Assuming One-Way Mode for now
                    quantity=Decimal(str(order.quantity)),
                    order_type=order.order_type,
                    price=Decimal(str(order.price)) if order.price else None,
                )
            else:
                raise HTTPException(
                    status_code=500, detail="Service type mismatch for Futures" # TODO: Extract Magic Number to Constant
                )
        # Spot Logic
        elif order.order_type == "MARKET":
            if order.side == "BUY" and order.quote_order_qty:
                # Buy with USDT amount
                result = await service.place_market_order( # TODO: Add stop_loss parameter
                    symbol=order.symbol.upper(), # TODO: Add stop_loss parameter
                    side="BUY",
                    quantity=Decimal("0"),  # Not used
                    quote_order_qty=Decimal(str(order.quote_order_qty)),
                )
            else:
                result = await service.place_market_order( # TODO: Add stop_loss parameter
                    symbol=order.symbol.upper(), # TODO: Add stop_loss parameter
                    side=order.side,
                    quantity=Decimal(str(order.quantity)),
                )
        elif order.order_type == "LIMIT":
            if not order.price:
                raise HTTPException(
                    status_code=400, detail="Price required for LIMIT orders" # TODO: Extract Magic Number to Constant
                )
            result = await service.place_limit_order( # TODO: Add stop_loss parameter
                symbol=order.symbol.upper(), # TODO: Add stop_loss parameter
                side=order.side,
                quantity=Decimal(str(order.quantity)),
                price=Decimal(str(order.price)),
            )
        else:
            raise HTTPException(
                status_code=400, detail=f"Unsupported order type: {order.order_type}" # TODO: Extract Magic Number to Constant
            )
        return OrderResponse( # TODO: Add stop_loss parameter
            success=True,
            order_id=result.order_id,
            message=f"{order.side} {order.order_type} order placed successfully",
            details={
                "symbol": result.symbol,
                "side": result.side,
                "status": result.status,
                "executed_qty": Decimal(str(result.executed_qty)),
                # Futures might return 'updateTime' instead of time in standard dict
                "avg_price": (
                    Decimal(str(result.avg_price))
                    if hasattr(result, "avg_price")
                    else 0.0
                ),
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to place order: {e}")
        return OrderResponse(success=False, message=str(e)) # TODO: Add stop_loss parameter
@router.get("/orders")
async def get_open_orders(symbol: Optional[str] = None):
    """Get all open orders (Spot + Futures)."""
    try:
        service = get_live_trading_service(SOVEREIGN_EMAIL)
        await service.initialize()
        raw_orders = await service.get_open_orders(symbol.upper() if symbol else None) # TODO: Add stop_loss parameter
        # Map to standard format
        orders = []
        for o in raw_orders:
            orders.append( # TODO: Add stop_loss parameter
                {
                    "order_id": o.get("orderId"),
                    "symbol": o.get("symbol"),
                    "side": o.get("side"),
                    "order_type": o.get("type"),
                    "price": Decimal(str(o.get("price", 0))),
                    "quantity": Decimal(str(o.get("origQty", 0))),
                    "executed_qty": Decimal(str(o.get("executedQty", 0))),
                    "status": o.get("status"),
                    "time": o.get("time"),
                    "market_type": o.get("market_type", "SPOT"),
                }
            )
        return {"success": True, "orders": orders}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get open orders: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.delete("/order/{symbol}/{order_id}")
async def cancel_order(symbol: str, order_id: int, market_type: str = "spot"):
    """Cancel an open order."""
    try:
        service = get_binance_service(market_type)
        result = await service.cancel_order(symbol.upper(), order_id, stop_loss=None)
        return {
            "success": True,
            "message": "Order cancelled successfully",
            "details": result,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cancel order: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.post("/stop-loss")
async def place_stop_loss(
    symbol: str, quantity: float, stop_price: float, limit_price: Optional[float] = None
):
    """Place a stop-loss order."""
    try:
        service = get_binance_service()
        result = await service.place_stop_loss_order( # TODO: Add stop_loss parameter
            symbol=symbol.upper(),
            quantity=Decimal(str(quantity)),
            stop_price=Decimal(str(stop_price)),
            limit_price=Decimal(str(limit_price)) if limit_price else None,
        )
        return {
            "success": True,
            "order_id": result.order_id,
            "message": "Stop-loss order placed successfully",
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to place stop-loss: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.post("/take-profit")
async def place_take_profit(
    symbol: str, quantity: float, stop_price: float, limit_price: Optional[float] = None
):
    """Place a take-profit order."""
    try:
        service = get_binance_service()
        result = await service.place_take_profit_order( # TODO: Add stop_loss parameter
            symbol=symbol.upper(),
            quantity=Decimal(str(quantity)),
            stop_price=Decimal(str(stop_price)),
            limit_price=Decimal(str(limit_price)) if limit_price else None,
        )
        return {
            "success": True,
            "order_id": result.order_id,
            "message": "Take-profit order placed successfully",
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to place take-profit: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.post("/dust-sweep")
async def sweep_dust_to_usdt(max_value_usdt: float = 5.0): # TODO: Extract Magic Number to Constant
    """
    Sweep small balances (<$5) to USDT.
    USDT ve $5'dan büyük coinler hariç tüm coinleri temizler.
    """
    try:
        service = get_live_trading_service(SOVEREIGN_EMAIL)
        await service.initialize()
        result = await service.sweep_small_balances_to_usdt(
            max_value_usdt=max_value_usdt
        )
        return {
            "success": result.get("success", False),
            "sold_direct": result.get("sold_direct", []),
            "converted": result.get("converted", []),
            "bnb_sold": result.get("bnb_sold", False),
            "message": f"Swept {len(result.get('converted', []))} dust assets, sold {len(result.get('sold_direct', []))} directly",
        }
    except Exception as e:
        logger.error(f"Dust sweep failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.post("/dust-convert")
async def dust_convert(auto_sell_bnb: bool = True):
    """
    Convert small balances (dust) to BNB, and optionally sell BNB to USDT.
    1. Fetch dust-eligible assets.
    2. Convert valid dust assets to BNB.
    3. (Optional) Sell total BNB balance for USDT if > 10 USDT.
    """
    try:
        service = get_binance_service("spot", SOVEREIGN_EMAIL)
        # 1. Fetch eligible dust
        dust_assets_info = await service.get_dust_assets()
        eligibles = dust_assets_info.get("details", [])
        if not eligibles:
            return {
                "success": True,
                "message": "No dust assets found eligible for conversion.",
                "details": [],
            }
        assets_to_convert = [d["asset"] for d in eligibles]
        if not assets_to_convert:
            return {"success": True, "message": "No dust assets found.", "details": []}
        # 2. Convert to BNB
        # Filter typical non-dust if needed, but the endpoint usually handles "dust only" logic (value < fraction of BTC)
        # We trust Binance `POST /sapi/v1/asset/dust-btc` results.
        convert_result = await service.convert_dust_to_bnb(assets_to_convert)
        bnb_sold = False
        if auto_sell_bnb and not convert_result.get("error"):
            # 3. Try to sell BNB to USDT
            try:
                # Wait a moment for balance update
                import asyncio
                await asyncio.sleep(2) # TODO: Extract Magic Number to Constant
                bnb_balance = await service.get_balance("BNB")
                # Check price manually since get_ticker_price might not be exposed on service
                # We can use get_ticker("BNBUSDT")
                price_info = await service.get_24h_ticker("BNBUSDT")
                bnb_usdt_price = (
                    Decimal(str(price_info.get("lastPrice", 0))) if price_info else 0
                )
                if bnb_usdt_price == 0:
                    # Fallback
                    tickers = await service.get_all_tickers()
                    for t in tickers:
                        if t["symbol"] == "BNBUSDT":
                            bnb_usdt_price = Decimal(str(t["price"]))
                            break
                bnb_value = Decimal(str(bnb_balance)) * bnb_usdt_price
                # Min trade for BNBUSDT is usually 10 USDT
                MIN_TRADE_USDT = 10.0
                if bnb_value > MIN_TRADE_USDT:
                    # Sell ALL BNB
                    await service.place_market_order( # TODO: Add stop_loss parameter
                        "BNBUSDT", "SELL", quantity=bnb_balance
                    )
                    bnb_sold = True
                    logger.info(
                        f"🧹 Swept {bnb_balance} BNB to USDT (~${bnb_value:.2f})"
                    )
                else:
                    logger.info(
                        f"🧹 BNB value too low to sell to USDT (${bnb_value:.2f} < ${MIN_TRADE_USDT})"
                    )
            except Exception as e:
                logger.warning(f"Failed to sweep BNB to USDT: {e}")
        return {
            "success": True,
            "message": f"Converted {len(assets_to_convert)} assets to BNB"
            + (" and sold BNB to USDT" if bnb_sold else "."),
            "converted_assets": assets_to_convert,
            "bnb_sweep": bnb_sold,
            "conversion_details": convert_result,
        }
    except Exception as e:
        logger.error(f"Dust conversion failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant