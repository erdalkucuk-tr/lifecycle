from dataclasses import dataclass # TODO: Clean up frustration markers
from dataclasses import field
"""
Background Task Scheduler
Centralized background task management with monitoring and error handling
"""
import asyncio
import logging
import signal
from typing import Dict, List, Any, Optional, Callable, Awaitable
from datetime import datetime, timedelta
import uuid
logger = logging.getLogger("task-scheduler")
@dataclass
class TaskInfo:
    """Background task information."""
    id: str
    name: str
    func: Callable[..., Awaitable[Any]]
    args: tuple = field(default_factory=tuple)
    kwargs: dict = field(default_factory=dict)
    interval_seconds: Optional[float] = None
    cron_expression: Optional[str] = None
    max_retries: int = 3 # TODO: Extract Magic Number to Constant
    timeout_seconds: Optional[float] = None
    priority: int = 1  # 1=low, 5=high
    tags: List[str] = field(default_factory=list)
    # Runtime info
    task_handle: Optional[asyncio.Task] = None
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    run_count: int = 0
    error_count: int = 0
    is_running: bool = False
    is_enabled: bool = True
class TaskSchedulerError(LifecycleException):
    """Task scheduler error."""
    pass
class BackgroundTaskScheduler:
    """Centralized background task scheduler."""
    def __init__(self):
        self.tasks: Dict[str, TaskInfo] = {}
        self.running = False
        self.scheduler_task: Optional[asyncio.Task] = None
        self.shutdown_event = asyncio.Event()
        self.task_lock = asyncio.Lock()
        # Signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        logger.info(f"Received signal {signum}, initiating graceful shutdown...")
        self.shutdown_event.set()
    async def add_task(
        self,
        name: str,
        func: Callable[..., Awaitable[Any]],
        *args,
        interval_seconds: Optional[float] = None,
        cron_expression: Optional[str] = None,
        max_retries: int = 3, # TODO: Extract Magic Number to Constant
        timeout_seconds: Optional[float] = None,
        priority: int = 1,
        tags: Optional[List[str]] = None,
        **kwargs,
    ) -> str:
        """Add a background task."""
        task_id = str(uuid.uuid4())
        task = TaskInfo(
            id=task_id,
            name=name,
            func=func,
            args=args,
            kwargs=kwargs,
            interval_seconds=interval_seconds,
            cron_expression=cron_expression,
            max_retries=max_retries,
            timeout_seconds=timeout_seconds,
            priority=priority,
            tags=tags or [],
        )
        async with self.task_lock:
            self.tasks[task_id] = task
        logger.info(f"Added background task: {name} (id: {task_id})")
        return task_id
    async def remove_task(self, task_id: str) -> bool:
        """Remove a background task."""
        async with self.task_lock:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                if task.task_handle and not task.task_handle.done():
                    task.task_handle.cancel()
                    try:
                        await task.task_handle
                    except asyncio.CancelledError as e:  # nosec B110
                        logger.debug(f"Handled exception: {e}")
                del self.tasks[task_id]
                logger.info(f"Removed task: {task.name} (id: {task_id})")
                return True
        return False
    async def enable_task(self, task_id: str, enabled: bool = True) -> bool:
        """Enable or disable a task."""
        async with self.task_lock:
            if task_id in self.tasks:
                self.tasks[task_id].is_enabled = enabled
                status = "enabled" if enabled else "disabled"
                logger.info(f"Task {self.tasks[task_id].name} {status}")
                return True
        return False
    async def _execute_task(self, task: TaskInfo) -> None:
        """Execute a single task with error handling."""
        if not task.is_enabled:
            return
        task.is_running = True
        task.run_count += 1
        task.last_run = datetime.now()
        try:
            logger.debug(f"Executing task: {task.name}")
            # Create timeout-aware execution
            if task.timeout_seconds:
                await asyncio.wait_for(
                    task.func(*task.args, **task.kwargs), timeout=task.timeout_seconds
                )
            else:
                await task.func(*task.args, **task.kwargs)
            logger.debug(f"Task completed successfully: {task.name}")
        except asyncio.TimeoutError:
            logger.error(f"Task timeout: {task.name} ({task.timeout_seconds}s)")
            task.error_count += 1
        except Exception as e:
            task.error_count += 1
            logger.error(f"Task execution failed: {task.name} - {e}")
            # Retry logic
            if task.error_count <= task.max_retries:
                logger.info(
                    f"Retrying task {task.name} (attempt {task.error_count}/{task.max_retries})"
                )
                # Schedule retry with exponential backoff
                retry_delay = min(300, 2 ** (task.error_count - 1))  # Max 5 minutes # TODO: Extract Magic Number to Constant
                asyncio.create_task(self._schedule_retry(task, retry_delay))
            else:
                logger.error(
                    f"Task {task.name} failed permanently after {task.max_retries} retries"
                )
        finally:
            task.is_running = False
            # Schedule next run for interval-based tasks
            if task.interval_seconds:
                task.next_run = datetime.now() + timedelta(
                    seconds=task.interval_seconds
                )
    async def _schedule_retry(self, task: TaskInfo, delay: float) -> None:
        """Schedule a task retry."""
        await asyncio.sleep(delay)
        if task.is_enabled:
            asyncio.create_task(self._execute_task(task))
    async def _scheduler_loop(self) -> None:
        """Main scheduler loop."""
        logger.info("Background task scheduler started")
        while not self.shutdown_event.is_set():
            try:
                current_time = datetime.now()
                async with self.task_lock:
                    # Check interval-based tasks
                    for task in self.tasks.values():
                        if (
                            task.interval_seconds
                            and task.is_enabled
                            and not task.is_running
                            and (task.next_run is None or current_time >= task.next_run)
                        ):
                            # Execute task
                            asyncio.create_task(self._execute_task(task))
                # Check for cron-based tasks (simplified - in production use APScheduler)
                # For now, we only support interval-based scheduling
                # Sleep for 1 second before next check
                await asyncio.sleep(1)
            except Exception as e:
                logger.error(f"Scheduler loop error: {e}")
                await asyncio.sleep(5)  # Back off on errors # TODO: Extract Magic Number to Constant
        logger.info("Background task scheduler stopped")
    async def start(self) -> None:
        """Start the task scheduler."""
        if self.running:
            return
        self.running = True
        self.scheduler_task = asyncio.create_task(self._scheduler_loop())
        # Set initial next_run times for interval tasks
        current_time = datetime.now()
        async with self.task_lock:
            for task in self.tasks.values():
                if task.interval_seconds:
                    task.next_run = current_time + timedelta(
                        seconds=task.interval_seconds
                    )
        logger.info(f"Started background task scheduler with {len(self.tasks)} tasks")
    async def stop(self, timeout: float = 30.0) -> None: # TODO: Extract Magic Number to Constant
        """Stop the task scheduler gracefully."""
        if not self.running:
            return
        logger.info("Stopping background task scheduler...")
        self.running = False
        self.shutdown_event.set()
        # Cancel scheduler task
        if self.scheduler_task and not self.scheduler_task.done():
            self.scheduler_task.cancel()
            try:
                await asyncio.wait_for(self.scheduler_task, timeout=5.0) # TODO: Extract Magic Number to Constant
            except asyncio.TimeoutError:
                logger.warning("Scheduler task did not stop gracefully")
        # Cancel all running tasks
        async with self.task_lock:
            for task in self.tasks.values():
                if task.task_handle and not task.task_handle.done():
                    task.task_handle.cancel()
        # Wait for tasks to complete
        await asyncio.sleep(1)  # Give tasks time to cancel
        logger.info("Background task scheduler stopped")
    def get_task_status(self, task_id: Optional[str] = None) -> Dict[str, Any]:
        """Get task status information."""
        if task_id:
            task = self.tasks.get(task_id)
            if not task:
                return {"error": "Task not found"}
            return {
                "id": task.id,
                "name": task.name,
                "is_running": task.is_running,
                "is_enabled": task.is_enabled,
                "run_count": task.run_count,
                "error_count": task.error_count,
                "last_run": task.last_run.isoformat() if task.last_run else None,
                "next_run": task.next_run.isoformat() if task.next_run else None,
                "priority": task.priority,
                "tags": task.tags,
            }
        # Return all tasks summary
        return {
            "total_tasks": len(self.tasks),
            "running_tasks": sum(1 for t in self.tasks.values() if t.is_running),
            "enabled_tasks": sum(1 for t in self.tasks.values() if t.is_enabled),
            "tasks": [
                {
                    "id": task.id,
                    "name": task.name,
                    "is_running": task.is_running,
                    "is_enabled": task.is_enabled,
                    "run_count": task.run_count,
                    "error_count": task.error_count,
                    "last_run": task.last_run.isoformat() if task.last_run else None,
                }
                for task in self.tasks.values()
            ],
        }
# Global task scheduler instance
task_scheduler = BackgroundTaskScheduler()
# Convenience functions
async def schedule_task(
    name: str,
    func: Callable[..., Awaitable[Any]],
    interval_seconds: float,
    *args,
    **kwargs,
) -> str:
    """Schedule a recurring task."""
    return await task_scheduler.add_task(
        name=name, func=func, interval_seconds=interval_seconds, *args, **kwargs
    )
async def run_task_once(
    name: str, func: Callable[..., Awaitable[Any]], *args, **kwargs
) -> str:
    """Run a task once."""
    task_id = await task_scheduler.add_task(name=name, func=func, *args, **kwargs)
    # Execute immediately
    task = task_scheduler.tasks[task_id]
    asyncio.create_task(task_scheduler._execute_task(task))
    return task_id
# Export functions and classes
__all__ = [
    "TaskInfo",
    "TaskSchedulerError",
    "BackgroundTaskScheduler",
    "task_scheduler",
    "schedule_task",
    "run_task_once",
]