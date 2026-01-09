"""
Audit Log Service - Security and Compliance Logging
Tracks all critical user and admin actions for security auditing.
"""
import logging
import json
from typing import Optional, Dict, Any
from datetime import timezone, datetime
import sys
import os
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from sqlalchemy import select, desc
from internal.config import get_redis_url, REDIS_CHANNELS
from internal.database import get_db_context
from internal.orm import AuditLogTable
from internal.redis_utils import get_redis_client
_REDIS_URL = get_redis_url()
REDIS_CHANNEL_AUDIT_LOGS = REDIS_CHANNELS["AUDIT_LOGS"]
REDIS_CHANNEL_USER_UPDATES = REDIS_CHANNELS["USER_UPDATES"]
REDIS_CHANNEL_KYC_UPDATES = REDIS_CHANNELS["KYC_UPDATES"]
logger = logging.getLogger("lifecycle-audit")
class AuditLogService:
    """Service for creating and querying audit logs"""
    async def log_action( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (109 lines). Extract helper functions from log_action()
    # TODO: Refactor - Function too long (108 lines). Extract helper functions from log_action()
    # TODO: Refactor - Function too long (107 lines). Extract helper functions from log_action()
    # TODO: Refactor - Function too long (106 lines). Extract helper functions from log_action()
    # TODO: Refactor - Function too long (105 lines). Extract helper functions from log_action()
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
        Log an action to the audit trail
        Args:
            action: Action type (e.g., "USER_LOGIN", "USER_APPROVED", "API_KEY_ADDED")
            user_id: ID of the user performing the action
            admin_id: ID of the admin (if action was by admin)
            resource_type: Type of resource affected (e.g., "user", "api_key")
            resource_id: ID of the affected resource
            details: Additional details as dictionary
            ip_address: IP address of the requester
            user_agent: User agent string
            status: Status of the action (SUCCESS, FAILED, PENDING)
            error_message: Error message if action failed
        Returns:
            bool: True if logged successfully
        """
        try:
            async with get_db_context() as db:
                log_entry = AuditLogTable(
                    user_id=user_id,
                    admin_id=admin_id,
                    action=action,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    details=json.dumps(details) if details else None,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    status=status,
                    error_message=error_message,
                )
                db.add(log_entry)
                await db.commit()
                # SECURITY: Sanitize log output to prevent log injection (CWE-117)
                safe_action = str(action).replace("\n", "").replace("\r", "")[:50] # TODO: Extract Magic Number to Constant
                safe_ip = (
                    str(ip_address).replace("\n", "").replace("\r", "")[:45] # TODO: Extract Magic Number to Constant
                    if ip_address
                    else "N/A"
                )
                logger.info(
                    f"✅ AUDIT LOG: {safe_action} | user_id={user_id} | admin_id={admin_id} | status={status} | ip={safe_ip}"
                )
                # Publish to Redis for real-time updates
                try:
                    redis = await get_redis_client()
                    event_data = {
                        "id": log_entry.id,
                        "action": action,
                        "user_id": user_id,
                        "admin_id": admin_id,
                        "status": status,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                    # 1. Always publish to AUDIT_LOGS
                    await redis.publish(
                        REDIS_CHANNEL_AUDIT_LOGS, json.dumps(event_data)
                    )
                    # 2. Check for relevant domain streams
                    if "USER" in action or action in ["LOGIN", "LOGOUT", "REGISTER"]:
                        await redis.publish(
                            REDIS_CHANNEL_USER_UPDATES, json.dumps(event_data)
                        )
                    if "KYC" in action:
                        await redis.publish(
                            REDIS_CHANNEL_KYC_UPDATES, json.dumps(event_data)
                        )
                except Exception as redis_error:
                    logger.warning(
                        f"Failed to publish audit event to Redis: {redis_error}"
                    )
                return True
        except Exception as e:
            # Fallback: Log to file if database fails
            logger.warning(
                f"⚠️ Database audit log failed, using fallback file logging: {str(e)}"
            )
            # Create audit log entry for file
            log_data = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "action": action,
                "user_id": user_id,
                "admin_id": admin_id,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "details": details,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "status": status,
                "error_message": error_message,
            }
            # Log to console with full details
            logger.info(f"📝 AUDIT LOG (FALLBACK): {json.dumps(log_data, indent=2)}") # TODO: Extract Magic Number to Constant
            return True  # Still return True as we logged it
    async def get_logs(
        self,
        user_id: Optional[int] = None,
        admin_id: Optional[int] = None,
        action: Optional[str] = None,
        resource_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list:
        """
        Retrieve audit logs with optional filters
        Args:
            user_id: Filter by user ID
            admin_id: Filter by admin ID
            action: Filter by action type
            resource_type: Filter by resource type
            limit: Maximum number of logs to return
            offset: Offset for pagination
        Returns:
            list: List of audit log entries
        """
        try:
            async with get_db_context() as db:
                query = select(AuditLogTable).order_by(desc(AuditLogTable.timestamp))
                if user_id:
                    query = query.where(AuditLogTable.user_id == user_id)
                if admin_id:
                    query = query.where(AuditLogTable.admin_id == admin_id)
                if action:
                    query = query.where(AuditLogTable.action == action)
                if resource_type:
                    query = query.where(AuditLogTable.resource_type == resource_type)
                query = query.limit(limit).offset(offset)
                result = await db.execute(query)
                logs = result.scalars().all()
                return [
                    {
                        "id": log.id,
                        "user_id": log.user_id,
                        "admin_id": log.admin_id,
                        "action": log.action,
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
            logger.error(f"Failed to retrieve audit logs: {str(e)}")
            return []
    async def get_user_activity(self, user_id: int, limit: int = 50) -> list: # TODO: Extract Magic Number to Constant
        """
        Get recent activity for a specific user
        Args:
            user_id: User ID
            limit: Maximum number of entries
        Returns:
            list: User's recent activity
        """
        return await self.get_logs(user_id=user_id, limit=limit)
    async def get_admin_actions(self, admin_id: int, limit: int = 100) -> list:
        """
        Get actions performed by a specific admin
        Args:
            admin_id: Admin user ID
            limit: Maximum number of entries
        Returns:
            list: Admin's actions
        """
        return await self.get_logs(admin_id=admin_id, limit=limit)
    async def get_security_events(self, limit: int = 100) -> list:
        """
        Get security-related events (failed logins, unauthorized access, etc.)
        Args:
            limit: Maximum number of entries
        Returns:
            list: Security events
        """
        try:
            async with get_db_context() as db:
                query = (
                    select(AuditLogTable)
                    .where(
                        AuditLogTable.action.in_(
                            [
                                "USER_LOGIN_FAILED",
                                "UNAUTHORIZED_ACCESS",
                                "API_KEY_DELETED",
                                "USER_DEACTIVATED",
                                "SUSPICIOUS_ACTIVITY",
                            ]
                        )
                    )
                    .order_by(desc(AuditLogTable.timestamp))
                    .limit(limit)
                )
                result = await db.execute(query)
                logs = result.scalars().all()
                return [
                    {
                        "id": log.id,
                        "user_id": log.user_id,
                        "action": log.action,
                        "details": json.loads(log.details) if log.details else None,
                        "ip_address": log.ip_address,
                        "timestamp": (
                            log.timestamp.isoformat() if log.timestamp else None
                        ),
                    }
                    for log in logs
                ]
        except Exception as e:
            logger.error(f"Failed to retrieve security events: {str(e)}")
            return []
# Singleton instance
_audit_service = AuditLogService()a u d i t _ s e r v i c e   =   _ a u d i t _ s e r v i c e  
 