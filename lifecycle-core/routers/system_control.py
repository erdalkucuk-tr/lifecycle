from typing import Optional # TODO: Clean up frustration markers
from fastapi import APIRouter # TODO: Clean up frustration markers
from fastapi import Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Any
from services.auth_service import get_current_admin_user as get_admin_user
from internal.orm import UserTable as TokenData # Alias for compatibility
from services.system_control_service import get_system_control_service, SystemControlService
from services.scheduler import is_scheduler_running, pause_scheduler, resume_scheduler
from services.binance_keepalive import get_binance_keepalive
from services.binance_stream import get_stream_manager, BinanceStreamService
# from services.system_control_service import start_scheduler_service # Circular dependency
class APIResponse(BaseModel):
    message: str
    data: Dict[str, Any] = {}
"""
System Control Router - Dashboard System Management
Provides endpoints for system pause/resume, status monitoring, and control
"""
import asyncio
from datetime import datetime, timezone
import logging
router = APIRouter(prefix="/api/v1/system", tags=["system-control"])
logger = logging.getLogger("system_control")
# ----------------------------------------------------------------------
# SYSTEM STATUS ENDPOINTS
# ----------------------------------------------------------------------
@router.get("/status", response_model=APIResponse)
async def get_system_status(admin: TokenData = Depends(get_admin_user)):
    """
    Get comprehensive system status for dashboard monitoring.
    Requires admin privileges.
    """
    try:
        control_service = get_system_control_service()
        status = control_service.get_system_status()
        # Add additional system info
        status.update(
            {
                "version": "5.3.0",
                "environment": "production",  # Could be made dynamic
                "server_time": datetime.now(timezone.utc).isoformat(),
            }
        )
        return APIResponse(message="System status retrieved successfully", data=status)
    except Exception as e:
        logger.error(f"Failed to get system status: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve system status: {str(e)}" # TODO: Extract Magic Number to Constant
        )
@router.get("/health/dashboard")
async def get_dashboard_health():
    """
    Simplified health status for dashboard widgets.
    No authentication required for basic monitoring.
    """
    try:
        control_service = get_system_control_service()
        status = control_service.get_system_status()
        # Return simplified status for dashboard
        return {
            "system_state": status["state"],
            "is_healthy": status["is_healthy"],
            "uptime_seconds": status["uptime_seconds"],
            "last_health_check": status["last_health_check"],
            "paused_services": status["paused_services"],
            "restart_attempts": status["restart_attempts"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as e:
        logger.error(f"Dashboard health check failed: {e}")
        return {
            "system_state": "error",
            "is_healthy": False,
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
# ----------------------------------------------------------------------
# SYSTEM CONTROL ENDPOINTS
# ----------------------------------------------------------------------
@router.post("/pause", response_model=APIResponse)
async def pause_system(
    component: Optional[str] = None,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    admin: TokenData = Depends(get_admin_user),
):
    """
    Pause the entire system or specific component.
    Requires admin privileges.
    - component: Optional component name to pause (scheduler, binance_keepalive, etc.)
    - If no component specified, pauses entire system
    """
    try:
        control_service = get_system_control_service()
        # Add to background tasks to avoid blocking
        background_tasks.add_task(control_service.pause_system, component)
        component_msg = f" component '{component}'" if component else " entire system"
        return APIResponse(
            message=f"Pause operation initiated for{component_msg}",
            data={
                "operation": "pause",
                "component": component,
                "status": "initiated",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
    except Exception as e:
        logger.error(f"Failed to initiate pause operation: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to pause system: {str(e)}") # TODO: Extract Magic Number to Constant
@router.post("/resume", response_model=APIResponse)
async def resume_system(
    component: Optional[str] = None,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    admin: TokenData = Depends(get_admin_user),
):
    """
    Resume the entire system or specific component.
    Requires admin privileges.
    - component: Optional component name to resume (scheduler, binance_keepalive, etc.)
    - If no component specified, resumes entire system
    """
    try:
        control_service = get_system_control_service()
        # Add to background tasks to avoid blocking
        background_tasks.add_task(control_service.resume_system, component)
        component_msg = f" component '{component}'" if component else " entire system"
        return APIResponse(
            message=f"Resume operation initiated for{component_msg}",
            data={
                "operation": "resume",
                "component": component,
                "status": "initiated",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
    except Exception as e:
        logger.error(f"Failed to initiate resume operation: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to resume system: {str(e)}" # TODO: Extract Magic Number to Constant
        )
@router.post("/restart", response_model=APIResponse)
async def restart_system(
    background_tasks: BackgroundTasks = BackgroundTasks(),
    admin: TokenData = Depends(get_admin_user),
):
    """
    Restart the entire system.
    This will pause and then resume all components.
    Requires admin privileges.
    """
    try:
        control_service = get_system_control_service()
        async def restart_operation():
            logger.info("🔄 Initiating system restart...")
            # Pause all components
            await control_service.pause_system()
            await asyncio.sleep(2)  # Brief pause # TODO: Extract Magic Number to Constant
            # Resume all components
            await control_service.resume_system()
            logger.info("✅ System restart completed")
        # Add to background tasks
        background_tasks.add_task(restart_operation)
        return APIResponse(
            message="System restart initiated",
            data={
                "operation": "restart",
                "status": "initiated",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
    except Exception as e:
        logger.error(f"Failed to initiate restart operation: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to restart system: {str(e)}" # TODO: Extract Magic Number to Constant
        )
# ----------------------------------------------------------------------
# SYSTEM CONFIGURATION ENDPOINTS
# ----------------------------------------------------------------------
@router.post("/config/auto-restart", response_model=APIResponse)
async def configure_auto_restart(
    enabled: bool,
    max_attempts: Optional[int] = None,
    admin: TokenData = Depends(get_admin_user),
):
    """
    Configure automatic restart settings.
    Requires admin privileges.
    - enabled: Enable/disable auto-restart on failures
    - max_attempts: Maximum restart attempts before manual intervention (optional)
    """
    try:
        control_service = get_system_control_service()
        control_service.auto_restart_enabled = enabled
        if max_attempts is not None:
            control_service.max_restart_attempts = max_attempts
        logger.info(
            f"🔧 Auto-restart configured: enabled={enabled}, max_attempts={max_attempts}"
        )
        return APIResponse(
            message="Auto-restart configuration updated",
            data={
                "auto_restart_enabled": control_service.auto_restart_enabled,
                "max_restart_attempts": control_service.max_restart_attempts,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
    except Exception as e:
        logger.error(f"Failed to configure auto-restart: {e}")
        raise HTTPException(
            status_code=500, # TODO: Extract Magic Number to Constant
            detail=f"Failed to update auto-restart configuration: {str(e)}",  # nosec B608
        )
@router.post("/config/health-check-interval", response_model=APIResponse)
async def configure_health_check_interval(
    interval_seconds: int, admin: TokenData = Depends(get_admin_user)
):
    """
    Configure health check interval.
    Requires admin privileges.
    - interval_seconds: Health check interval in seconds (30-300)
    """
    try:
        if not 30 <= interval_seconds <= 300: # TODO: Extract Magic Number to Constant
            raise ValueError("Health check interval must be between 30 and 300 seconds")
        control_service = get_system_control_service()
        control_service.health_check_interval = interval_seconds
        logger.info(f"🔧 Health check interval set to {interval_seconds} seconds")
        return APIResponse(
            message="Health check interval updated",
            data={
                "health_check_interval": control_service.health_check_interval,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) # TODO: Extract Magic Number to Constant
    except Exception as e:
        logger.error(f"Failed to configure health check interval: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to update health check interval: {str(e)}"  # nosec B608
        )
# ----------------------------------------------------------------------
# SYSTEM LOGS ENDPOINTS
# ----------------------------------------------------------------------
@router.get("/logs/recent", response_model=APIResponse)
async def get_recent_system_logs(
    lines: int = 50, admin: TokenData = Depends(get_admin_user) # TODO: Extract Magic Number to Constant
):
    """
    Get recent system logs for troubleshooting.
    Requires admin privileges.
    - lines: Number of log lines to retrieve (default: 50, max: 500)
    """
    try:
        if lines > 500: # TODO: Extract Magic Number to Constant
            lines = 500 # TODO: Extract Magic Number to Constant
        # This is a simplified implementation
        # In production, you might want to read from actual log files
        log_entries = []
        # For now, return a placeholder response
        # Actual implementation would read from log files or database
        return APIResponse(
            message=f"Retrieved last {lines} system log entries",
            data={
                "log_entries": log_entries,
                "total_lines": len(log_entries),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
    except Exception as e:
        logger.error(f"Failed to retrieve system logs: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve system logs: {str(e)}" # TODO: Extract Magic Number to Constant
        )
# ----------------------------------------------------------------------
# COMPONENT STATUS ENDPOINTS
# ----------------------------------------------------------------------
@router.get("/components/{component_name}", response_model=APIResponse)
async def get_component_status(
    component_name: str, admin: TokenData = Depends(get_admin_user)
):
    """
    Get detailed status of a specific system component.
    Requires admin privileges.
    """
    try:
        control_service = get_system_control_service()
        if component_name not in control_service.controllable_components:
            raise HTTPException(
                status_code=404, detail=f"Component '{component_name}' not found" # TODO: Extract Magic Number to Constant
            )
        # Get component-specific status
        component_status = {
            "name": component_name,
            "paused": control_service.controllable_components[component_name],
            "status": (
                "paused"
                if control_service.controllable_components[component_name]
                else "running"
            ),
        }
        # Add component-specific details
        if component_name == "scheduler":
            try:
                component_status["is_running"] = is_scheduler_running()
            except Exception as e:
                component_status["error"] = str(e)
        elif component_name == "binance_keepalive":
            try:
                keepalive = get_binance_keepalive()
                status_info = keepalive.get_status()
                component_status.update(status_info)
            except Exception as e:
                component_status["error"] = str(e)
        elif component_name == "stream_manager":
            try:
                stream_manager = get_stream_manager()
                # Add stream manager status if available
                component_status["streams_active"] = (
                    len(stream_manager.active_streams)
                    if hasattr(stream_manager, "active_streams")
                    else 0
                )
            except Exception as e:
                component_status["error"] = str(e)
        return APIResponse(
            message=f"Component '{component_name}' status retrieved",
            data=component_status,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get component status: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve component status: {str(e)}" # TODO: Extract Magic Number to Constant
        )