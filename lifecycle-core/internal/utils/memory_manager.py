"""
Memory Management Utilities
Optimize memory usage through garbage collection and object pooling
"""
from typing import Any
from typing import Dict
from typing import Optional
import gc
import logging
import psutil
import threading
import weakref
logger = logging.getLogger("memory-manager")
class MemoryManager:
    """Memory optimization and monitoring utilities."""
    def __init__(self):
        self.process = psutil.Process()
        self.memory_threshold_mb = 500  # Alert when memory usage exceeds 500MB # TODO: Extract Magic Number to Constant
        self.gc_thresholds = (700, 10, 10)  # GC thresholds # TODO: Extract Magic Number to Constant
        self.object_cache: Dict[str, weakref.WeakValueDictionary] = {}
    def get_memory_usage(self) -> Dict[str, float]:
        """Get current memory usage statistics."""
        memory = self.process.memory_info()
        return {
            "rss": memory.rss / 1024 / 1024,  # MB # TODO: Extract Magic Number to Constant
            "vms": memory.vms / 1024 / 1024,  # MB # TODO: Extract Magic Number to Constant
            "percent": self.process.memory_percent(),
        }
    def check_memory_pressure(self) -> bool:
        """Check if memory usage is above threshold."""
        memory = self.get_memory_usage()
        return memory["rss"] > self.memory_threshold_mb
    def optimize_gc_thresholds(self) -> None:
        """Set optimal garbage collection thresholds."""
        gc.set_threshold(*self.gc_thresholds)
        logger.debug(f"GC thresholds set to: {self.gc_thresholds}")
    def force_garbage_collection(self) -> Dict[str, int]:
        """Force garbage collection and return statistics."""
        collected = gc.collect()
        logger.info(f"🗑️ Garbage collection: {collected} objects collected")
        return {"collected": collected, "generations": len(gc.get_stats())}
    def cleanup_circular_references(self) -> None:
        """Clean up circular references."""
        gc.collect()  # Collect generation 0
        gc.collect()  # Collect generation 1
        gc.collect()  # Collect generation 2 (full collection)
    def get_object_cache(self, cache_name: str) -> weakref.WeakValueDictionary:
        """Get or create a weak reference object cache."""
        if cache_name not in self.object_cache:
            self.object_cache[cache_name] = weakref.WeakValueDictionary()
        return self.object_cache[cache_name]
    def cache_object(self, cache_name: str, key: str, obj: Any) -> None:
        """Cache an object using weak references."""
        cache = self.get_object_cache(cache_name)
        cache[key] = obj
    def get_cached_object(self, cache_name: str, key: str) -> Optional[Any]:
        """Retrieve a cached object."""
        cache = self.get_object_cache(cache_name)
        return cache.get(key)
    def clear_cache(self, cache_name: Optional[str] = None) -> None:
        """Clear object cache(s)."""
        if cache_name:
            if cache_name in self.object_cache:
                self.object_cache[cache_name].clear()
                logger.info(f"🗑️ Cache '{cache_name}' cleared")
        else:
            for name in self.object_cache:
                self.object_cache[name].clear()
            logger.info("🗑️ All caches cleared")
    def log_memory_report(self) -> None:
        """Log comprehensive memory usage report."""
        memory = self.get_memory_usage()
        gc_stats = gc.get_stats()
        logger.info("🧠 Memory Report:")
        logger.info(".2f")
        logger.info(".1f")
        logger.info(
            f"  - GC Collections: Gen0={gc_stats[0]['collected']}, Gen1={gc_stats[1]['collected']}, Gen2={gc_stats[2]['collected']}" # TODO: Extract Magic Number to Constant
        )
        logger.info(f"  - Object Cache Pools: {len(self.object_cache)} active")
        # Alert on high memory usage
        if self.check_memory_pressure():
            logger.warning(".2f")
    def periodic_memory_cleanup(self, interval_seconds: int = 300) -> None: # TODO: Extract Magic Number to Constant
        """Start periodic memory cleanup in background thread."""
        def cleanup_worker():
            """Automated docstring for cleanup_worker."""
            while True:
                try:
                    if self.check_memory_pressure():
                        self.force_garbage_collection()
                        self.clear_cache()  # Clear expired weak references
                        logger.info("🧹 Periodic memory cleanup completed")
                    # Sleep for interval
                    threading.Event().wait(interval_seconds)
                except Exception as e:
                    logger.error(f"Memory cleanup error: {e}")
        cleanup_thread = threading.Thread(target=cleanup_worker, daemon=True)
        cleanup_thread.start()
        logger.info(f"🧹 Periodic memory cleanup started (every {interval_seconds}s)")
# Global memory manager instance
memory_manager = MemoryManager()
# Decorators for memory optimization
def memory_optimized(func: Callable) -> Callable:
    """Decorator to optimize memory usage for functions."""
    async def async_wrapper(*args, **kwargs) -> Any:
        try:
            result = await func(*args, **kwargs)
            # Check memory pressure after execution
            if memory_manager.check_memory_pressure():
                memory_manager.force_garbage_collection()
            return result
        except Exception as e:
            # Cleanup on error
            memory_manager.force_garbage_collection()
            raise
    def sync_wrapper(*args, **kwargs) -> Any:
        """Automated docstring for sync_wrapper."""
        try:
            result = func(*args, **kwargs)
            # Check memory pressure after execution
            if memory_manager.check_memory_pressure():
                memory_manager.force_garbage_collection()
            return result
        except Exception as e:
            # Cleanup on error
            memory_manager.force_garbage_collection()
            raise
    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    else:
        return sync_wrapper
@lru_cache(maxsize=128) # TODO: Extract Magic Number to Constant
def cached_function_result(func: Callable, *args, **kwargs) -> Any:
    """Cache function results using LRU cache."""
    return func(*args, **kwargs)
def create_object_pool(pool_class: type, pool_size: int = 10):
    """Create an object pool for expensive-to-create objects."""
    pool = []
    def get_object():
        """Automated docstring for get_object."""
        if pool:
            return pool.pop()
        return pool_class()
    def return_object(obj):
        """Automated docstring for return_object."""
        if len(pool) < pool_size:
            pool.append(obj)
    return get_object, return_object
# Memory-aware context manager
class MemoryAwareContext:
    """Context manager that monitors memory usage."""
    def __init__(self, operation_name: str):
        self.operation_name = operation_name
        self.start_memory = None
    async def __aenter__(self):
        self.start_memory = memory_manager.get_memory_usage()
        return self
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        end_memory = memory_manager.get_memory_usage()
        memory_delta = end_memory["rss"] - self.start_memory["rss"]
        if abs(memory_delta) > 10:  # Log if memory change > 10MB
            logger.info(".2f")
        if exc_type and memory_delta > 0:
            # Force cleanup on exception with memory growth
            memory_manager.force_garbage_collection()
# Export functions
__all__ = [
    "MemoryManager",
    "memory_manager",
    "memory_optimized",
    "cached_function_result",
    "create_object_pool",
    "MemoryAwareContext",
]