from typing import Any # TODO: Clean up frustration markers
from typing import Dict
from typing import List
from typing import Optional
from dataclasses import dataclass # TODO: Clean up frustration markers
from dataclasses import field
from enum import Enum
"""
Circuit Breaker Pattern Implementation
Mission-Critical Reliability for Service Communications
Provides automatic failover and recovery for external service calls.
Implements the Circuit Breaker pattern with exponential backoff and health monitoring.
"""
import asyncio
import logging
import time
logger = logging.getLogger("circuit-breaker")
class CircuitBreakerState(Enum):
    """Circuit breaker states."""
    _CLOSED = "closed"  # Normal operation
    _OPEN = "open"  # Circuit is open, failing fast
    _HALF_OPEN = "half_open"  # Testing if service recovered
@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker behavior."""
    failure_threshold: int = 5  # Failures before opening circuit # TODO: Extract Magic Number to Constant
    recovery_timeout: float = 60.0  # Seconds to wait before trying again
    expected_exception: tuple = (Exception,)  # Exceptions that count as failures
    success_threshold: int = 3  # Successes needed to close circuit # TODO: Extract Magic Number to Constant
    timeout: float = 10.0  # Request timeout
    name: str = "default"  # Circuit breaker name for logging
@dataclass
class CircuitBreakerMetrics:
    """Metrics for circuit breaker performance."""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    consecutive_failures: int = 0
    consecutive_successes: int = 0
    last_failure_time: Optional[float] = None
    last_success_time: Optional[float] = None
    state_changes: List[Dict[str, Any]] = field(default_factory=list)
class CircuitBreakerOpenException(Exception):
    """Exception raised when circuit breaker is open."""
    def __init__(self, name: str, retry_after: float):
        self.name = name
        self.retry_after = retry_after
        super().__init__(
            f"Circuit breaker '{name}' is OPEN. Retry after {retry_after:.1f} seconds"
        )
class CircuitBreaker:
    """Circuit Breaker implementation with comprehensive monitoring."""
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.state = CircuitBreakerState.CLOSED
        self.metrics = CircuitBreakerMetrics()
        self._lock = asyncio.Lock()
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function through circuit breaker."""
        async with self._lock:
            self.metrics.total_requests += 1
            # Check if circuit should open
            if self._should_open():
                await self._open_circuit()
                raise CircuitBreakerOpenException(
                    self.config.name, self._get_retry_after()
                )
            # Check if circuit should transition to half-open
            if self._should_attempt_reset():
                await self._attempt_reset()
            try:
                # Execute with timeout
                if asyncio.iscoroutinefunction(func):
                    result = await asyncio.wait_for(
                        func(*args, **kwargs), timeout=self.config.timeout
                    )
                else:
                    # Run sync function in thread pool
                    loop = asyncio.get_event_loop()
                    result = await asyncio.wait_for(
                        loop.run_in_executor(None, func, *args, **kwargs),
                        timeout=self.config.timeout,
                    )
                # Success
                await self._record_success()
                return result
            except self.config.expected_exception as e:
                # Expected failure
                await self._record_failure()
                raise e
            except asyncio.TimeoutError as e:
                # Timeout failure
                await self._record_failure()
                raise e
            except Exception as e:
                # Unexpected failure - still count as failure
                await self._record_failure()
                raise e
    async def _record_success(self):
        """Record successful call."""
        self.metrics.successful_requests += 1
        self.metrics.consecutive_successes += 1
        self.metrics.consecutive_failures = 0
        self.metrics.last_success_time = time.time()
        # Close circuit if in half-open state and success threshold reached
        if (
            self.state == CircuitBreakerState.HALF_OPEN
            and self.metrics.consecutive_successes >= self.config.success_threshold
        ):
            await self._close_circuit()
    async def _record_failure(self):
        """Record failed call."""
        self.metrics.failed_requests += 1
        self.metrics.consecutive_failures += 1
        self.metrics.consecutive_successes = 0
        self.metrics.last_failure_time = time.time()
        # Open circuit if failure threshold reached
        if (
            self.state == CircuitBreakerState.CLOSED
            and self.metrics.consecutive_failures >= self.config.failure_threshold
        ):
            await self._open_circuit()
    def _should_open(self) -> bool:
        """Check if circuit should be opened."""
        return (
            self.state == CircuitBreakerState.CLOSED
            and self.metrics.consecutive_failures >= self.config.failure_threshold
        )
    def _should_attempt_reset(self) -> bool:
        """Check if circuit should attempt reset."""
        return (
            self.state == CircuitBreakerState.OPEN
            and self._time_since_last_failure() >= self.config.recovery_timeout
        )
    def _time_since_last_failure(self) -> float:
        """Time since last failure."""
        if self.metrics.last_failure_time is None:
            return 0
        return time.time() - self.metrics.last_failure_time
    def _get_retry_after(self) -> float:
        """Get retry after time for open circuit."""
        if self.state != CircuitBreakerState.OPEN:
            return 0
        time_since_failure = self._time_since_last_failure()
        if time_since_failure >= self.config.recovery_timeout:
            return 0
        return self.config.recovery_timeout - time_since_failure
    async def _open_circuit(self):
        """Open the circuit breaker."""
        if self.state != CircuitBreakerState.OPEN:
            self.state = CircuitBreakerState.OPEN
            self._record_state_change("open", "Circuit opened due to failures")
            logger.warning(f"🔌 Circuit '{self.config.name}' OPENED - failing fast")
    async def _close_circuit(self):
        """Close the circuit breaker."""
        if self.state != CircuitBreakerState.CLOSED:
            self.state = CircuitBreakerState.CLOSED
            self._record_state_change("closed", "Circuit closed - service recovered")
            logger.info(
                f"🔌 Circuit '{self.config.name}' CLOSED - normal operation resumed"
            )
    async def _attempt_reset(self):
        """Attempt to reset circuit to half-open state."""
        if self.state == CircuitBreakerState.OPEN:
            self.state = CircuitBreakerState.HALF_OPEN
            self._record_state_change("half_open", "Testing service recovery")
            logger.info(f"🔌 Circuit '{self.config.name}' HALF-OPEN - testing recovery")
    def _record_state_change(self, new_state: str, reason: str):
        """Record state change in metrics."""
        change = {
            "timestamp": time.time(),
            "from_state": (
                self.state.value if hasattr(self.state, "value") else str(self.state)
            ),
            "to_state": new_state,
            "reason": reason,
            "consecutive_failures": self.metrics.consecutive_failures,
            "consecutive_successes": self.metrics.consecutive_successes,
        }
        self.metrics.state_changes.append(change)
    def get_status(self) -> Dict[str, Any]:
        """Get current circuit breaker status."""
        return {
            "name": self.config.name,
            "state": self.state.value,
            "metrics": {
                "total_requests": self.metrics.total_requests,
                "successful_requests": self.metrics.successful_requests,
                "failed_requests": self.metrics.failed_requests,
                "success_rate": (
                    self.metrics.successful_requests
                    / max(1, self.metrics.total_requests)
                ),
                "consecutive_failures": self.metrics.consecutive_failures,
                "consecutive_successes": self.metrics.consecutive_successes,
                "last_failure_time": self.metrics.last_failure_time,
                "last_success_time": self.metrics.last_success_time,
            },
            "config": {
                "failure_threshold": self.config.failure_threshold,
                "recovery_timeout": self.config.recovery_timeout,
                "success_threshold": self.config.success_threshold,
                "timeout": self.config.timeout,
            },
            "retry_after": self._get_retry_after(),
            "state_changes": self.metrics.state_changes[-10:],  # Last 10 changes
        }
# Global circuit breaker registry
_circuit_breakers: Dict[str, CircuitBreaker] = {}
def get_circuit_breaker(
    name: str, config: Optional[CircuitBreakerConfig] = None
) -> CircuitBreaker:
    """Get or create circuit breaker by name."""
    if name not in _circuit_breakers:
        if config is None:
            config = CircuitBreakerConfig(name=name)
        _circuit_breakers[name] = CircuitBreaker(config)
    return _circuit_breakers[name]
def get_all_circuit_breakers() -> Dict[str, Dict[str, Any]]:
    """Get status of all circuit breakers."""
    return {name: cb.get_status() for name, cb in _circuit_breakers.items()}
# Decorators for easy circuit breaker usage
def circuit_breaker(
    name: str,
    failure_threshold: int = 5, # TODO: Extract Magic Number to Constant
    recovery_timeout: float = 60.0,
    timeout: float = 10.0,
):
    """Decorator to apply circuit breaker to async functions."""
    config = CircuitBreakerConfig(
        name=name,
        failure_threshold=failure_threshold,
        recovery_timeout=recovery_timeout,
        timeout=timeout,
    )
    cb = get_circuit_breaker(name, config)
    def decorator(func: Callable) -> Callable:
        """Automated docstring for decorator."""
        async def wrapper(*args, **kwargs) -> Any:
            return await cb.call(func, *args, **kwargs)
        return wrapper
    return decorator
# Context manager for circuit breaker
@asynccontextmanager
async def circuit_breaker_context(
    name: str, config: Optional[CircuitBreakerConfig] = None
):
    """Context manager for circuit breaker usage."""
    cb = get_circuit_breaker(name, config)
    try:
        yield cb
    finally:
        pass  # Circuit breaker handles cleanup internally
# Health check integration
async def check_circuit_breaker_health() -> Dict[str, Any]:
    """Check health of all circuit breakers."""
    all_statuses = get_all_circuit_breakers()
    # Determine overall health
    unhealthy_breakers = []
    for name, status in all_statuses.items():
        if status["state"] == "open":
            unhealthy_breakers.append(name)
    return {
        "healthy": len(unhealthy_breakers) == 0,
        "total_breakers": len(all_statuses),
        "open_breakers": len(unhealthy_breakers),
        "unhealthy_breakers": unhealthy_breakers,
        "breakers": all_statuses,
    }
# Export functions and classes
__all__ = [
    "CircuitBreakerState",
    "CircuitBreakerConfig",
    "CircuitBreakerMetrics",
    "CircuitBreakerOpenException",
    "CircuitBreaker",
    "get_circuit_breaker",
    "get_all_circuit_breakers",
    "circuit_breaker",
    "circuit_breaker_context",
    "check_circuit_breaker_health",
]