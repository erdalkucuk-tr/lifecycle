"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                        PORTFOLIO API ROUTER                                  ║
║                  Endpoints for Portfolio Management                          ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from decimal import Decimal
from pydantic import BaseModel
import httpx

from services.portfolio_service import get_portfolio_service

router = APIRouter(prefix="/api/v1/portfolio", tags=["Portfolio"])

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
    """Fetch current prices from Binance."""
    symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
    prices = {}
    
    try:
        async with httpx.AsyncClient() as client:
            for symbol in symbols:
                response = await client.get(
                    f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
                )
                if response.status_code == 200:
                    data = response.json()
                    asset = symbol.replace("USDT", "")
                    prices[asset] = Decimal(data["price"])
    except Exception as e:
        # Use fallback prices if API fails
        prices = {
            "BTC": Decimal("98000"),
            "ETH": Decimal("3800"),
            "SOL": Decimal("220"),
            "BNB": Decimal("700"),
            "XRP": Decimal("2.5"),
            "DOGE": Decimal("0.45")
        }
    
    return prices

# =============================================================================
# ENDPOINTS
# =============================================================================

@router.get("/summary/{user_id}")
async def get_portfolio_summary(user_id: int):
    """
    Get complete portfolio summary with P&L analysis.
    """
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
                "allocation_pct": f"{a.allocation_pct:.1f}%"
            }
            for a in summary.assets
        ],
        "last_updated": summary.last_updated.isoformat()
    }

@router.get("/positions/{user_id}")
async def get_positions(user_id: int):
    """
    Get current positions (simplified view).
    """
    service = get_portfolio_service()
    prices = await fetch_current_prices()
    
    summary = await service.get_portfolio_summary(user_id, prices)
    
    return {
        "positions": [
            {
                "asset": a.asset,
                "quantity": str(a.quantity),
                "value_usd": str(a.current_value),
                "pnl": str(a.unrealized_pnl),
                "pnl_pct": f"{a.unrealized_pnl_pct:.2f}%"
            }
            for a in summary.assets
        ]
    }

@router.get("/trades/{user_id}")
async def get_trade_history(user_id: int, limit: int = Query(50, le=500)):
    """
    Get trade history for a user.
    """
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
                "timestamp": t.timestamp.isoformat()
            }
            for t in trades
        ],
        "total": len(trades)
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
        commission=Decimal(str(request.commission))
    )
    
    return {
        "success": True,
        "trade_id": trade.id,
        "realized_pnl": str(trade.realized_pnl) if trade.realized_pnl else None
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
    service = get_portfolio_service()
    prices = await fetch_current_prices()
    
    summary = await service.get_portfolio_summary(user_id, prices)
    
    return {
        "user_id": user_id,
        "total_value": str(summary.total_value_usd),
        "unrealized_pnl": str(summary.total_unrealized_pnl),
        "realized_pnl": str(summary.total_realized_pnl),
        "total_pnl": str(summary.total_unrealized_pnl + summary.total_realized_pnl),
        "pnl_percentage": f"{summary.total_pnl_pct:.2f}%"
    }

@router.get("/allocation/{user_id}")
async def get_allocation(user_id: int):
    """
    Get portfolio allocation breakdown.
    """
    service = get_portfolio_service()
    prices = await fetch_current_prices()
    
    summary = await service.get_portfolio_summary(user_id, prices)
    
    return {
        "total_value": str(summary.total_value_usd),
        "allocation": [
            {
                "asset": a.asset,
                "percentage": float(a.allocation_pct),
                "value": str(a.current_value)
            }
            for a in summary.assets
        ]
    }
