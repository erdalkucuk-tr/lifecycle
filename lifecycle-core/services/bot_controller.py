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
import os
import json
import sys
from datetime import timezone, datetime
from typing import Dict, Optional, Any
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from internal.database import get_db_context
from internal.orm import UserTable, MarketType
from internal.redis_utils import get_redis_client_sync
from services.user_service import get_user_api_keys
from enum import Enum
from sqlalchemy import select
from internal.config import (
    get_binance_credentials,
    SOVEREIGN_EMAIL,
)
logger = logging.getLogger("bot_controller")
class BotStatus(str, Enum):
    """Bot running status"""
    _STOPPED = "STOPPED"
    _STARTING = "STARTING"
    _RUNNING = "RUNNING"
    _STOPPING = "STOPPING"
    _ERROR = "ERROR"
class BotController:
    """
    Controls bot start/stop with <500ms response time.
    Non-blocking operations to prevent UI freeze.
    
    AUTONOMOUS NETWORK POLICY:
    - Default: AUTO-START on every deploy/restart
    - User can manually stop/start via UI
    - Analysis runs independently 24/7 regardless of bot state
    
    Requirements:
    - 8.1: Start bot within 500ms and broadcast BOT_STATUS_UPDATE
    - 8.2: Stop bot within 500ms and broadcast BOT_STATUS_UPDATE
    """
    # Performance target in milliseconds
    _MAX_RESPONSE_TIME_MS = 500
    
    # AUTONOMOUS NETWORK: Default to AUTO-START
    _AUTO_START_DEFAULT = True
    
    # Persistence File
    _STATE_FILE = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data",
        "bot_states.json",
    )
    def __init__(self, user_id: str):
        self.user_id = user_id
        # AUTONOMOUS NETWORK: Default to RUNNING state
        self._is_running = self.AUTO_START_DEFAULT
        self._status = BotStatus.RUNNING if self.AUTO_START_DEFAULT else BotStatus.STOPPED
        self._market_type = MarketType.SPOT
        self._task: Optional[asyncio.Task] = None
        self._start_time: Optional[datetime] = datetime.now(timezone.utc) if self.AUTO_START_DEFAULT else None
        self._error_message: Optional[str] = None
        self._last_manual_action: str = "AUTO_START"
        self._last_manual_action_at: Optional[datetime] = datetime.now(timezone.utc)
        self._manually_stopped: bool = False  # Track if user explicitly stopped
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
                    "startup_time_ms": round(elapsed_ms, 2), # TODO: Extract Magic Number to Constant
                    "message": "Bot already running",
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
                self._start_time = datetime.now(timezone.utc)
                self._status = BotStatus.RUNNING
                self._manually_stopped = False  # Clear manual stop flag on start
                # Create background task for bot loop (non-blocking)
                if self._task is None or self._task.done():
                    self._task = asyncio.create_task(self._run_bot_loop())
                # Update Manual Audit (Sovereign Requirement)
                self._last_manual_action = "START"
                self._last_manual_action_at = datetime.now(timezone.utc)
                # Persist state (Strict Synchronization)
                save_all_bot_states()
                save_bot_states_to_redis()  # Redis persistence for container restart
                try:
                    await save_states_to_db()
                except Exception as save_err:
                    logger.error(
                        f"DB Save critical failure on manual start: {save_err}"
                    )
                # ✅ Broadcast status update globally
                from services.event_broadcaster import broadcast_bot_status
                await broadcast_bot_status(
                    is_running=True,
                    user_id=self.user_id,
                    market_type=self._market_type.value,
                )
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                logger.info(
                    f"🚀 [SOVEREIGN-START] Bot started for {self.user_id} | "
                    f"Market: {self._market_type.value} | "
                    f"Time: {elapsed_ms:.2f}ms"
                )
                return {
                    "success": True,
                    "is_running": True,
                    "market_type": self._market_type.value,
                    "startup_time_ms": round(elapsed_ms, 2), # TODO: Extract Magic Number to Constant
                    "status": self._status.value,
                    "last_action": self._last_manual_action,
                }
            except Exception as e:
                self._status = BotStatus.ERROR
                self._error_message = str(e)
                self._is_running = False
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                logger.error(f"❌ Bot start failed for {self.user_id}: {e}")
                # Broadcast failure state
                await broadcast_bot_status(
                    is_running=False, user_id=self.user_id, error=str(e)
                )
                return {
                    "success": False,
                    "is_running": False,
                    "error": str(e),
                    "startup_time_ms": round(elapsed_ms, 2), # TODO: Extract Magic Number to Constant
                    "status": self._status.value,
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
                    "shutdown_time_ms": round(elapsed_ms, 2), # TODO: Extract Magic Number to Constant
                    "message": "Bot already stopped",
                    "status": self._status.value,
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
                        await asyncio.wait_for(asyncio.shield(self._task), timeout=0.3) # TODO: Extract Magic Number to Constant
                    except (asyncio.CancelledError, asyncio.TimeoutError):
                        pass  # Expected when bot is cancelled
                    except Exception as e:
                        logger.error(
                            f"Error during task cancellation in bot_controller.py: {e}"
                        )
                self._task = None
                self._status = BotStatus.STOPPED
                self._start_time = None
                self._manually_stopped = True  # Mark as manually stopped by user
                # Update Manual Audit (Sovereign Requirement)
                self._last_manual_action = "STOP"
                self._last_manual_action_at = datetime.now(timezone.utc)
                # Persist state (Strict Synchronization)
                save_all_bot_states()
                save_bot_states_to_redis()  # Redis persistence for container restart
                try:
                    await save_states_to_db()
                except Exception as save_err:
                    logger.error(f"DB Save critical failure on manual stop: {save_err}")
                # ✅ Broadcast status update globally
                await broadcast_bot_status(is_running=False, user_id=self.user_id)
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                logger.info(
                    f"🛑 [SOVEREIGN-STOP] Bot stopped for {self.user_id} | "
                    f"Time: {elapsed_ms:.2f}ms"
                )
                return {
                    "success": True,
                    "is_running": False,
                    "shutdown_time_ms": round(elapsed_ms, 2), # TODO: Extract Magic Number to Constant
                    "status": self._status.value,
                    "last_action": self._last_manual_action,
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
                    "shutdown_time_ms": round(elapsed_ms, 2), # TODO: Extract Magic Number to Constant
                    "status": self._status.value,
                }
    async def _run_bot_loop(self):
        """
        Main bot analysis loop.
        Runs in background, doesn't block start/stop operations.
        """
        logger.debug(f"Bot loop started for {self.user_id}")
        try:
            while self._is_running:
                # Per-user bot heartbeat loop.
                # Centralized analysis and trade execution are orchestrated by scheduler.py
                # to optimize system resources and ensure synchronized market processing.
                await asyncio.sleep(10)  # Reduced resource usage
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
            "error": self._error_message,
        }
    def check_health(self) -> Dict[str, Any]:
        """Verify internal state consistency"""
        task_health = "OK"
        if self._is_running:
            if not self._task:
                task_health = "MISSING_TASK"
            elif self._task.done():
                try:
                    exc = self._task.exception()
                    task_health = f"TASK_FAILED: {exc}" if exc else "TASK_FINISHED"
                except Exception:
                    task_health = "TASK_FINISHED"
        return {
            "health": "GOOD" if task_health == "OK" else "BAD",
            "task_status": task_health,
            "consistency_check": self._is_running
            == (self._status == BotStatus.RUNNING),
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
    Case-insensitive user_id.
    """
    user_id = user_id.lower().strip()
    if user_id not in _bot_controllers:
        _bot_controllers[user_id] = BotController(user_id)
    return _bot_controllers[user_id]
async def start_bot_for_user(user_id: str, market_type: str = "SPOT") -> Dict[str, Any]:
    """Start bot for a user with performance guarantee."""
    controller = get_bot_controller(user_id)
    result = await controller.start(market_type)
    # Start User Data Stream for real-time balance/order updates
    try:
        from services.user_data_stream import get_user_data_stream_manager
        async with get_db_context() as db:
            keys = await get_user_api_keys(db, user_id)
            if keys and keys.api_key and keys.api_secret:
                stream_manager = get_user_data_stream_manager()
                await stream_manager.start_stream(
                    user_id, keys.api_key, keys.api_secret
                )
                logger.info(f"📡 User Data Stream started for {user_id}")
    except Exception as e:
        logger.warning(f"⚠️ Failed to start User Data Stream for {user_id}: {e}")
    # Add Health Check
    health = controller.check_health()
    result["health_status"] = health
    if health["health"] != "GOOD":
        logger.warning(f"⚠️ Bot started but health check failed for {user_id}: {health}")
    return result
async def stop_bot_for_user(user_id: str) -> Dict[str, Any]:
    """Stop bot for a user with performance guarantee."""
    controller = get_bot_controller(user_id)
    result = await controller.stop()
    # Stop User Data Stream
    try:
        stream_manager = get_user_data_stream_manager()
        await stream_manager.stop_stream(user_id)
        logger.info(f"📡 User Data Stream stopped for {user_id}")
    except Exception as e:
        logger.warning(f"⚠️ Failed to stop User Data Stream for {user_id}: {e}")
    return result
def is_bot_running_for_user(user_id: str) -> bool:
    """Check if bot is running for a user (Case insensitive)"""
    user_id = user_id.lower().strip()
    # If not in memory, it might still be running according to DB
    # However, running bots MUST have a task in memory.
    # If it's not in memory, try to trigger a lazy restoration or just return False.
    if user_id not in _bot_controllers:
        logger.info(
            f"🔍 is_bot_running_for_user: {user_id} not in memory, creating empty controller"
        )
        get_bot_controller(user_id)  # This creates it with default False
        return False
    result = _bot_controllers[user_id].is_running
    return result
def get_bot_status_for_user(user_id: str) -> Dict[str, Any]:
    """Get bot status for a user."""
    controller = get_bot_controller(user_id)
    status = controller.get_status()
    status["health_check"] = controller.check_health()
    return status
def get_active_users() -> Dict[str, Dict[str, Any]]:
    """
    ULTRA-AUTONOMOUS FLEET DISCOVERY.
    Returns ALL approved users. The 'is_active' state is now managed
    100% otonomously by the Sovereign Mind.
    """
    active_users = {}
    # In a real system, this would query the DB for all users with API keys.
    # For now, we use the known controllers, but we bypass the '.is_running' check
    # because the user shouldn't have to think about starting/stopping.
    # This function is used by scheduler to find targets.
    # We will return all controllers we have in memory + potentially trigger a DB sync.
    for user_id, controller in _bot_controllers.items():
        # Policy: If they have a controller (meaning they exist/logged in)
        # and they are not explicitly banned/unapproved.
        active_users[user_id] = {
            "is_active": True,  # Backend decides they are active
            "is_approved": True,
            "email": user_id,
            "market_type": controller.market_type.value,  # Default or tactical selection
        }
    return active_users
def save_all_bot_states():
    """Save all bot states to disk (Sync)"""
    try:
        data = {
            user_id: {
                "is_running": c.is_running,
                "market_type": c.market_type.value,
                "last_manual_action": c._last_manual_action,
                "last_manual_action_at": (
                    c._last_manual_action_at.isoformat()
                    if c._last_manual_action_at
                    else None
                ),
                "manually_stopped": c._manually_stopped,  # Track manual stop
            }
            for user_id, c in _bot_controllers.items()
        }
        os.makedirs(os.path.dirname(BotController._STATE_FILE), exist_ok=True)
        with open(BotController._STATE_FILE, "w") as f:
            json.dump(data, f)
    except Exception as e:
        logger.error(f"Failed to save bot states: {e}")
def load_all_bot_states():
    """
    Load bot states from disk.
    
    AUTONOMOUS NETWORK POLICY:
    - If user manually stopped: Keep stopped
    - Otherwise: AUTO-START
    """
    try:
        if os.path.exists(BotController._STATE_FILE):
            with open(BotController._STATE_FILE, "r") as f:
                data = json.load(f)
            count_started = 0
            count_stopped = 0
            for user_id, state in data.items():
                controller = get_bot_controller(user_id)
                try:
                    controller._market_type = MarketType(
                        state.get("market_type", "SPOT")
                    )
                except (ValueError, KeyError) as e:
                    logger.warning(
                        f"Failed to parse market_type for {user_id}: {e}"
                    )
                    controller._market_type = MarketType.SPOT
                
                # AUTONOMOUS NETWORK POLICY
                manually_stopped = state.get("manually_stopped", False)
                
                if manually_stopped:
                    controller._is_running = False
                    controller._status = BotStatus.STOPPED
                    controller._manually_stopped = True
                    count_stopped += 1
                else:
                    # AUTO-START: Default behavior
                    controller._is_running = True
                    controller._status = BotStatus.RUNNING
                    controller._manually_stopped = False
                    count_started += 1
            logger.info(f"🚀 AUTONOMOUS NETWORK (FILE): {count_started} auto-started, {count_stopped} kept stopped")
    except Exception as e:
        logger.error(f"Failed to load bot states from FILE: {e}")
# Database Persistence Helpers (Async)
async def save_states_to_db():
    """Save bot states to Database (Persistence across container recreation)"""
    try:
        from services.config_service import ConfigService
        data = {
            uid: {
                "is_running": c.is_running,
                "market_type": c.market_type.value,
                "last_manual_action": c._last_manual_action,
                "last_manual_action_at": (
                    c._last_manual_action_at.isoformat()
                    if c._last_manual_action_at
                    else None
                ),
                "manually_stopped": c._manually_stopped,  # Track manual stop state
            }
            for uid, c in _bot_controllers.items()
        }
        async with get_db_context() as db:
            await ConfigService.set_setting(
                db, "BOT_STATES_SNAPSHOT", json.dumps(data), "System"
            )
    except Exception as e:
        logger.error(f"Failed to save bot states to DB: {e}")
async def restore_states_from_db():
    """
    Restore bot states from Database.
    
    AUTONOMOUS NETWORK POLICY:
    - If user manually stopped: Keep stopped
    - Otherwise: AUTO-START (default behavior)
    """
    try:
        async with get_db_context() as db:
            data_str = await ConfigService.get_setting(db, "BOT_STATES_SNAPSHOT", "{}")
        if not data_str or data_str == "{}":
            # No saved state - all bots auto-start by default (handled by BotController.__init__)
            logger.info("🚀 AUTONOMOUS NETWORK: No saved state, all bots will auto-start")
            return
        data = json.loads(data_str)
        count_started = 0
        count_stopped = 0
        for user_id, state in data.items():
            # Normalize key
            user_id = user_id.lower().strip()
            controller = get_bot_controller(user_id)
            # Restore core fields
            controller._last_manual_action = state.get("last_manual_action", "AUTO_START")
            try:
                if state.get("last_manual_action_at"):
                    controller._last_manual_action_at = datetime.fromisoformat(
                        state["last_manual_action_at"]
                    )
            except Exception as e:  # nosec B110
                logger.debug(f"Handled exception: {e}")
            try:
                controller._market_type = MarketType(state.get("market_type", "SPOT"))
            except (ValueError, KeyError):
                controller._market_type = MarketType.SPOT
            
            # AUTONOMOUS NETWORK POLICY:
            # Only keep stopped if user MANUALLY stopped it
            manually_stopped = state.get("manually_stopped", False)
            
            if manually_stopped:
                # User explicitly stopped - respect their choice
                controller._is_running = False
                controller._status = BotStatus.STOPPED
                controller._manually_stopped = True
                if controller._task:
                    controller._task.cancel()
                    controller._task = None
                count_stopped += 1
                logger.info(f"⏸️ [{user_id}] Kept stopped (user preference)")
            else:
                # AUTO-START: Default behavior
                controller._is_running = True
                controller._status = BotStatus.RUNNING
                controller._manually_stopped = False
                controller._start_time = datetime.now(timezone.utc)
                # Start the internal task loop
                if controller._task is None or controller._task.done():
                    controller._task = asyncio.create_task(controller._run_bot_loop())
                count_started += 1
        
        logger.info(
            f"🚀 AUTONOMOUS NETWORK: {count_started} bots auto-started, {count_stopped} kept stopped (user preference)"
        )
    except Exception as e:
        logger.error(f"Failed to restore bot states from DB: {e}")
# Load on startup
# Note: This is synchronous load from file, followed by async DB restore in main.py
load_all_bot_states()
# =============================================================================
# REDIS PERSISTENCE (Container-independent)
# =============================================================================
async def sync_fleet_from_db():
    """
    ULTRA-AUTONOMOUS FLEET SYNC.
    Loads ALL approved users with API keys from DB into memory.
    Ensures zero-touch startup for the entire Sovereign Fleet.
    """
    try:
        async with get_db_context() as db:
            # Query users who are approved AND have API keys (autonomous requirement)
            stmt = select(UserTable).where(
                UserTable.is_approved == True, UserTable.encrypted_api_key.is_not(None)
            )
            result = await db.execute(stmt)
            users = result.scalars().all()
            count = 0
            for user in users:
                user_id = user.email.lower().strip()
                # Initialize controller if missing
                if user_id not in _bot_controllers:
                    get_bot_controller(user_id)
                    # Automatically set to running state for autonomy
                    _bot_controllers[user_id]._is_running = True
                    _bot_controllers[user_id]._status = BotStatus.RUNNING
                    # Start heartbeat/loop if needed
                    if (
                        _bot_controllers[user_id]._task is None
                        or _bot_controllers[user_id]._task.done()
                    ):
                        _bot_controllers[user_id]._task = asyncio.create_task(
                            _bot_controllers[user_id]._run_bot_loop()
                        )
                    count += 1
                # 📡 SOVEREIGN STARTUP: Ensure Data Stream is ACTIVE for everyone
                # "admin yada kullanıcılar web arayüzüne login olmasada... sürekli bağlı kalmalı"
                try:
                    if user.encrypted_api_key and user.encrypted_api_secret:
                        from services.user_data_stream import (
                            get_user_data_stream_manager,
                        )
                        stream_manager = get_user_data_stream_manager()
                        # This is idempotent (checks if already running)
                        await stream_manager.start_stream(
                            user_id, user.encrypted_api_key, user.encrypted_api_secret
                        )
                        # logger.info(f"📡 Sovereign Startup: User Data Stream verified for {user_id}")
                except Exception as stream_err:
                    logger.warning(
                        f"Failed to start stream for {user_id}: {stream_err}"
                    )
            # Also ensure Admin Stream (System Keys) if Admin not in DB or needs explicit start
            # This covers the "Admin" part of the request specifically
            try:
                # Merkezi konfigürasyon entegrasyonu - admin credentials
                admin_email = SOVEREIGN_EMAIL
                creds = get_binance_credentials()
                if creds["api_key"] and creds["api_secret"]:
                    stream_manager = get_user_data_stream_manager()
                    await stream_manager.start_stream(
                        admin_email, creds["api_key"], creds["api_secret"]
                    )
                    logger.info(
                        f"📡 Sovereign Startup: ADMIN Data Stream started for {admin_email}"
                    )
            except Exception as e:
                logger.error(f"Failed to start Admin Stream: {e}")
            if count > 0:
                logger.info(
                    f"🚢 SOVEREIGN FLEET: {count} new approved bots detected and deployed otonomously."
                )
    except Exception as e:
        logger.error(f"Fleet sync failure: {e}")
def save_bot_states_to_redis():
    """Save bot states to Redis (survives container restart)"""
    try:
        r = get_redis_client_sync()
        data = {
            user_id: json.dumps(
                {
                    "is_running": c.is_running,
                    "market_type": c.market_type.value,
                    "last_manual_action": c._last_manual_action,
                    "last_manual_action_at": (
                        c._last_manual_action_at.isoformat()
                        if c._last_manual_action_at
                        else None
                    ),
                    "manually_stopped": c._manually_stopped,  # Track manual stop
                }
            )
            for user_id, c in _bot_controllers.items()
        }
        if data:
            r.hset("bot:states", mapping=data)
            logger.info(f"💾 Saved {len(data)} bot states to Redis")
    except Exception as e:
        logger.error(f"Failed to save bot states to Redis: {e}")
def load_bot_states_from_redis():
    """
    Load bot states from Redis.
    
    AUTONOMOUS NETWORK POLICY:
    - If user manually stopped: Keep stopped
    - Otherwise: AUTO-START
    """
    try:
        r = get_redis_client_sync()
        data = r.hgetall("bot:states")
        if not data:
            logger.info("🚀 AUTONOMOUS NETWORK: No Redis state, all bots will auto-start")
            return False
        count_started = 0
        count_stopped = 0
        for user_id, state_json in data.items():
            try:
                state = json.loads(state_json)
                user_id = user_id.lower().strip()
                controller = get_bot_controller(user_id)
                controller._last_manual_action = state.get("last_manual_action", "AUTO_START")
                if state.get("last_manual_action_at"):
                    try:
                        controller._last_manual_action_at = datetime.fromisoformat(
                            state["last_manual_action_at"]
                        )
                    except Exception as e:  # nosec B110
                        logger.debug(f"Handled exception: {e}")
                try:
                    controller._market_type = MarketType(
                        state.get("market_type", "SPOT")
                    )
                except Exception:
                    controller._market_type = MarketType.SPOT
                
                # AUTONOMOUS NETWORK POLICY
                manually_stopped = state.get("manually_stopped", False)
                
                if manually_stopped:
                    # User explicitly stopped - respect their choice
                    controller._is_running = False
                    controller._status = BotStatus.STOPPED
                    controller._manually_stopped = True
                    count_stopped += 1
                else:
                    # AUTO-START: Default behavior
                    controller._is_running = True
                    controller._status = BotStatus.RUNNING
                    controller._manually_stopped = False
                    count_started += 1
            except Exception as e:
                logger.error(f"Failed to restore bot state for {user_id}: {e}")
        logger.info(f"🚀 AUTONOMOUS NETWORK: {count_started} auto-started, {count_stopped} kept stopped")
        return True
    except Exception as e:
        logger.error(f"Failed to load bot states from Redis: {e}")
        return False
# Backward Compatibility Aliases
sync_fleet_from_db = restore_states_from_db
refresh_user_api_keys = restore_states_from_db
