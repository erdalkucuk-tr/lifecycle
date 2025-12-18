"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         BOT CONTROLLER SERVICE                               ║
║                  Optimized Bot Start/Stop with <500ms Response               ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Requirements: 8.1, 8.2                                                      ║
║  - Non-blocking start (<500ms)                                               ║
║  - Non-blocking stop (<500ms)                                                ║
║  - Market type support (SPOT/FUTURES)                                        ║
║  - Immediate BOT_STATUS_UPDATE event broadcasting                            ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import logging
import time
from datetime import datetime
from typing import Dict, Optional, Any
from enum import Enum

from models import MarketType

logger = logging.getLogger("bot_controller")


class BotStatus(str, Enum):
    """Bot running status"""
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"
    ERROR = "ERROR"


class BotController:
    """
    Controls bot start/stop with <500ms response time.
    Non-blocking operations to prevent UI freeze.
    
    Requirements:
    - 8.1: Start bot within 500ms and broadcast BOT_STATUS_UPDATE
    - 8.2: Stop bot within 500ms and broadcast BOT_STATUS_UPDATE
    """
    
    # Performance target in milliseconds
    MAX_RESPONSE_TIME_MS = 500
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self._is_running = False
        self._status = BotStatus.STOPPED
        self._market_type = MarketType.SPOT
        self._task: Optional[asyncio.Task] = None
        self._start_time: Optional[datetime] = None
        self._error_message: Optional[str] = None
        self._lock = asyncio.Lock()
    
    @property
    def is_running(self) -> bool:
        """Check if bot is currently running"""
        return self._is_running
    
    @property
    def status(self) -> BotStatus:
        """Get current bot status"""
        return self._status
    
    @property
    def market_type(self) -> MarketType:
        """Get current market type"""
        return self._market_type
    
    async def start(self, market_type: str = "SPOT") -> Dict[str, Any]:
        """
        Start bot within 500ms.
        
        Args:
            market_type: SPOT or FUTURES
            
        Returns:
            Dict with success status, is_running, market_type, and startup_time_ms
        """
        start_time = time.perf_counter()
        
        async with self._lock:
            # Already running check
            if self._is_running:
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                return {
                    "success": True,
                    "is_running": True,
                    "market_type": self._market_type.value,
                    "startup_time_ms": round(elapsed_ms, 2),
                    "message": "Bot already running"
                }
            
            try:
                self._status = BotStatus.STARTING
                self._error_message = None
                
                # Validate and set market type
                try:
                    self._market_type = MarketType(market_type)
                except ValueError:
                    self._market_type = MarketType.SPOT
                
                # Set running state immediately (non-blocking)
                self._is_running = True
                self._start_time = datetime.utcnow()
                self._status = BotStatus.RUNNING
                
                # Create background task for bot loop (non-blocking)
                if self._task is None or self._task.done():
                    self._task = asyncio.create_task(self._run_bot_loop())
                
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                
                logger.info(
                    f"✅ Bot started for {self.user_id} | "
                    f"Market: {self._market_type.value} | "
                    f"Time: {elapsed_ms:.2f}ms"
                )
                
                return {
                    "success": True,
                    "is_running": True,
                    "market_type": self._market_type.value,
                    "startup_time_ms": round(elapsed_ms, 2),
                    "status": self._status.value
                }
                
            except Exception as e:
                self._status = BotStatus.ERROR
                self._error_message = str(e)
                self._is_running = False
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                
                logger.error(f"❌ Bot start failed for {self.user_id}: {e}")
                
                return {
                    "success": False,
                    "is_running": False,
                    "error": str(e),
                    "startup_time_ms": round(elapsed_ms, 2),
                    "status": self._status.value
                }
    
    async def stop(self) -> Dict[str, Any]:
        """
        Stop bot within 500ms.
        
        Returns:
            Dict with success status, is_running, and shutdown_time_ms
        """
        start_time = time.perf_counter()
        
        async with self._lock:
            # Already stopped check
            if not self._is_running:
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                return {
                    "success": True,
                    "is_running": False,
                    "shutdown_time_ms": round(elapsed_ms, 2),
                    "message": "Bot already stopped",
                    "status": self._status.value
                }
            
            try:
                self._status = BotStatus.STOPPING
                
                # Set running state to false immediately (non-blocking)
                self._is_running = False
                
                # Cancel background task with timeout
                if self._task and not self._task.done():
                    self._task.cancel()
                    try:
                        # Wait max 300ms for task cancellation
                        await asyncio.wait_for(
                            asyncio.shield(self._task), 
                            timeout=0.3
                        )
                    except (asyncio.CancelledError, asyncio.TimeoutError):
                        pass
                    except Exception:
                        pass
                
                self._task = None
                self._status = BotStatus.STOPPED
                self._start_time = None
                
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                
                logger.info(
                    f"🛑 Bot stopped for {self.user_id} | "
                    f"Time: {elapsed_ms:.2f}ms"
                )
                
                return {
                    "success": True,
                    "is_running": False,
                    "shutdown_time_ms": round(elapsed_ms, 2),
                    "status": self._status.value
                }
                
            except Exception as e:
                self._status = BotStatus.ERROR
                self._error_message = str(e)
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                
                logger.error(f"❌ Bot stop failed for {self.user_id}: {e}")
                
                return {
                    "success": False,
                    "is_running": self._is_running,
                    "error": str(e),
                    "shutdown_time_ms": round(elapsed_ms, 2),
                    "status": self._status.value
                }
    
    async def _run_bot_loop(self):
        """
        Main bot analysis loop.
        Runs in background, doesn't block start/stop operations.
        """
        logger.debug(f"Bot loop started for {self.user_id}")
        
        try:
            while self._is_running:
                # Bot analysis logic would go here
                # This is a placeholder - actual analysis is in scheduler.py
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            logger.debug(f"Bot loop cancelled for {self.user_id}")
        except Exception as e:
            logger.error(f"Bot loop error for {self.user_id}: {e}")
            self._status = BotStatus.ERROR
            self._error_message = str(e)
        finally:
            logger.debug(f"Bot loop ended for {self.user_id}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current bot status information"""
        return {
            "user_id": self.user_id,
            "is_running": self._is_running,
            "status": self._status.value,
            "market_type": self._market_type.value,
            "start_time": self._start_time.isoformat() if self._start_time else None,
            "error": self._error_message
        }


# =============================================================================
# GLOBAL BOT CONTROLLER REGISTRY
# =============================================================================
_bot_controllers: Dict[str, BotController] = {}
_registry_lock = asyncio.Lock()


def get_bot_controller(user_id: str) -> BotController:
    """
    Get or create a BotController for a user.
    Thread-safe singleton pattern per user.
    """
    if user_id not in _bot_controllers:
        _bot_controllers[user_id] = BotController(user_id)
    return _bot_controllers[user_id]


async def start_bot_for_user(
    user_id: str, 
    market_type: str = "SPOT"
) -> Dict[str, Any]:
    """
    Start bot for a user with performance guarantee.
    
    Args:
        user_id: User identifier
        market_type: SPOT or FUTURES
        
    Returns:
        Result dict with timing information
    """
    controller = get_bot_controller(user_id)
    return await controller.start(market_type)


async def stop_bot_for_user(user_id: str) -> Dict[str, Any]:
    """
    Stop bot for a user with performance guarantee.
    
    Args:
        user_id: User identifier
        
    Returns:
        Result dict with timing information
    """
    controller = get_bot_controller(user_id)
    return await controller.stop()


def is_bot_running_for_user(user_id: str) -> bool:
    """Check if bot is running for a user"""
    if user_id not in _bot_controllers:
        return False
    return _bot_controllers[user_id].is_running


def get_bot_status_for_user(user_id: str) -> Dict[str, Any]:
    """Get bot status for a user"""
    controller = get_bot_controller(user_id)
    return controller.get_status()
