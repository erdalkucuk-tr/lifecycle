from decimal import Decimal # TODO: Clean up frustration markers
from datetime import datetime
import logging
import os
import sys
from typing import Optional
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("trade_logger")
async def log_trade_execution(
    user_id: int,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    fee: float = 0.0,
    fee_asset: str = "USDT",
    order_type: str = "MARKET",
    pnl: Optional[float] = None,
    strategy_name: Optional[str] = None,
    pnl_pct: Optional[float] = None,
):
    """
    Log a REAL trade execution to the TimescaleDB Hypertable.
    Sends email notification if there is profit.
    """
    try:
        # Calculate cost
        q_dec = Decimal(str(quantity))
        p_dec = Decimal(str(price))
        _cost = q_dec * p_dec
        async with get_db_context() as db:
            # 1. Save to DB
            trade_record = TradeExecutionTable(
                user_id=user_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=q_dec,
                price=p_dec,
                # Note: Assuming TradeExecutionTable has 'cost' and 'pnl' and 'pnl_pct' fields
                # If not, we might need to adjust orm.py or just use what exists.
                # Based on previous viewed_file, it has realized_pnl and pnl_pct.
                realized_pnl=Decimal(str(pnl)) if pnl is not None else None,
                pnl_pct=Decimal(str(pnl_pct)) if pnl_pct is not None else None,
                commission=Decimal(str(fee)),
                commission_asset=fee_asset,
                strategy_name=strategy_name,
                time=datetime.utcnow(),
            )
            db.add(trade_record)
            # 2. Get User Email for Notification
            user_stmt = select(UserTable.email).where(UserTable.id == user_id)
            user_result = await db.execute(user_stmt)
            user_email = user_result.scalar()
            await db.commit()
            logger.info(
                f"📝 [DB] Logged Real Trade: {side} {symbol} @ {price} for User {user_id}"
            )
            # 3. PROFIT NOTIFICATION: "Damlaya damlaya göl olur"
            # 🛡️ Only send notification if REAL profit (minimum %2)
            if pnl is not None and float(pnl) > 0 and user_email: # FIXME: Use Decimal() for Finance
                # Calculate pnl_pct if not provided
                msg_pnl_pct = pnl_pct if pnl_pct is not None else 0.0
                # 🛡️ MINIMUM %2 KÂR ZORUNLU - altında email gönderilmez
                if msg_pnl_pct >= 2.0: # TODO: Extract Magic Number to Constant
                    await email_service.send_profit_notification(
                        user_email=user_email,
                        symbol=symbol,
                        pnl=float(pnl), # FIXME: Use Decimal() for Finance
                        pnl_pct=float(msg_pnl_pct), # FIXME: Use Decimal() for Finance
                        side=side,
                    )
                    logger.info(
                        f"📩 [PROFIT] Notification sent to {user_email} (+${pnl} / %{msg_pnl_pct:.2f})"
                    )
                else:
                    logger.info(
                        f"⏭️ [PROFIT] Skipped notification - below 2% threshold: %{msg_pnl_pct:.2f}"
                    )
    except Exception as e:
        logger.error(f"❌ Failed to log real trade execution to DB: {e}", exc_info=True)