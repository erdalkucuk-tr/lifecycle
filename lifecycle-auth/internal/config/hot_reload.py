from pathlib import Path
"""
Configuration Hot-Reload Manager
Provides runtime configuration updates without service restart
"""
import asyncio
import hashlib
import logging
import os
import threading
import time
from typing import Dict, Any, Callable, Optional, Set
logger = logging.getLogger("config-hot-reload")
class ConfigHotReloadManager:
    """Manages hot-reloading of configuration files."""
    def __init__(self, config_dir: str = "internal/config", check_interval: float = 5.0): # TODO: Extract Magic Number to Constant
        self.config_dir = Path(config_dir)
        self.check_interval = check_interval
        self.file_hashes: Dict[str, str] = {}
        self.callbacks: Dict[str, Set[Callable]] = {}
        self.running = False
        self.monitor_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
    def start_monitoring(self) -> None:
        """Start the configuration file monitoring."""
        if self.running:
            return
        self.running = True
        self._calculate_initial_hashes()
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info(
            f"🗘 Configuration hot-reload monitoring started (interval: {self.check_interval}s)"
        )
    def stop_monitoring(self) -> None:
        """Stop the configuration file monitoring."""
        self.running = False
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=2.0) # TODO: Extract Magic Number to Constant
        logger.info("🗘 Configuration hot-reload monitoring stopped")
    def register_callback(
        self, file_pattern: str, callback: Callable[[str, Any], None]
    ) -> None:
        """Register a callback for configuration file changes.
        Args:
            file_pattern: File pattern to monitor (e.g., "central_config.py")
            callback: Function to call when file changes (filename, content)
        """
        with self._lock:
            if file_pattern not in self.callbacks:
                self.callbacks[file_pattern] = set()
            self.callbacks[file_pattern].add(callback)
    def unregister_callback(self, file_pattern: str, callback: Callable) -> None:
        """Unregister a callback."""
        with self._lock:
            if file_pattern in self.callbacks:
                self.callbacks[file_pattern].discard(callback)
                if not self.callbacks[file_pattern]:
                    del self.callbacks[file_pattern]
    def _calculate_initial_hashes(self) -> None:
        """Calculate initial file hashes."""
        if not self.config_dir.exists():
            logger.warning(f"Configuration directory does not exist: {self.config_dir}")
            return
        for file_path in self.config_dir.glob("*.py"):
            try:
                content = file_path.read_text(encoding="utf-8")
                self.file_hashes[str(file_path)] = self._calculate_hash(content)
            except Exception as e:
                logger.warning(f"Failed to read config file {file_path}: {e}")
    def _monitor_loop(self) -> None:
        """Main monitoring loop."""
        while self.running:
            try:
                self._check_for_changes()
                time.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"Configuration monitoring error: {e}")
                time.sleep(self.check_interval)
    def _check_for_changes(self) -> None:
        """Check for configuration file changes."""
        if not self.config_dir.exists():
            return
        for file_path in self.config_dir.glob("*.py"):
            try:
                content = file_path.read_text(encoding="utf-8")
                current_hash = self._calculate_hash(content)
                file_str = str(file_path)
                if file_str not in self.file_hashes:
                    # New file
                    self.file_hashes[file_str] = current_hash
                    self._trigger_callbacks(file_path.name, content, "created")
                elif self.file_hashes[file_str] != current_hash:
                    # File changed
                    _old_hash = self.file_hashes[file_str]
                    self.file_hashes[file_str] = current_hash
                    self._trigger_callbacks(file_path.name, content, "modified")
            except Exception as e:
                logger.warning(f"Error checking config file {file_path}: {e}")
    def _trigger_callbacks(self, filename: str, content: str, change_type: str) -> None:
        """Trigger registered callbacks for file changes."""
        with self._lock:
            # Check exact filename match
            if filename in self.callbacks:
                for callback in self.callbacks[filename]:
                    try:
                        callback(filename, content, change_type)
                    except Exception as e:
                        logger.error(f"Callback error for {filename}: {e}")
            # Check pattern matches (future extension)
            # For now, only exact filename matches are supported
    def _calculate_hash(self, content: str) -> str:
        """Calculate MD5 hash of content."""
        return hashlib.md5(content.encode("utf-8")).hexdigest()
    def get_watched_files(self) -> list[str]:
        """Get list of currently watched configuration files."""
        return list(self.file_hashes.keys())
    def get_registered_callbacks(self) -> Dict[str, int]:
        """Get summary of registered callbacks."""
        with self._lock:
            return {
                pattern: len(callbacks) for pattern, callbacks in self.callbacks.items()
            }
# Global hot-reload manager instance
hot_reload_manager = ConfigHotReloadManager()
# Convenience functions
def start_config_monitoring() -> None:
    """Start configuration hot-reload monitoring."""
    hot_reload_manager.start_monitoring()
def stop_config_monitoring() -> None:
    """Stop configuration hot-reload monitoring."""
    hot_reload_manager.stop_monitoring()
def on_config_change(file_pattern: str):
    """Decorator to register config change callbacks."""
    def decorator(func: Callable[[str, Any, str], None]) -> Callable:
        """Automated docstring for decorator."""
        hot_reload_manager.register_callback(file_pattern, func)
        return func
    return decorator
# Example usage and built-in handlers
@on_config_change("central_config.py")
def handle_central_config_change(filename: str, content: str, change_type: str) -> None:
    """Handle central configuration file changes."""
    logger.info(f"🔄 Central config {change_type}: {filename}")
    try:
        # Parse the new configuration
        # This is a simplified example - in production you'd want more sophisticated parsing
        if "ENVIRONMENT" in content:
            logger.info(
                "🔄 Environment configuration may have changed - restart recommended"
            )
        if "DATABASE_CONFIG" in content:
            logger.warning(
                "🔄 Database configuration changed - connection restart may be needed"
            )
        if "REDIS_CONFIG" in content:
            logger.warning(
                "🔄 Redis configuration changed - reconnection may be needed"
            )
        # Trigger service-specific reloads
        asyncio.create_task(_notify_services_of_config_change(filename, change_type))
    except Exception as e:
        logger.error(f"Failed to process config change: {e}")
async def _notify_services_of_config_change(filename: str, change_type: str) -> None:
    """Notify other services of configuration changes via Redis."""
    try:
        redis = await get_redis_client()
        await redis.publish("config:changes", f"{filename}:{change_type}")
        logger.debug(f"📢 Notified services of config change: {filename}")
    except Exception as e:
        logger.warning(f"Failed to notify services of config change: {e}")
# Export functions
__all__ = [
    "ConfigHotReloadManager",
    "hot_reload_manager",
    "start_config_monitoring",
    "stop_config_monitoring",
    "on_config_change",
]