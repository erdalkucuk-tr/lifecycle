from enum import Enum
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    LOG MANAGER SERVICE                                       ║
║                    Merkezi Konfigürasyon Entegrasyonu                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import json
import sys
import os
from typing import Optional, Dict, Any, List
from datetime import timezone, datetime
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sqlalchemy import select, desc, and_, delete
from internal.config import get_redis_url, REDIS_CHANNELS
from internal.redis_utils import get_redis_client
from internal.database import get_db_context
from internal.orm import AuditLogTable
_REDIS_URL = get_redis_url()
REDIS_CHANNEL_LOGS = REDIS_CHANNELS["SYSTEM_LOGS"]
_CENTRAL_CONFIG_LOADED = True
logger = logging.getLogger("lifecycle-log-manager")
class LogCategory(str, Enum):
    """Log categories for categorized management"""
    SYSTEM = "SYSTEM"
    USER_ACTIVITY = "USER_ACTIVITY"
    ACCOUNTING = "ACCOUNTING"
# Action to Category mapping
ACTION_CATEGORY_MAP = {
    # SYSTEM actions
    "SYSTEM_START": LogCategory.SYSTEM,
    "SYSTEM_STOP": LogCategory.SYSTEM,
    "SYSTEM_ERROR": LogCategory.SYSTEM,
    "SYSTEM_CONFIG_CHANGE": LogCategory.SYSTEM,
    "BOT_START": LogCategory.SYSTEM,
    "BOT_STOP": LogCategory.SYSTEM,
    "BOT_ERROR": LogCategory.SYSTEM,
    "WEBSOCKET_CONNECT": LogCategory.SYSTEM,
    "WEBSOCKET_DISCONNECT": LogCategory.SYSTEM,
    "SCHEDULER_RUN": LogCategory.SYSTEM,
    "DATABASE_ERROR": LogCategory.SYSTEM,
    "REDIS_ERROR": LogCategory.SYSTEM,
    "API_ERROR": LogCategory.SYSTEM,
    # USER_ACTIVITY actions
    "USER_LOGIN": LogCategory.USER_ACTIVITY,
    "USER_LOGOUT": LogCategory.USER_ACTIVITY,
    "USER_LOGIN_FAILED": LogCategory.USER_ACTIVITY,
    "USER_REGISTER": LogCategory.USER_ACTIVITY,
    "USER_APPROVED": LogCategory.USER_ACTIVITY,
    "USER_REJECTED": LogCategory.USER_ACTIVITY,
    "USER_DEACTIVATED": LogCategory.USER_ACTIVITY,
    "USER_PROFILE_UPDATE": LogCategory.USER_ACTIVITY,
    "USER_SETTINGS_CHANGE": LogCategory.USER_ACTIVITY,
    "API_KEY_ADDED": LogCategory.USER_ACTIVITY,
    "API_KEY_DELETED": LogCategory.USER_ACTIVITY,
    "KYC_SUBMITTED": LogCategory.USER_ACTIVITY,
    "KYC_VERIFIED": LogCategory.USER_ACTIVITY,
    "KYC_REJECTED": LogCategory.USER_ACTIVITY,
    "TOTP_ENABLED": LogCategory.USER_ACTIVITY,
    "TOTP_DISABLED": LogCategory.USER_ACTIVITY,
    "PASSWORD_CHANGE": LogCategory.USER_ACTIVITY,
    "UNAUTHORIZED_ACCESS": LogCategory.USER_ACTIVITY,
    "SUSPICIOUS_ACTIVITY": LogCategory.USER_ACTIVITY,
    # ACCOUNTING actions
    "POSITION_OPENED": LogCategory.ACCOUNTING,
    "POSITION_CLOSED": LogCategory.ACCOUNTING,
    "ORDER_PLACED": LogCategory.ACCOUNTING,
    "ORDER_FILLED": LogCategory.ACCOUNTING,
    "ORDER_CANCELLED": LogCategory.ACCOUNTING,
    "TRADE_EXECUTED": LogCategory.ACCOUNTING,
    "BALANCE_UPDATE": LogCategory.ACCOUNTING,
    "BALANCE_DEPOSIT": LogCategory.ACCOUNTING,
    "BALANCE_WITHDRAW": LogCategory.ACCOUNTING,
    "PNL_REALIZED": LogCategory.ACCOUNTING,
    "MARGIN_CALL": LogCategory.ACCOUNTING,
    "LIQUIDATION": LogCategory.ACCOUNTING,
    "FEE_CHARGED": LogCategory.ACCOUNTING,
}
def get_category_for_action(action: str) -> LogCategory:
    """
    Get the category for a given action.
    Defaults to SYSTEM if action is not mapped.
    """
    return ACTION_CATEGORY_MAP.get(action, LogCategory.SYSTEM)
def get_actions_for_category(category: LogCategory) -> List[str]:
    """Get all actions that belong to a specific category"""
    return [action for action, cat in ACTION_CATEGORY_MAP.items() if cat == category]
class LogManager:
    """
    Manages logs with separate deletion for each category.
    Supports date range filtering for targeted log management.
    """
    async def log_entry(
        self,
        action: str,
        user_id: Optional[int] = None,
        admin_id: Optional[int] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        status: str = "SUCCESS",
        error_message: Optional[str] = None,
    ) -> bool:
        """
        Create a log entry with automatic category assignment.
        Args:
            action: Action type (e.g., "USER_LOGIN", "POSITION_OPENED")
            user_id: ID of the user performing the action
            admin_id: ID of the admin (if action was by admin)
            resource_type: Type of resource affected
            resource_id: ID of the affected resource
            details: Additional details as dictionary
            ip_address: IP address of the requester
            user_agent: User agent string
            status: Status of the action (SUCCESS, FAILED, PENDING)
            error_message: Error message if action failed
        Returns:
            bool: True if logged successfully
        """
        category = get_category_for_action(action)
        try:
            async with get_db_context() as db:
                # Add category to details for filtering
                log_details = details.copy() if details else {}
                log_details["_category"] = category.value
                log_entry = AuditLogTable(
                    user_id=user_id,
                    admin_id=admin_id,
                    action=action,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    details=json.dumps(log_details, default=str),
                    ip_address=ip_address,
                    user_agent=user_agent,
                    status=status,
                    error_message=error_message,
                )
                db.add(log_entry)
                await db.commit()
                logger.info(
                    f"✅ LOG [{category.value}]: {action} | "
                    f"user_id={user_id} | status={status}"
                )
                return True
        except Exception as e:
            logger.error(f"Failed to create log entry: {str(e)}")
            return False
    async def get_logs(
        self,
        category: Optional[LogCategory] = None,
        user_id: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve logs with optional filtering by category and date range.
        Args:
            category: Filter by log category (SYSTEM, USER_ACTIVITY, ACCOUNTING)
            user_id: Filter by user ID
            start_date: Filter logs from this date
            end_date: Filter logs until this date
            limit: Maximum number of logs to return
            offset: Offset for pagination
        Returns:
            list: List of log entries
        """
        try:
            async with get_db_context() as db:
                query = select(AuditLogTable).order_by(desc(AuditLogTable.timestamp))
                conditions = []
                # Filter by category (using action mapping)
                if category:
                    category_actions = get_actions_for_category(category)
                    if category_actions:
                        conditions.append(AuditLogTable.action.in_(category_actions))
                # Filter by user
                if user_id:
                    conditions.append(AuditLogTable.user_id == user_id)
                # Filter by date range
                if start_date:
                    conditions.append(AuditLogTable.timestamp >= start_date)
                if end_date:
                    conditions.append(AuditLogTable.timestamp <= end_date)
                if conditions:
                    query = query.where(and_(*conditions))
                query = query.limit(limit).offset(offset)
                result = await db.execute(query)
                logs = result.scalars().all()
                return [
                    {
                        "id": log.id,
                        "user_id": log.user_id,
                        "admin_id": log.admin_id,
                        "action": log.action,
                        "category": get_category_for_action(log.action).value,
                        "resource_type": log.resource_type,
                        "resource_id": log.resource_id,
                        "details": json.loads(log.details) if log.details else None,
                        "ip_address": log.ip_address,
                        "user_agent": log.user_agent,
                        "status": log.status,
                        "error_message": log.error_message,
                        "timestamp": (
                            log.timestamp.isoformat() if log.timestamp else None
                        ),
                    }
                    for log in logs
                ]
        except Exception as e:
            logger.error(f"Failed to retrieve logs: {str(e)}")
            return []
    async def delete_logs(
        self,
        category: LogCategory,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Delete logs by category and optional date range.
        Args:
            category: Log category to delete (SYSTEM, USER_ACTIVITY, ACCOUNTING)
            start_date: Delete logs from this date (optional)
            end_date: Delete logs until this date (optional)
        Returns:
            Dict with deletion results including count and date_range
        """
        try:
            async with get_db_context() as db:
                # Get actions for this category
                category_actions = get_actions_for_category(category)
                if not category_actions:
                    return {
                        "success": False,
                        "category": category.value,
                        "count": 0,
                        "error": "No actions mapped to this category",
                    }
                # Build delete conditions
                conditions = [AuditLogTable.action.in_(category_actions)]
                if start_date:
                    conditions.append(AuditLogTable.timestamp >= start_date)
                if end_date:
                    conditions.append(AuditLogTable.timestamp <= end_date)
                # First count how many will be deleted
                count_query = select(AuditLogTable).where(and_(*conditions))
                count_result = await db.execute(count_query)
                count = len(count_result.scalars().all())
                # Perform deletion
                delete_stmt = delete(AuditLogTable).where(and_(*conditions))
                await db.execute(delete_stmt)
                await db.commit()
                # Build date range string for response
                date_range = None
                if start_date or end_date:
                    start_str = start_date.isoformat() if start_date else "beginning"
                    end_str = end_date.isoformat() if end_date else "now"
                    date_range = f"{start_str} to {end_str}"
                logger.info(
                    f"🗑️ DELETED {count} logs | category={category.value} | "  # nosec B608
                    f"date_range={date_range or 'all'}"
                )
                # Publish deletion event to Redis
                try:
                    redis = await get_redis_client()
                    event_data = {
                        "type": "LOG_DELETED",
                        "category": category.value,
                        "count": count,
                        "date_range": date_range,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                    await redis.publish(REDIS_CHANNEL_LOGS, json.dumps(event_data))
                except Exception as redis_error:
                    logger.warning(
                        f"Failed to publish log deletion event: {redis_error}"
                    )
                return {
                    "success": True,
                    "category": category.value,
                    "count": count,
                    "date_range": date_range,
                }
        except Exception as e:
            logger.error(f"Failed to delete logs: {str(e)}")  # nosec B608
            return {
                "success": False,
                "category": category.value,
                "count": 0,
                "error": str(e),
            }
    async def delete_system_logs(
        self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Delete only SYSTEM category logs"""
        return await self.delete_logs(LogCategory.SYSTEM, start_date, end_date)
    async def delete_user_activity_logs(
        self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Delete only USER_ACTIVITY category logs"""
        return await self.delete_logs(LogCategory.USER_ACTIVITY, start_date, end_date)
    async def delete_accounting_logs(
        self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Delete only ACCOUNTING category logs"""
        return await self.delete_logs(LogCategory.ACCOUNTING, start_date, end_date)
    async def get_log_counts_by_category(self) -> Dict[str, int]:
        """Get count of logs for each category"""
        try:
            counts = {}
            for category in LogCategory: # TODO: Extract Magic Number to Constant
                logs = await self.get_logs(category=category, limit=10000) # TODO: Extract Magic Number to Constant
                counts[category.value] = len(logs)
            return counts
        except Exception as e:
            logger.error(f"Failed to get log counts: {str(e)}")
            return {cat.value: 0 for cat in LogCategory}
# Singleton instance
_log_manager = LogManager()
