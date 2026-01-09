from fastapi import APIRouter, Depends, HTTPException, Query
from internal.models import TokenData
from routers.auth import get_current_user
from database import get_db_context
from services.live_trading import create_live_trading_service
from services.performance_service import PerformanceService, get_performance_service
"""
Performance Analytics API Router (LIVE ONLY)
"""
from typing import Literal
import logging
import sys
# Merkezi konfigürasyon
sys.path.insert(0, "/app/shared")
# Trade history limit
TRADE_HISTORY_LIMIT = 1000
logger = logging.getLogger("performance-router")
router = APIRouter(prefix="/performance", tags=["Performance Analytics"])
async def get_service(
    user: TokenData = Depends(get_current_user),
) -> PerformanceService:
    """Get performance service initialized with user's LIVE trade data"""
    async with get_db_context() as db:
        service_live = await create_live_trading_service(user.user_id, db)
        # Initial balance for live mode - for now default to 1000 or fetch from settings
        initial_balance = 1000.0
        service = get_performance_service(initial_balance)
        # Load trades from live trading history
        trades = await service_live.get_trade_history(limit=TRADE_HISTORY_LIMIT)
        trade_records = []
        for t in trades:
            trade_records.append(
                {
                    "id": t.get("id", ""),
                    "symbol": t.get("symbol", ""),
                    "side": t.get("side", "BUY"),
                    "quantity": t.get("quantity", 0),
                    "entry_price": t.get("price", 0),  # Simplified for live executions
                    "exit_price": t.get("price", 0),
                    "entry_time": t.get("timestamp", ""),
                    "exit_time": t.get("timestamp", ""),
                    "pnl": t.get("pnl", 0),
                    "pnl_pct": t.get("pnl_pct", 0),
                    "fees": t.get("fee", 0),
                }
            )
        service.load_trades(trade_records, initial_balance)
        return service
@router.get("/metrics")
async def get_metrics(service: PerformanceService = Depends(get_service)):
    """Get comprehensive performance metrics"""
    try:
        metrics = service.calculate_metrics()
        return {"success": True, "data": metrics.model_dump()}
    except Exception as e:
        logger.error(f"Error calculating metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/daily")
async def get_daily_performance(
    days: int = Query(30, ge=1, le=365), # TODO: Extract Magic Number to Constant
    service: PerformanceService = Depends(get_service),
):
    """Get daily performance data for charting"""
    try:
        daily = service.get_daily_performance(days)
        return {"success": True, "data": [d.model_dump() for d in daily]}
    except Exception as e:
        logger.error(f"Error getting daily performance: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/drawdown")
async def get_drawdown_analysis(service: PerformanceService = Depends(get_service)):
    """Get detailed drawdown analysis"""
    try:
        analysis = service.analyze_drawdown()
        return {"success": True, "data": analysis.model_dump()}
    except Exception as e:
        logger.error(f"Error analyzing drawdown: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/equity-curve")
async def get_equity_curve(service: PerformanceService = Depends(get_service)):
    """Get equity curve data for charting"""
    try:
        curve = service.get_equity_curve()
        return {"success": True, "data": curve}
    except Exception as e:
        logger.error(f"Error getting equity curve: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/report/{period}")
async def get_report(
    period: Literal["daily", "weekly", "monthly"],
    service: PerformanceService = Depends(get_service),
):
    """Get performance report for specified period"""
    try:
        report = service.generate_report(period)
        return {"success": True, "data": report}
    except Exception as e:
        logger.error(f"Error generating report: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/summary")
async def get_summary(service: PerformanceService = Depends(get_service)):
    """Get quick performance summary for dashboard"""
    try:
        metrics = service.calculate_metrics()
        drawdown = service.analyze_drawdown()
        return {
            "success": True,
            "data": {
                "total_trades": metrics.total_trades,
                "win_rate": round(metrics.win_rate, 1),
                "total_pnl": round(metrics.total_pnl, 2), # TODO: Extract Magic Number to Constant
                "profit_factor": round(metrics.profit_factor, 2), # TODO: Extract Magic Number to Constant
                "max_drawdown_pct": round(drawdown.max_drawdown_pct, 2), # TODO: Extract Magic Number to Constant
                "current_drawdown_pct": round(drawdown.current_drawdown_pct, 2), # TODO: Extract Magic Number to Constant
                "sharpe_ratio": round(metrics.sharpe_ratio, 2), # TODO: Extract Magic Number to Constant
                "best_trade": metrics.max_profit,
                "worst_trade": metrics.max_loss,
                "win_streak": metrics.longest_win_streak,
                "lose_streak": metrics.longest_lose_streak,
            },
        }
    except Exception as e:
        logger.error(f"Error getting summary: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
