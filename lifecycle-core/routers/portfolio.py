from decimal import Decimal
from fastapi import APIRouter, Query
from pydantic import BaseModel
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                        PORTFOLIO API ROUTER                                  ║
║                  Endpoints for Portfolio Management                          ║
║            Uses Redis cache from WebSocket stream - NO REST API              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from datetime import datetime, timezone
import logging
from services.portfolio_service import (
    get_portfolio_service,
    PortfolioSummary,
    AssetBalance,
)
from services.live_trading import get_live_trading_service
from services.market_data_service import _market_data_service as market_data_service
from services.admin_utils import get_user_email_by_id
from internal.config import SOVEREIGN_EMAIL
logger = logging.getLogger("portfolio-router")
router = APIRouter(tags=["Portfolio"])
# =============================================================================
# REQUEST MODELS
# =============================================================================
class RecordTradeRequest(BaseModel):
    user_id: int
    symbol: str
    side: str  # BUY or SELL
    quantity: float
    price: float
    commission: float = 0.0
# =============================================================================
# HELPERS
# =============================================================================
async def fetch_current_prices() -> dict[str, Decimal]:
    """Fetch current prices from Redis cache (WebSocket stream data)."""
    symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
    prices = {}
    try:
        all_prices = await market_data_service.get_all_prices()
        for symbol in symbols:
            if symbol in all_prices:
                asset = symbol.replace("USDT", "")
                prices[asset] = Decimal(str(all_prices[symbol]))
    except Exception as e:
        # Use fallback prices if cache fails
        prices = {
            "BTC": Decimal("98000"),
            "ETH": Decimal("3800"),
            "SOL": Decimal("220"),
            "BNB": Decimal("700"),
            "XRP": Decimal("2.5"),
            "DOGE": Decimal("0.45"),
        }
    return prices
def get_empty_summary():
    """Automated docstring for get_empty_summary."""
    return {
        "total_value_usd": "0",
        "total_cost_basis": "0",
        "total_unrealized_pnl": "0",
        "total_realized_pnl": "0",
        "total_pnl_pct": "0.00%",
        "assets": [],
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }
# =============================================================================
# ENDPOINTS
# =============================================================================
@router.get("/summary/{user_id}")
async def get_portfolio_summary(user_id: int): # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (147 lines). Extract helper functions from get_portfolio_summary()
# TODO: Refactor - Function too long (146 lines). Extract helper functions from get_portfolio_summary()
# TODO: Refactor - Function too long (145 lines). Extract helper functions from get_portfolio_summary()
# TODO: Refactor - Function too long (144 lines). Extract helper functions from get_portfolio_summary()
# TODO: Refactor - Function too long (143 lines). Extract helper functions from get_portfolio_summary()
    """
    Get complete portfolio summary with P&L analysis.
    Uses LiveTradingService to fetch REAL data from Binance if available.
    """
    try:
        # 1. Resolve User Email
        user_email = await get_user_email_by_id(user_id)
        if not user_email:
            # Fallback to empty if user not found
            return get_empty_summary()
        # 2. Try to get Live Data from Binance
        live_service = get_live_trading_service(user_email)
        await live_service.initialize()  # Ensure connected
        if live_service.is_live:
            # LIVE MODE: Fetch directly from Binance (Aggregated)
            try:
                # A. Get All Balances (Spot + Futures combined)
                all_balances = await live_service.get_all_balances()
                # B. Get Open Positions (Spot + Futures combined)
                positions = await live_service.get_positions()
                assets = []
                total_equity = Decimal("0")
                # 1. Process All Balances (BTC, USDT, etc)
                for asset, info in all_balances.items():
                    _free = Decimal(str(info["free"]))
                    _locked = Decimal(str(info["locked"]))
                    total = Decimal(str(info["total"]))
                    # Estimate current price for valuation
                    current_price = Decimal("1")
                    # Handle Binance Earn assets (LD prefix)
                    lookup_asset = asset # TODO: Extract Magic Number to Constant
                    if asset.startswith("LD"):
                        lookup_asset = asset[2:] # TODO: Extract Magic Number to Constant
                    if lookup_asset != "USDT":
                        try:
                            price_val = await market_data_service.get_price(
                                f"{lookup_asset}USDT"
                            )
                            if price_val:
                                current_price = Decimal(str(price_val))
                        except Exception as e:
                            logger.debug(f"Price fetch failed for {asset}: {e}")
                    elif lookup_asset == "USDT":
                        current_price = Decimal("1")
                    val_usd = total * current_price
                    total_equity += val_usd
                    assets.append(
                        AssetBalance(
                            asset=asset,
                            quantity=total,
                            avg_cost=Decimal("0"),  # History needed
                            current_price=current_price,
                            current_value=val_usd,
                            unrealized_pnl=Decimal("0"),
                            unrealized_pnl_pct=Decimal("0"),
                            allocation_pct=Decimal("0"),
                        )
                    )
                # 2. Process Positions (Add P&L details)
                total_unrealized_pnl = Decimal("0")
                for pos in positions:
                    # Map positions to assets (optional, usually positions are separate in UI)
                    # but for total equity we need to know unrealized pnl
                    unrealized = Decimal(str(pos.get("unrealized_pnl", 0)))
                    total_unrealized_pnl += unrealized
                    # Find asset in list to update it if it exists (e.g. BTC)
                    # or just keep track of total
                # Final equity includes unrealized
                # (Note: get_all_balances 'total' for futures usually doesn't include unrealized)
                total_equity += total_unrealized_pnl
                # Calculate allocations
                for a in assets:
                    if total_equity > 0:
                        a.allocation_pct = (a.current_value / total_equity) * 100
                summary = PortfolioSummary(
                    total_value_usd=total_equity,
                    total_cost_basis=total_equity - total_unrealized_pnl,
                    total_unrealized_pnl=total_unrealized_pnl,
                    total_realized_pnl=Decimal("0"),
                    total_pnl_pct=(
                        (
                            total_unrealized_pnl
                            / (total_equity - total_unrealized_pnl)
                            * 100
                        )
                        if (total_equity - total_unrealized_pnl) > 0
                        else Decimal("0")
                    ),
                    assets=assets,
                    last_updated=datetime.now(timezone.utc),
                )
                return {
                    "total_value_usd": str(summary.total_value_usd),
                    "total_cost_basis": str(summary.total_cost_basis),
                    "total_unrealized_pnl": str(summary.total_unrealized_pnl),
                    "total_realized_pnl": str(summary.total_realized_pnl),
                    "total_pnl_pct": f"{summary.total_pnl_pct:.2f}%",
                    "assets": [
                        {
                            "asset": a.asset,
                            "quantity": str(a.quantity),
                            "avg_cost": str(a.avg_cost),
                            "current_price": str(a.current_price),
                            "current_value": str(a.current_value),
                            "unrealized_pnl": str(a.unrealized_pnl),
                            "unrealized_pnl_pct": f"{a.unrealized_pnl_pct:.2f}%",
                            "allocation_pct": f"{a.allocation_pct:.1f}%",
                        }
                        for a in summary.assets
                    ],
                    "last_updated": summary.last_updated.isoformat(),
                }
            except Exception as e:
                logger.error(f"Error fetching live binance data: {e}")
                # Fallback to local DB if live fetch fails
        # 3. Fallback: Local Portfolio Service (DB based)
        service = get_portfolio_service()
        prices = await fetch_current_prices()
        summary = await service.get_portfolio_summary(user_id, prices)
        return {
            "total_value_usd": str(summary.total_value_usd),
            "total_cost_basis": str(summary.total_cost_basis),
            "total_unrealized_pnl": str(summary.total_unrealized_pnl),
            "total_realized_pnl": str(summary.total_realized_pnl),
            "total_pnl_pct": f"{summary.total_pnl_pct:.2f}%",
            "assets": [
                {
                    "asset": a.asset,
                    "quantity": str(a.quantity),
                    "avg_cost": str(a.avg_cost),
                    "current_price": str(a.current_price),
                    "current_value": str(a.current_value),
                    "unrealized_pnl": str(a.unrealized_pnl),
                    "unrealized_pnl_pct": f"{a.unrealized_pnl_pct:.2f}%",
                    "allocation_pct": f"{a.allocation_pct:.1f}%",
                }
                for a in summary.assets
            ],
            "last_updated": summary.last_updated.isoformat(),
        }
    except Exception as e:
        logger.error(f"Portfolio summary error: {e}")
        return get_empty_summary()
@router.get("/positions/{user_id}")
async def get_positions(user_id: int):
    """
    Get current positions (simplified view).
    """
    # Reuse the summary logic to ensure consistency
    summary_data = await get_portfolio_summary(user_id)
    # Transform summary response to positions format
    return {
        "positions": [
            {
                "asset": a["asset"],
                "quantity": a["quantity"],
                "value_usd": a["current_value"],
                "pnl": a["unrealized_pnl"],
                "pnl_pct": a["unrealized_pnl_pct"],
            }
            for a in summary_data["assets"]
        ]
    } # TODO: Extract Magic Number to Constant
@router.get("/trades/{user_id}")
async def get_trade_history(user_id: int, limit: int = Query(50, le=500)): # TODO: Extract Magic Number to Constant
    """
    Get trade history for a user.
    """
    try:
        # LIVE MODE: Fetch from TradeExecutionTable (via LiveTradingService)
        # We need email first
        user_email = await get_user_email_by_id(user_id)
        if user_email:
            live_service = get_live_trading_service(user_email)
            # Fetch from DB via service (which reads TradeExecutionTable)
            trades = await live_service.get_trade_history(limit)
            return {
                "trades": [
                    {
                        "id": f"TRADE-{i}",  # Generate pseudo ID
                        "symbol": t["symbol"],
                        "side": t["side"],
                        "quantity": str(t["quantity"]),
                        "price": str(t["price"]),
                        "total": str(t["cost"]),
                        "commission": str(t["fee"]),
                        "realized_pnl": str(t["pnl"]),
                        "timestamp": t["timestamp"],
                    }
                    for i, t in enumerate(trades)
                ],
                "total": len(trades),
            }
    except Exception as e:
        logger.error(f"Failed to fetch live trades: {e}")
    # Fallback to old in-memory service
    service = get_portfolio_service()
    trades = service.get_trade_history(user_id, limit)
    return {
        "trades": [
            {
                "id": t.id,
                "symbol": t.symbol,
                "side": t.side,
                "quantity": str(t.quantity),
                "price": str(t.price),
                "total": str(t.total),
                "commission": str(t.commission),
                "realized_pnl": str(t.realized_pnl) if t.realized_pnl else None,
                "timestamp": t.timestamp.isoformat(),
            }
            for t in trades
        ],
        "total": len(trades),
    }
@router.post("/trade")
async def record_trade(request: RecordTradeRequest):
    """
    Record a new trade and update portfolio.
    """
    service = get_portfolio_service()
    trade = await service.record_trade(
        user_id=request.user_id,
        symbol=request.symbol.upper(),
        side=request.side.upper(),
        quantity=Decimal(str(request.quantity)),
        price=Decimal(str(request.price)),
        commission=Decimal(str(request.commission)),
    )
    return {
        "success": True,
        "trade_id": trade.id,
        "realized_pnl": str(trade.realized_pnl) if trade.realized_pnl else None,
    }
@router.get("/performance/{user_id}")
async def get_performance_metrics(user_id: int):
    """
    Get portfolio performance metrics.
    """
    service = get_portfolio_service()
    prices = await fetch_current_prices()
    return await service.get_performance_metrics(user_id, prices)
@router.get("/pnl/{user_id}")
async def get_pnl_summary(user_id: int):
    """
    Get P&L summary (quick view).
    """
    # Reuse main summary logic
    summary = await get_portfolio_summary(user_id)
    total_val = summary["total_value_usd"]
    unrealized = summary["total_unrealized_pnl"]
    realized = summary["total_realized_pnl"]
    pct = summary["total_pnl_pct"]
    # Calculate total PnL safely
    try:
        total_pnl_val = Decimal(str(unrealized)) + Decimal(str(realized))
    except Exception:
        total_pnl_val = 0.0
    return {
        "user_id": user_id,
        "total_value": total_val,
        "unrealized_pnl": unrealized,
        "realized_pnl": realized,
        "total_pnl": str(total_pnl_val),
        "pnl_percentage": pct,
    }
@router.get("/allocation/{user_id}")
async def get_allocation(user_id: int):
    """
    Get portfolio allocation breakdown.
    """
    summary = await get_portfolio_summary(user_id)
    return {
        "total_value": summary["total_value_usd"],
        "allocation": [
            {
                "asset": a["asset"],
                "percentage": (
                    Decimal(str(a["allocation_pct"].replace("%", "")))
                    if isinstance(a["allocation_pct"], str)
                    else Decimal(str(a["allocation_pct"]))
                ),
                "value": a["current_value"],
            }
            for a in summary["assets"]
        ],
    }