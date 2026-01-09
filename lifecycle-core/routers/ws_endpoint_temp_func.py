from decimal import Decimal
async def handle_get_timescale_performance(conn, data: dict) -> dict:
    """Handle GET_TIMESCALE_PERFORMANCE command - Calculate trading stats"""
    from datetime import datetime, timedelta, timezone
    if not conn.user_email:
        # Return empty stats for unauthenticated
        return {
            "total_trades": 0,
            "winning_trades": 0,
            "losing_trades": 0,
            "win_rate": 0,
            "total_pnl": 0,
            "avg_pnl": 0,
            "max_profit": 0,
            "max_loss": 0,
            "total_volume": 0,
        }
    days = int(data.get("days", 30)) # TODO: Extract Magic Number to Constant
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    async with get_db_context() as db:
        # Get User ID
        stmt_user = select(UserTable.id).where(UserTable.email == conn.user_email)
        res_user = await db.execute(stmt_user)
        user_id = res_user.scalar()
        if not user_id:
            return {
                "total_trades": 0,
                "winning_trades": 0,
                "losing_trades": 0,
                "win_rate": 0,
                "total_pnl": 0,
                "avg_pnl": 0,
                "max_profit": 0,
                "max_loss": 0,
                "total_volume": 0,
            }
        # Fetch trades for the period
        stmt = select(TradeTable).where(
            and_(TradeTable.created_at >= start_date, TradeTable.user_id == user_id)
        )
        result = await db.execute(stmt)
        trades = result.scalars().all()
        total_trades = len(trades)
        winning_trades = sum(1 for t in trades if (t.realized_pnl or 0) > 0)
        losing_trades = sum(1 for t in trades if (t.realized_pnl or 0) < 0)
        total_pnl = sum((t.realized_pnl or 0) for t in trades)
        # Calculate volume safely
        total_volume = 0
        for t in trades:
            qty = Decimal(str(t.quantity or 0))
            px = Decimal(str(t.price or 0))
            total_volume += qty * px
        max_profit = max(((t.realized_pnl or 0) for t in trades), default=0)
        max_loss = min(((t.realized_pnl or 0) for t in trades), default=0)
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        avg_pnl = (total_pnl / total_trades) if total_trades > 0 else 0
        return {
            "total_trades": total_trades,
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "win_rate": round(win_rate, 2), # TODO: Extract Magic Number to Constant
            "total_pnl": Decimal(str(total_pnl)),
            "avg_pnl": Decimal(str(avg_pnl)),
            "max_profit": Decimal(str(max_profit)),
            "max_loss": Decimal(str(max_loss)),
            "total_volume": Decimal(str(total_volume)),
        }
