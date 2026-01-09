import json
import logging
logger = logging.getLogger("admin-utils")
import sys
import os
from collections import deque
from datetime import datetime
from sqlalchemy import select, delete, and_
from internal.orm import UserTable
from orm import AnalysisHistoryTable, BotDecisionLogTable

# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import REDIS_CHANNELS, get_istanbul_now
from internal.redis_utils import get_redis_client
from internal.database import get_db_context
GLOBAL_EVENTS_CHANNEL = REDIS_CHANNELS["GLOBAL_EVENTS"]
async def get_user_id_by_email(email: str) -> int:
    """Helper to get user ID from email"""
    try:
        async with get_db_context() as db:
            result = await db.execute(
                select(UserTable.id).where(UserTable.email == email)
            )
            return result.scalar()
    except Exception as e:
        logger.error(f"Failed to get user ID for {email}: {e}")
        return None
async def get_user_email_by_id(user_id: int) -> str:
    """Helper to get user email from ID"""
    try:
        async with get_db_context() as db:
            result = await db.execute(
                select(UserTable.email).where(UserTable.id == user_id)
            )
            return result.scalar()
    except Exception as e:
        logger.error(f"Failed to get user email for {user_id}: {e}")
        return None
# In-memory log storage for AI analysis logs (max 500 entries)
_analysis_logs: deque = deque(maxlen=500) # TODO: Extract Magic Number to Constant
def add_analysis_log( # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (many lines). Extract helper functions from add_analysis_log()
# TODO: Refactor - Function too long (many lines). Extract helper functions from add_analysis_log()
# TODO: Refactor - Function too long (many lines). Extract helper functions from add_analysis_log()
# TODO: Refactor - Function too long (many lines). Extract helper functions from add_analysis_log()
# TODO: Refactor - Function too long (many lines). Extract helper functions from add_analysis_log()
    level: str,
    source: str,
    message: str,
    symbol: str = None,
    score: float = None,
    signal: str = None,
    current_price: float = None,
):
    """Add a log entry to memory, DB, and broadcast via Redis"""
    now = get_istanbul_now()
    logger.info(f"📝 [ANALYSIS-LOG] {level} | {symbol} | {message}")
    log_entry = {
        "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
        "level": level,
        "source": source,
        "message": message,
        "symbol": symbol,
        "score": score,
        "signal": signal,
        "price": current_price,
    }
    _analysis_logs.append(log_entry)
    import asyncio
    # 1. DB Persistence Task
    async def persist_to_db():
        try:
            async with get_db_context() as db:
                new_log = AnalysisHistoryTable(
                    symbol=symbol,
                    score=score,
                    level=level,
                    signal=signal,
                    message=message,
                    current_price=current_price,
                    created_at=now,
                )
                db.add(new_log)
                await db.commit()
        except Exception as e:
            # We don't want to crash the main logic if DB fails
            logging.error(f"Failed to persist analysis log to DB: {e}")
    # 2. Redis Broadcast Task - Broadcast to GLOBAL_EVENTS for real-time updates
    async def broadcast():
        try:
            # from constants import REDIS_CHANNEL_GLOBAL_EVENTS
            redis = await get_redis_client()
            # Send in the format frontend expects: {type: "LOG", data: {...}}
            event = {
                "type": "LOG",
                "data": log_entry,
                "timestamp": log_entry["timestamp"],
            }
            await redis.publish(GLOBAL_EVENTS_CHANNEL, json.dumps(event, default=str))
            # Pool handles the connection
        except Exception as e:
            logger.error(f"Error in admin_utils.py broadcast: {e}")
    # Schedule tasks
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(persist_to_db())
        loop.create_task(broadcast())
    except RuntimeError:
        logger.error("Silent error caught", exc_info=True)  # No loop, skip async tasks
async def clear_analysis_logs():
    """Clear all analysis logs (Memory + DB)"""
    _analysis_logs.clear()
    # Clear DB table
    try:
        async with get_db_context() as db:
            await db.execute(delete(AnalysisHistoryTable))
            await db.execute(delete(BotDecisionLogTable))
            await db.commit()
    except Exception as e:
        logger.error(f"Failed to clear analysis DB: {e}")
async def delete_analysis_logs_range(start_date: str, end_date: str):
    """Delete analysis logs within a date range (Inclusive)"""
    # 1. Clear memory logs in range
    try:
        start_dt = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
    except ValueError:
        # Fallback for simple date format YYYY-MM-DD
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(end_date, "%Y-%m-%d").replace(
            hour=23, minute=59, second=59 # TODO: Extract Magic Number to Constant
        )
    # Filter in-memory logs
    new_logs = deque(maxlen=500) # TODO: Extract Magic Number to Constant
    removed_count = 0
    for log in _analysis_logs:
        try:
            # log['timestamp'] is string "YYYY-MM-DD HH:MM:SS"
            log_dt = datetime.strptime(log["timestamp"], "%Y-%m-%d %H:%M:%S")
            if start_dt <= log_dt <= end_dt:
                removed_count += 1
                continue  # Skip this log (delete it)
            new_logs.append(log)
        except Exception as e:
            logger.warning(f"Error: {e}")
            new_logs.append(log)  # Keep on format error
    # Modify in-place to preserve references
    _analysis_logs.clear()
    _analysis_logs.extend(new_logs)
    # 2. Clear DB logs in range
    try:
        async with get_db_context() as db:
            # 1. Delete from AnalysisHistoryTable (uses created_at)
            stmt1 = delete(AnalysisHistoryTable).where(
                and_(
                    AnalysisHistoryTable.created_at >= start_dt,
                    AnalysisHistoryTable.created_at <= end_dt,
                )
            )
            result1 = await db.execute(stmt1)
            # 2. Delete from BotDecisionLogTable (uses timestamp)
            stmt2 = delete(BotDecisionLogTable).where(
                and_(
                    BotDecisionLogTable.timestamp >= start_dt,
                    BotDecisionLogTable.timestamp <= end_dt,
                )
            )
            result2 = await db.execute(stmt2)
            await db.commit()
            total_deleted = result1.rowcount + result2.rowcount + removed_count
            #             print(f"✅ Deleted {total_deleted} logs (Memory + DB) in range {start_date} - {end_date}")  # nosec B608
            return total_deleted
    except Exception as e:
        #         print(f"❌ Failed to clear analysis DB range: {e}")
        return removed_count
async def clear_logs_by_type(log_type: str):
    """Clear logs by type: SYSTEM, USER_ACTION, or ACCOUNTING"""
    # _analysis_logs is used from module scope
    # Filter in-memory logs - keep only logs that DON'T match the type
    new_logs = deque(maxlen=500) # TODO: Extract Magic Number to Constant
    removed_count = 0
    for log in _analysis_logs:
        entry_type = log.get("log_type", "SYSTEM")  # Default to SYSTEM if not specified
        if entry_type == log_type:
            removed_count += 1
            continue  # Remove this log
        new_logs.append(log)
    _analysis_logs.clear()
    _analysis_logs.extend(new_logs)
    #     print(f"✅ Cleared {removed_count} {log_type} logs from memory")
    return removed_count