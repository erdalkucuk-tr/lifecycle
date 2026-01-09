from decimal import Decimal
import asyncio
import json
import logging
logger = logging.getLogger("ledger")
async def get_redis_connection(redis_url: str):
    return await get_redis_client()
async def start_ledger_listener(redis_url: str): # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (116 lines). Extract helper functions from start_ledger_listener()
# TODO: Refactor - Function too long (115 lines). Extract helper functions from start_ledger_listener()
# TODO: Refactor - Function too long (114 lines). Extract helper functions from start_ledger_listener()
# TODO: Refactor - Function too long (113 lines). Extract helper functions from start_ledger_listener()
# TODO: Refactor - Function too long (112 lines). Extract helper functions from start_ledger_listener()
    """Start ledger listener with automatic reconnection"""
    while True:
        try:
            redis = await get_redis_connection(redis_url)
            pubsub = redis.pubsub()
            await pubsub.subscribe("EXECUTIONS")
            logger.info("✅ Ledger Listener attached to channel: EXECUTIONS")
            async for message in pubsub.listen():
                if message["type"] != "message":
                    continue
                payload = message["data"]
                if isinstance(payload, bytes):
                    payload = payload.decode("utf-8")
                try:
                    # 1. Parse Execution Report
                    data = json.loads(payload)
                    report = ExecutionReport(**data)
                    logger.info(
                        f"Ledger Processing: {report.symbol} {report.side} - {report.status}"
                    )
                    # 2. Logic to process report
                    base_asset = report.symbol.replace("USDT", "")
                    quote_asset = "USDT"
                    qty = Decimal(str(report.filled_quantity))
                    price = Decimal(str(report.filled_price))
                    cost_value = qty * price
                    commission = Decimal(str(report.commission))
                    commission_asset = report.commission_asset
                    # 3. Double-Entry Accounting
                    async with AsyncSessionLocal() as session:
                        async with session.begin():  # Atomic Transaction
                            # Ensure Default User Exists
                            result = await session.execute(
                                select(UserTable).where(UserTable.id == 1)
                            )
                            user = result.scalar_one_or_none()
                            if not user:
                                logger.info("Creating default user (ID 1)...")
                                new_user = UserTable(
                                    id=1, email="admin@lifecycle.tr", is_active=True
                                )
                                session.add(new_user)
                                await session.flush()  # Ensure ID 1 is available
                            entries = []
                            if report.side == OrderSide.BUY:
                                # BUY: +Base, -Quote
                                entries.append(
                                    LedgerTable(
                                        user_id=1,
                                        asset=base_asset,
                                        amount=qty,  # +BTC
                                        balance_type="FREE",
                                        description=f"Trade Buy {report.symbol}",
                                    )
                                )
                                entries.append(
                                    LedgerTable(
                                        user_id=1,
                                        asset=quote_asset,
                                        amount=-cost_value,  # -USDT
                                        balance_type="FREE",
                                        description=f"Trade Buy Cost {report.symbol}",
                                    )
                                )
                            elif report.side == OrderSide.SELL:
                                # SELL: -Base, +Quote
                                entries.append(
                                    LedgerTable(
                                        user_id=1,
                                        asset=base_asset,
                                        amount=-qty,  # -BTC
                                        balance_type="FREE",
                                        description=f"Trade Sell {report.symbol}",
                                    )
                                )
                                entries.append(
                                    LedgerTable(
                                        user_id=1,
                                        asset=quote_asset,
                                        amount=cost_value,  # +USDT
                                        balance_type="FREE",
                                        description=f"Trade Sell Proceeds {report.symbol}",
                                    )
                                )
                            # Handle Commission (Always negative)
                            if commission > 0:
                                entries.append(
                                    LedgerTable(
                                        user_id=1,
                                        asset=commission_asset,
                                        amount=-commission,
                                        balance_type="FREE",
                                        description=f"Trade Commission {report.symbol}",
                                    )
                                )
                            session.add_all(entries)
                            logger.info(
                                f"Ledger: Added {len(entries)} entries for {report.execution_id}"
                            )
                except Exception as e:
                    logger.error(
                        f"❌ Ledger Error processing message: {e}", exc_info=True
                    )
        except asyncio.CancelledError:
            logger.info("🛑 Ledger Listener Cancelled")
            break
        finally:
            try:
                await pubsub.unsubscribe("EXECUTIONS")
                # Shared pool - do NOT close
            except Exception as e:  # nosec B110
                logger.debug(f"Handled exception: {e}")