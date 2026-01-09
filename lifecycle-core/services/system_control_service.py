from enum import Enum
"""
System Control Service - 7/24 Autonomous System Management
Manages system state, pause/resume operations, and autonomous monitoring
"""
import asyncio
import logging
import signal
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import os
import sys
from sqlalchemy import text

logger = logging.getLogger("system_control")

class SystemState(Enum):
    """System operational states"""
    RUNNING = "running"
    PAUSED = "paused"
    STOPPING = "stopping"
    STARTING = "starting"
    ERROR = "error"

class SystemControlService:
    """Central system control for 7/24 autonomous operation"""
    def __init__(self):
        self.state = SystemState.STARTING
        self.state_changed_at = datetime.now(timezone.utc)
        self.last_health_check = datetime.now(timezone.utc)
        self.health_check_interval = 30  # seconds
        self.auto_restart_enabled = True
        self.max_restart_attempts = 3
        self.restart_attempts = 0
        self.last_restart_at = None
        self.paused_services = set()  # Track which services are paused
        
        # System components that can be controlled
        self.controllable_components = {
            "scheduler": False,  # paused status
            "binance_keepalive": False,
            "stream_manager": False,
            "background_tasks": False,
            "api_endpoints": False,
        }
        
        # Health monitoring
        self.health_monitor_task = None
        self.is_shutting_down = False

    async def initialize(self):
        """Initialize the system control service"""
        logger.info("🔧 Initializing System Control Service...")
        
        # Start health monitoring
        self.health_monitor_task = asyncio.create_task(self._health_monitor())
        
        # Set up signal handlers for graceful shutdown - handled by FastAPI usually but good to have
        try:
            signal.signal(signal.SIGTERM, self._signal_handler)
            signal.signal(signal.SIGINT, self._signal_handler)
        except ValueError:
            # Signals only work in main thread
            pass
            
        self.state = SystemState.RUNNING
        self.state_changed_at = datetime.now(timezone.utc)
        logger.info("✅ System Control Service initialized - Autonomous mode active")
        return True

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"🛑 Received signal {signum} - Initiating graceful shutdown")
        self.is_shutting_down = True
        # Note: Actual shutdown will be handled by FastAPI lifespan

    async def _health_monitor(self):
        """Continuous health monitoring for autonomous operation"""
        while not self.is_shutting_down:
            try:
                await self._perform_health_check()
                await asyncio.sleep(self.health_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Health monitor error: {e}")
                await asyncio.sleep(10)  # Shorter interval on error

    async def _perform_health_check(self):
        """Perform comprehensive system health check"""
        self.last_health_check = datetime.now(timezone.utc)
        try:
            # Check database connectivity
            db_healthy = await self._check_database_health()
            
            # Check Redis connectivity
            redis_healthy = await self._check_redis_health()
            
            # Check critical services
            scheduler_healthy = await self._check_scheduler_health()
            binance_healthy = await self._check_binance_health()
            
            # Determine overall health
            all_healthy = all(
                [db_healthy, redis_healthy, scheduler_healthy, binance_healthy]
            )
            
            if not all_healthy and self.auto_restart_enabled:
                await self._handle_system_degradation()
            
            # Update state if needed
            if self.state == SystemState.ERROR and all_healthy:
                self.state = SystemState.RUNNING
                self.state_changed_at = datetime.now(timezone.utc)
                logger.info("🔄 System recovered from error state")
                
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            if self.state != SystemState.ERROR:
                self.state = SystemState.ERROR
                self.state_changed_at = datetime.now(timezone.utc)

    async def _check_database_health(self) -> bool:
        """Check database connectivity"""
        try:
            from internal.database import check_database_health
            return await check_database_health()
        except Exception as e:
            logger.warning(f"Database health check failed: {e}")
            return False

    async def _check_redis_health(self) -> bool:
        """Check Redis connectivity"""
        try:
            from services.redis_service import get_redis_client
            redis = await get_redis_client()
            await redis.ping()
            return True
        except Exception as e:
            logger.warning(f"Redis health check failed: {e}")
            return False

    async def _check_scheduler_health(self) -> bool:
        """Check scheduler health"""
        try:
            from services.scheduler import is_scheduler_running
            return is_scheduler_running()
        except Exception as e:
            logger.warning(f"Scheduler health check failed: {e}")
            return False

    async def _check_binance_health(self) -> bool:
        """Check Binance connectivity"""
        try:
            from services.binance_keepalive import get_binance_keepalive
            keepalive = get_binance_keepalive()
            status = keepalive.get_status()
            return status.get("spot_available", False) or status.get(
                "futures_available", False
            )
        except Exception as e:
            logger.warning(f"Binance health check failed: {e}")
            return False

    async def _handle_system_degradation(self):
        """Handle system degradation with auto-recovery"""
        if self.restart_attempts >= self.max_restart_attempts:
            logger.critical(
                "🚨 Maximum restart attempts reached - Manual intervention required"
            )
            self.state = SystemState.ERROR
            return
            
        logger.warning(
            f"🔄 System degradation detected - Attempting auto-recovery (attempt {self.restart_attempts + 1}/{self.max_restart_attempts})"
        )
        
        try:
            # Attempt to restart critical services
            await self._restart_critical_services()
            
            self.restart_attempts += 1
            self.last_restart_at = datetime.now(timezone.utc)
            
            # Reset restart attempts after successful recovery
            await asyncio.sleep(60)  # Wait for services to stabilize
            if await self._perform_health_check() and self.state == SystemState.RUNNING:
                self.restart_attempts = 0
                logger.info("✅ System auto-recovery successful")
                
        except Exception as e:
            logger.error(f"Auto-recovery failed: {e}")

    async def _restart_critical_services(self):
        """Restart critical system services"""
        try:
            # Restart scheduler if needed
            if not await self._check_scheduler_health():
                logger.info("🔄 Restarting scheduler...")
                from services.redis_service import get_redis_client
                redis = await get_redis_client()
                from services.scheduler import start_scheduler_service
                await start_scheduler_service(redis)
                
            # Restart Binance keepalive if needed
            if not await self._check_binance_health():
                logger.info("🔄 Restarting Binance keepalive...")
                from services.binance_keepalive import get_binance_keepalive
                keepalive = get_binance_keepalive()
                await keepalive.initialize()
                keepalive.start()
                
        except Exception as e:
            logger.error(f"Critical service restart failed: {e}")
            raise

    async def pause_system(self, component: Optional[str] = None) -> bool:
        """Pause system or specific component"""
        try:
            if component:
                # Pause specific component
                if component not in self.controllable_components:
                    logger.error(f"Unknown component: {component}")
                    return False
                    
                if self.controllable_components[component]:
                    logger.info(f"Component {component} already paused")
                    return True
                    
                success = await self._pause_component(component)
                if success:
                    self.controllable_components[component] = True
                    self.paused_services.add(component)
                    logger.info(f"✅ Component {component} paused")
                return success
            else:
                # Pause entire system
                if self.state == SystemState.PAUSED:
                    logger.info("System already paused")
                    return True
                    
                logger.info("⏸️ Pausing entire system...")
                
                # Pause all components
                success_count = 0
                for comp in self.controllable_components.keys():
                    if await self._pause_component(comp):
                        self.controllable_components[comp] = True
                        self.paused_services.add(comp)
                        success_count += 1
                        
                if success_count == len(self.controllable_components):
                    self.state = SystemState.PAUSED
                    self.state_changed_at = datetime.now(timezone.utc)
                    logger.info("✅ System paused successfully")
                    return True
                else:
                    logger.error(
                        f"Failed to pause {len(self.controllable_components) - success_count} components"
                    )
                    return False
                    
        except Exception as e:
            logger.error(f"Pause operation failed: {e}")
            return False

    async def resume_system(self, component: Optional[str] = None) -> bool:
        """Resume system or specific component"""
        try:
            if component:
                # Resume specific component
                if component not in self.controllable_components:
                    logger.error(f"Unknown component: {component}")
                    return False
                    
                if not self.controllable_components[component]:
                    logger.info(f"Component {component} not paused")
                    return True
                    
                success = await self._resume_component(component)
                if success:
                    self.controllable_components[component] = False
                    self.paused_services.discard(component)
                    logger.info(f"✅ Component {component} resumed")
                return success
            else:
                # Resume entire system
                if self.state == SystemState.RUNNING:
                    logger.info("System already running")
                    return True
                    
                logger.info("▶️ Resuming entire system...")
                
                # Resume all components
                success_count = 0
                for comp in self.controllable_components.keys():
                    if await self._resume_component(comp):
                        self.controllable_components[comp] = False
                        self.paused_services.discard(comp)
                        success_count += 1
                        
                if success_count == len(self.controllable_components):
                    self.state = SystemState.RUNNING
                    self.state_changed_at = datetime.now(timezone.utc)
                    logger.info("✅ System resumed successfully")
                    return True
                else:
                    logger.error(
                        f"Failed to resume {len(self.controllable_components) - success_count} components"
                    )
                    return False
                    
        except Exception as e:
            logger.error(f"Resume operation failed: {e}")
            return False

    async def _pause_component(self, component: str) -> bool:
        """Pause a specific component"""
        try:
            if component == "scheduler":
                from services.scheduler import pause_scheduler
                return await pause_scheduler()
            elif component == "binance_keepalive":
                from services.binance_keepalive import get_binance_keepalive
                keepalive = get_binance_keepalive()
                await keepalive.stop()
                return True
            elif component == "stream_manager":
                from services.binance_stream import get_stream_manager
                stream_manager = get_stream_manager()
                await stream_manager.stop()
                return True
            elif component == "background_tasks":
                # Pause major background tasks
                logger.info("Background tasks pause requested (implementation needed)")
                return True
            elif component == "api_endpoints":
                # API endpoints are always available for control
                logger.info(
                    "API endpoints cannot be paused (always available for control)"
                )
                return False
            else:
                logger.error(f"Unknown component for pause: {component}")
                return False
        except Exception as e:
            logger.error(f"Failed to pause component {component}: {e}")
            return False

    async def _resume_component(self, component: str) -> bool:
        """Resume a specific component"""
        try:
            if component == "scheduler":
                from services.scheduler import resume_scheduler
                return await resume_scheduler()
            elif component == "binance_keepalive":
                from services.binance_keepalive import get_binance_keepalive
                keepalive = get_binance_keepalive()
                await keepalive.initialize()
                keepalive.start()
                return True
            elif component == "stream_manager":
                from services.binance_stream import get_stream_manager
                stream_manager = get_stream_manager()
                await stream_manager.start()
                return True
            elif component == "background_tasks":
                # Resume major background tasks
                logger.info("Background tasks resume requested (implementation needed)")
                return True
            elif component == "api_endpoints":
                logger.info("API endpoints always available")
                return True
            else:
                logger.error(f"Unknown component for resume: {component}")
                return False
        except Exception as e:
            logger.error(f"Failed to resume component {component}: {e}")
            return False

    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        return {
            "state": self.state.value,
            "state_changed_at": self.state_changed_at.isoformat(),
            "last_health_check": self.last_health_check.isoformat(),
            "uptime_seconds": (
                datetime.now(timezone.utc) - self.state_changed_at
            ).total_seconds(),
            "auto_restart_enabled": self.auto_restart_enabled,
            "restart_attempts": self.restart_attempts,
            "max_restart_attempts": self.max_restart_attempts,
            "last_restart_at": (
                self.last_restart_at.isoformat() if self.last_restart_at else None
            ),
            "paused_services": list(self.paused_services),
            "component_status": self.controllable_components.copy(),
            "health_check_interval": self.health_check_interval,
            "is_healthy": self.state in [SystemState.RUNNING, SystemState.STARTING],
        }

    async def shutdown(self):
        """Graceful shutdown"""
        logger.info("🛑 Shutting down System Control Service...")
        self.is_shutting_down = True
        self.state = SystemState.STOPPING
        # Cancel health monitor
        if self.health_monitor_task:
            self.health_monitor_task.cancel()
            try:
                await self.health_monitor_task
            except asyncio.CancelledError:
                pass
        logger.info("✅ System Control Service shut down")

# Global instance
_system_control_service = None

def get_system_control_service() -> SystemControlService:
    """Get the global system control service instance"""
    global _system_control_service
    if _system_control_service is None:
        _system_control_service = SystemControlService()
    return _system_control_service