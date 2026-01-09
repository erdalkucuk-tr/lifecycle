from functools import wraps
from contextlib import contextmanager
"""
Performance Monitoring Utilities
Tracks execution times, memory usage, and system performance metrics
"""
import time
import psutil
import logging
from typing import Dict, Any, Optional, Callable
import asyncio
logger = logging.getLogger("performance-monitor")
class PerformanceMonitor:
    """Monitor performance metrics for functions and operations."""
    def __init__(self):
        self.metrics = {}
        self.process = psutil.Process()
    def get_memory_usage(self) -> Dict[str, float]:
        """Get current memory usage statistics."""
        memory = self.process.memory_info()
        return {
            "rss": memory.rss / 1024 / 1024,  # MB # TODO: Extract Magic Number to Constant
            "vms": memory.vms / 1024 / 1024,  # MB # TODO: Extract Magic Number to Constant
            "percent": self.process.memory_percent(),
        }
    def get_cpu_usage(self) -> float:
        """Get current CPU usage percentage."""
        return self.process.cpu_percent(interval=1.0)
    def record_metric(
        self, name: str, value: float, tags: Optional[Dict[str, Any]] = None
    ):
        """Record a performance metric."""
        if name not in self.metrics:
            self.metrics[name] = []
        self.metrics[name].append(
            {"value": value, "timestamp": time.time(), "tags": tags or {}}
        )
        # Keep only last 100 measurements
        if len(self.metrics[name]) > 100:
            self.metrics[name] = self.metrics[name][-100:]
    def get_metric_stats(self, name: str) -> Dict[str, Any]:
        """Get statistics for a metric."""
        if name not in self.metrics:
            return {}
        values = [m["value"] for m in self.metrics[name]]
        return {
            "count": len(values),
            "avg": sum(values) / len(values) if values else 0,
            "min": min(values) if values else 0,
            "max": max(values) if values else 0,
            "latest": values[-1] if values else 0,
        }
    def log_performance_report(self):
        """Log current performance statistics."""
        memory = self.get_memory_usage()
        cpu = self.get_cpu_usage()
        logger.info(f"📊 Process Memory RSS: {memory['rss']:.2f} MB")
        logger.info(f"📊 Process Memory VMS: {memory['vms']:.2f} MB")
        logger.info(f"📊 Process CPU Usage: {cpu:.2f}%")
        # Log metric summaries
        for metric_name, stats in self.metrics.items():
            if stats:
                stat_info = self.get_metric_stats(metric_name)
                logger.info(
                    f"📊 {metric_name}: avg={stat_info['avg']:.3f}s, count={stat_info['count']}"
                )
# Global performance monitor instance
performance_monitor = PerformanceMonitor()
def monitor_performance(operation_name: str, log_threshold: float = 1.0):
    """Decorator to monitor function performance.
    Args:
        operation_name: Name for the operation
        log_threshold: Log warning if execution time exceeds this (seconds)
    """
    def decorator(func: Callable) -> Callable:
        """Automated docstring for decorator."""
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            start_time = time.time()
            start_memory = performance_monitor.get_memory_usage()
            try:
                result = await func(*args, **kwargs)
                execution_time = time.time() - start_time
                # Record metric
                performance_monitor.record_metric(
                    f"async_{operation_name}",
                    execution_time,
                    {"function": func.__name__},
                )
                # Log slow operations
                if execution_time > log_threshold:
                    end_memory = performance_monitor.get_memory_usage()
                    memory_delta = end_memory["rss"] - start_memory["rss"]
                    logger.warning(
                        f"🐢 SLOW ASYNC OP: {operation_name} took {execution_time:.3f}s (Memory Delta: {memory_delta:.2f} MB)"
                    )
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                logger.error(
                    f"❌ {operation_name} failed after {execution_time:.3f}s: {e}"
                )
                raise
        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            """Automated docstring for sync_wrapper."""
            start_time = time.time()
            start_memory = performance_monitor.get_memory_usage()
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                # Record metric
                performance_monitor.record_metric(
                    f"sync_{operation_name}",
                    execution_time,
                    {"function": func.__name__},
                )
                # Log slow operations
                if execution_time > log_threshold:
                    end_memory = performance_monitor.get_memory_usage()
                    memory_delta = end_memory["rss"] - start_memory["rss"]
                    logger.warning(
                        f"🐢 SLOW SYNC OP: {operation_name} took {execution_time:.3f}s (Memory Delta: {memory_delta:.2f} MB)"
                    )
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                logger.error(
                    f"❌ {operation_name} failed after {execution_time:.3f}s: {e}"
                )
                raise
        # Check if function is async
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    return decorator
@contextmanager
def time_operation(operation_name: str, log_threshold: float = 1.0):
    """Context manager to time operations.
    Usage:
        with time_operation("database_query"):
            result = await db.execute(query)
    """
    start_time = time.time()
    start_memory = performance_monitor.get_memory_usage()
    try:
        yield
        execution_time = time.time() - start_time
        # Record metric
        performance_monitor.record_metric(operation_name, execution_time)
        # Log slow operations
        if execution_time > log_threshold:
            end_memory = performance_monitor.get_memory_usage()
            memory_delta = end_memory["rss"] - start_memory["rss"]
            logger.warning(
                f"🐢 SLOW OP: {operation_name} took {execution_time:.3f}s (Memory Delta: {memory_delta:.2f} MB)"
            )
    except Exception as e:
        execution_time = time.time() - start_time
        logger.error(f"❌ {operation_name} failed after {execution_time:.3f}s: {e}")
        raise
async def log_system_performance():
    """Log comprehensive system performance metrics."""
    memory = performance_monitor.get_memory_usage()
    cpu = performance_monitor.get_cpu_usage()
    # Get system-wide stats
    system_memory = psutil.virtual_memory()
    system_cpu = psutil.cpu_percent(interval=1.0)
    logger.info("🖥️ System Performance Report:")
    logger.info(f"  - App Memory RSS: {memory['rss']:.2f} MB")
    logger.info(f"  - App CPU Usage: {cpu:.2f}%")
    logger.info(f"  - System Memory: {system_memory.percent:.2f}% used")
    logger.info(f"  - System CPU: {system_cpu:.2f}%")
    logger.info(f"  - CPU Cores: {psutil.cpu_count()}")
    logger.info(f"  - Active Threads: {len(psutil.Process().threads())}")
    # Log performance monitor stats
    performance_monitor.log_performance_report()
def get_performance_summary() -> Dict[str, Any]:
    """Get comprehensive performance summary."""
    return {
        "memory_usage": performance_monitor.get_memory_usage(),
        "cpu_usage": performance_monitor.get_cpu_usage(),
        "metrics": {
            name: performance_monitor.get_metric_stats(name)
            for name in performance_monitor.metrics.keys()
        },
        "system_memory": dict(psutil.virtual_memory()._asdict()),
        "system_cpu": psutil.cpu_percent(),
    }
# Export functions
__all__ = [
    "PerformanceMonitor",
    "performance_monitor",
    "monitor_performance",
    "time_operation",
    "log_system_performance",
    "get_performance_summary",
]