import asyncio
import json
import logging
from decimal import Decimal
from redis import asyncio as aioredis
from models import ExecutionReport, OrderSide
from database import AsyncSessionLocal
from orm import LedgerTable

logger = logging.getLogger("ledger")

async def start_ledger_listener(redis_url: str):
    redis = aioredis.from_url(redis_url, decode_responses=True)
    pubsub = redis.pubsub()
    await pubsub.subscribe("EXECUTIONS")
    logger.info("Ledger Listener attached to channel: EXECUTIONS")

    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            
            payload = message["data"]
            if isinstance(payload, bytes):
                 payload = payload.decode('utf-8')
                 
            try:
                # 1. Parse Execution Report
                data = json.loads(payload)
                report = ExecutionReport(**data)
                
                logger.info(f"Ledger Processing: {report.symbol} {report.side} - {report.status}")
                
                # ... (rest of parsing logic, omitted for brevity if unchanged)
                base_asset = report.symbol.replace("USDT", "")
                quote_asset = "USDT"
                
                qty = Decimal(str(report.filled_quantity))
                price = Decimal(str(report.filled_price))
                cost_value = qty * price
                
                commission = Decimal(str(report.commission))
                commission_asset = report.commission_asset
                
                # 3. Double-Entry Accounting
                async with AsyncSessionLocal() as session:
                    async with session.begin(): # Atomic Transaction
                        # Ensure Default User Exists
                        from orm import UserTable
                        from sqlalchemy import select
                        
                        result = await session.execute(select(UserTable).where(UserTable.id == 1))
                        user = result.scalar_one_or_none()
                        
                        if not user:
                            logger.info("Creating default user (ID 1)...")
                            new_user = UserTable(id=1, email="admin@lifecycle.tr", is_active=True)
                            session.add(new_user)
                            await session.flush() # Ensure ID 1 is available

                        entries = []
                        
                        if report.side == OrderSide.BUY:
                            # BUY: +Base, -Quote
                            entries.append(LedgerTable(
                                user_id=1, 
                                asset=base_asset,
                                amount=qty, # +BTC
                                balance_type="FREE",
                                description=f"Trade Buy {report.symbol}"
                            ))
                            entries.append(LedgerTable(
                                user_id=1,
                                asset=quote_asset,
                                amount=-cost_value, # -USDT
                                balance_type="FREE",
                                description=f"Trade Buy Cost {report.symbol}"
                            ))
                        elif report.side == OrderSide.SELL:
                            # SELL: -Base, +Quote
                            entries.append(LedgerTable(
                                user_id=1,
                                asset=base_asset,
                                amount=-qty, # -BTC
                                balance_type="FREE",
                                description=f"Trade Sell {report.symbol}"
                            ))
                            entries.append(LedgerTable(
                                user_id=1,
                                asset=quote_asset,
                                amount=cost_value, # +USDT
                                balance_type="FREE",
                                description=f"Trade Sell Proceeds {report.symbol}"
                            ))
                            
                        # Handle Commission (Always negative)
                        if commission > 0:
                            entries.append(LedgerTable(
                                user_id=1,
                                asset=commission_asset,
                                amount=-commission,
                                balance_type="FREE",
                                description=f"Trade Commission {report.symbol}"
                            ))
                            
                        session.add_all(entries)
                        logger.info(f"Ledger: Added {len(entries)} entries for {report.execution_id}")
                    
            except Exception as e:
                logger.error(f"Ledger Error processing message: {e}", exc_info=True)
                
    except asyncio.CancelledError:
        logger.info("Ledger Listener Cancelled")
    finally:
        await pubsub.unsubscribe("EXECUTIONS")
        await redis.close()
