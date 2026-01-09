from typing import Optional, Literal
from decimal import Decimal
from fastapi import APIRouter, Depends, Query, HTTPException
from internal.models import TokenData
from routers.auth import get_current_user
from database import get_db_context
from services.live_trading import create_live_trading_service
from internal.config import get_istanbul_now
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         REPORTS API ROUTER (LIVE ONLY)                         ║
║              Endpoints for Trading Reports and Analytics                     ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from datetime import datetime, timedelta, timezone
import sys
# Merkezi konfigürasyon
sys.path.insert(0, "/app/shared")
router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])
@router.get("/daily")
async def get_daily_report(
    date: Optional[str] = Query(None, description="YYYY-MM-DD format"),
    user: TokenData = Depends(get_current_user),
):
    """Get daily trading report (LIVE mode)"""
    try:
        if date:
            target_date = datetime.fromisoformat(date).date()
        else:
            target_date = get_istanbul_now().date()
        async with get_db_context() as db:
            service = await create_live_trading_service(user.user_id, db)
            all_trades = await service.get_trade_history(limit=500) # TODO: Extract Magic Number to Constant
            # Filter trades for the day
            trades = []
            for t in all_trades:
                t_date = datetime.fromisoformat(t["timestamp"]).date()
                if t_date == target_date:
                    trades.append(t)
            total_pnl = sum(t.get("pnl", 0) for t in trades)
            winning_trades = [t for t in trades if t.get("pnl", 0) > 0]
            losing_trades = [t for t in trades if t.get("pnl", 0) < 0]
            return {
                "date": target_date.isoformat(),
                "total_trades": len(trades),
                "winning_trades": len(winning_trades),
                "losing_trades": len(losing_trades),
                "win_rate": len(winning_trades) / len(trades) * 100 if trades else 0,
                "total_pnl": Decimal(str(total_pnl)),
                "best_trade": max([t.get("pnl", 0) for t in trades], default=0),
                "worst_trade": min([t.get("pnl", 0) for t in trades], default=0),
                "trades": trades,
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/weekly")
async def get_weekly_report(
    week_start: Optional[str] = Query(None, description="YYYY-MM-DD format"),
    user: TokenData = Depends(get_current_user),
):
    """Get weekly trading report (LIVE mode)"""
    try:
        if week_start:
            start_date = datetime.fromisoformat(week_start).date()
        else:
            today = get_istanbul_now().date()
            start_date = today - timedelta(days=today.weekday())
        end_date = start_date + timedelta(days=6) # TODO: Extract Magic Number to Constant
        async with get_db_context() as db:
            service = await create_live_trading_service(user.user_id, db)
            all_trades = await service.get_trade_history(limit=500) # TODO: Extract Magic Number to Constant
            # Filter trades for the week
            trades = []
            for t in all_trades:
                t_date = datetime.fromisoformat(t["timestamp"]).date()
                if start_date <= t_date <= end_date:
                    trades.append(t)
            # Group by day
            daily_stats = {}
            for i in range(7): # TODO: Extract Magic Number to Constant
                day = start_date + timedelta(days=i)
                day_trades = [
                    t
                    for t in trades
                    if datetime.fromisoformat(t["timestamp"]).date() == day
                ]
                daily_stats[day.isoformat()] = {
                    "trades": len(day_trades),
                    "pnl": sum(t.get("pnl", 0) for t in day_trades),
                    "win_rate": (
                        len([t for t in day_trades if t.get("pnl", 0) > 0])
                        / len(day_trades)
                        * 100
                        if day_trades
                        else 0
                    ),
                }
            total_pnl = sum(t.get("pnl", 0) for t in trades)
            return {
                "week_start": start_date.isoformat(),
                "week_end": end_date.isoformat(),
                "total_trades": len(trades),
                "total_pnl": Decimal(str(total_pnl)),
                "daily_breakdown": daily_stats,
                "summary": {
                    "best_day": (
                        max(daily_stats.items(), key=lambda x: x[1]["pnl"])[0]
                        if daily_stats
                        else None
                    ),
                    "worst_day": (
                        min(daily_stats.items(), key=lambda x: x[1]["pnl"])[0]
                        if daily_stats
                        else None
                    ),
                    "avg_daily_pnl": Decimal(str(total_pnl / 7)) if trades else 0, # TODO: Extract Magic Number to Constant
                },
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/monthly")
async def get_monthly_report(
    month: Optional[str] = Query(None, description="YYYY-MM format"),
    user: TokenData = Depends(get_current_user),
):
    """Get monthly trading report (LIVE mode)"""
    try:
        if month:
            year, month_num = map(int, month.split("-"))
            start_date = datetime(year, month_num, 1).date()
        else:
            now = get_istanbul_now()
            start_date = datetime(now.year, now.month, 1).date()
        # Calculate end date
        if start_date.month == 12: # TODO: Extract Magic Number to Constant
            end_date = datetime(start_date.year + 1, 1, 1).date() - timedelta(days=1)
        else:
            end_date = datetime(
                start_date.year, start_date.month + 1, 1
            ).date() - timedelta(days=1)
        async with get_db_context() as db:
            service = await create_live_trading_service(user.user_id, db)
            all_trades = await service.get_trade_history(limit=500) # TODO: Extract Magic Number to Constant
            # Filter trades for the month
            trades = []
            for t in all_trades:
                t_date = datetime.fromisoformat(t["timestamp"]).date()
                if start_date <= t_date <= end_date:
                    trades.append(t)
            total_pnl = sum(t.get("pnl", 0) for t in trades)
            winning_trades = [t for t in trades if t.get("pnl", 0) > 0]
            # Symbol performance
            symbol_stats = {}
            for trade in trades:
                symbol = trade.get("symbol")
                if symbol not in symbol_stats:
                    symbol_stats[symbol] = {"trades": 0, "pnl": 0}
                symbol_stats[symbol]["trades"] += 1
                symbol_stats[symbol]["pnl"] += trade.get("pnl", 0)
            return {
                "month": start_date.strftime("%Y-%m"),
                "period": f"{start_date.isoformat()} to {end_date.isoformat()}",
                "total_trades": len(trades),
                "winning_trades": len(winning_trades),
                "win_rate": len(winning_trades) / len(trades) * 100 if trades else 0,
                "total_pnl": Decimal(str(total_pnl)),
                "avg_trade_pnl": Decimal(str(total_pnl / len(trades))) if trades else 0,
                "best_trade": max([t.get("pnl", 0) for t in trades], default=0),
                "worst_trade": min([t.get("pnl", 0) for t in trades], default=0),
                "symbol_performance": {
                    symbol: {
                        "trades": stats["trades"],
                        "pnl": Decimal(str(stats["pnl"])),
                        "avg_pnl": Decimal(str(stats["pnl"] / stats["trades"])),
                    }
                    for symbol, stats in sorted(
                        symbol_stats.items(), key=lambda x: x[1]["pnl"], reverse=True
                    )
                },
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/export/{format}")
async def export_report(
    format: Literal["csv", "json", "pdf"],
    period: Literal["daily", "weekly", "monthly"] = "monthly",
    user: TokenData = Depends(get_current_user),
):
    """Export trading report in specified format (LIVE mode)"""
    try:
        if format == "pdf":
            raise HTTPException(
                status_code=501, detail="PDF export not implemented yet" # TODO: Extract Magic Number to Constant
            )
        async with get_db_context() as db:
            service = await create_live_trading_service(user.user_id, db)
            # Get recent trades based on period
            if period == "daily":
                days = 1
            elif period == "weekly":
                days = 7 # TODO: Extract Magic Number to Constant
            else:  # monthly
                days = 30 # TODO: Extract Magic Number to Constant
            cutoff = get_istanbul_now() - timedelta(days=days)
            all_trades = await service.get_trade_history(limit=1000)
            trades = []
            for t in all_trades:
                t_time = datetime.fromisoformat(t["timestamp"]).replace(
                    tzinfo=timezone.utc
                )
                if t_time >= cutoff:
                    trades.append(t)
            if format == "json":
                return {
                    "export_format": "json",
                    "period": period,
                    "generated_at": get_istanbul_now().isoformat(),
                    "trades": trades,
                }
            elif format == "csv":
                csv_lines = ["Symbol,Side,Quantity,Price,PnL,PnL %,Timestamp"]
                for t in trades:
                    csv_lines.append(
                        f"{t.get('symbol')},{t.get('side')},{t.get('quantity')},{t.get('price')},"
                        f"{t.get('pnl')},{t.get('pnl_pct')},{t.get('timestamp')}"
                    )
                return {
                    "export_format": "csv",
                    "content": "\n".join(csv_lines),
                    "filename": f"lifecycle_trades_{period}_{get_istanbul_now().strftime('%Y%m%d')}.csv",
                }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant