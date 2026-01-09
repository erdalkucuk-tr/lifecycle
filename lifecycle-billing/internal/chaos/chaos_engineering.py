from typing import Any # TODO: Clean up frustration markers
from typing import Dict
from typing import List
from typing import Optional
from dataclasses import dataclass # TODO: Clean up frustration markers
from dataclasses import field
from enum import Enum
"""
Chaos Engineering Framework
Mission-Critical Failure Testing & Resilience Validation
Implements Netflix Chaos Monkey principles with scientific approach to
testing system resilience under failure conditions.
"""
import asyncio
import random
import logging
import time
from datetime import datetime, timezone
import signal
import os
# Import from centralized config
logger = logging.getLogger("chaos-engineering")
class ChaosExperiment(Enum):
    """Types of chaos experiments."""
    _NETWORK_LATENCY = "network_latency"
    _NETWORK_PACKET_LOSS = "network_packet_loss"
    _CPU_SPIKE = "cpu_spike"
    _MEMORY_LEAK = "memory_leak"
    _DISK_IO_SPIKE = "disk_io_spike"
    _SERVICE_CRASH = "service_crash"
    _DATABASE_CONNECTION_LOSS = "database_connection_loss"
    _REDIS_FAILURE = "redis_failure"
    _EXTERNAL_API_FAILURE = "external_api_failure"
    _DEPENDENCY_FAILURE = "dependency_failure"
class ExperimentStatus(Enum):
    """Experiment status."""
    _PLANNED = "planned"
    _RUNNING = "running"
    _COMPLETED = "completed"
    _FAILED = "failed"
    _ABORTED = "aborted"
@dataclass
class ChaosHypothesis:
    """Scientific hypothesis for chaos experiment."""
    steady_state: str  # What should remain normal during experiment
    method: str  # How to inject chaos
    rollback: str  # How to restore normalcy
    duration_seconds: int
    expected_outcome: str
@dataclass
class ChaosExperimentResult:
    """Results of chaos experiment."""
    experiment_id: str
    experiment_type: ChaosExperiment
    status: ExperimentStatus
    hypothesis: ChaosHypothesis
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_actual: Optional[int] = None
    metrics_before: Dict[str, Any] = field(default_factory=dict)
    metrics_after: Dict[str, Any] = field(default_factory=dict)
    observations: List[str] = field(default_factory=list)
    violations: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    success: bool = False
class ChaosMonkey:
    """Chaos Monkey implementation for failure injection testing."""
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.experiments: Dict[str, ChaosExperimentResult] = {}
        self.active_experiments: Dict[str, asyncio.Task] = {}
        # Use centralized config instead of os.getenv
        self.probability = CHAOS["probability"]
        self.safe_mode = CHAOS["safe_mode"]
        self.max_concurrent_experiments = CHAOS["max_concurrent"]
        # Register signal handlers for safe shutdown
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT, self._handle_shutdown)
    async def run_experiment(
        self,
        experiment_type: ChaosExperiment,
        hypothesis: ChaosHypothesis,
        target_service: Optional[str] = None,
    ) -> str:
        """Run a chaos experiment."""
        experiment_id = f"chaos-{experiment_type.value}-{int(time.time())}"
        if len(self.active_experiments) >= self.max_concurrent_experiments:
            raise RuntimeError("Maximum concurrent experiments reached")
        result = ChaosExperimentResult(
            experiment_id=experiment_id,
            experiment_type=experiment_type,
            status=ExperimentStatus.PLANNED,
            hypothesis=hypothesis,
            start_time=datetime.now(timezone.utc),
        )
        self.experiments[experiment_id] = result
        # Start experiment task
        task = asyncio.create_task(self._execute_experiment(result, target_service))
        self.active_experiments[experiment_id] = task
        logger.warning(
            f"🌀 CHAOS EXPERIMENT STARTED: {experiment_id} - {experiment_type.value}"
        )
        return experiment_id
    async def _execute_experiment(
        self, result: ChaosExperimentResult, target_service: Optional[str]
    ):
        """Execute chaos experiment."""
        try:
            result.status = ExperimentStatus.RUNNING
            # Record baseline metrics
            result.metrics_before = await self._collect_system_metrics()
            # Inject chaos
            await self._inject_chaos(
                result.experiment_type, result.hypothesis, target_service
            )
            # Wait for experiment duration
            await asyncio.sleep(result.hypothesis.duration_seconds)
            # Record post-experiment metrics
            result.metrics_after = await self._collect_system_metrics()
            # Analyze results
            await self._analyze_experiment_results(result)
            result.status = ExperimentStatus.COMPLETED
            result.end_time = datetime.now(timezone.utc)
            result.duration_actual = result.hypothesis.duration_seconds
            logger.info(f"🌀 CHAOS EXPERIMENT COMPLETED: {result.experiment_id}")
        except Exception as e:
            result.status = ExperimentStatus.FAILED
            result.violations.append(f"Experiment failed: {str(e)}")
            result.end_time = datetime.now(timezone.utc)
            logger.error(f"🌀 CHAOS EXPERIMENT FAILED: {result.experiment_id} - {e}")
        finally:
            # Cleanup
            await self._cleanup_experiment(result.experiment_type, target_service)
            if result.experiment_id in self.active_experiments:
                del self.active_experiments[result.experiment_id]
    async def _inject_chaos(
        self,
        experiment_type: ChaosExperiment,
        hypothesis: ChaosHypothesis,
        target_service: Optional[str],
    ):
        """Inject chaos based on experiment type."""
        if self.safe_mode:
            logger.info(f"🌀 SAFE MODE: Simulating {experiment_type.value} chaos")
            return
        if experiment_type == ChaosExperiment.NETWORK_LATENCY:
            await self._inject_network_latency(target_service, 500)  # 500ms latency # TODO: Extract Magic Number to Constant
        elif experiment_type == ChaosExperiment.NETWORK_PACKET_LOSS:
            await self._inject_packet_loss(target_service, 0.1)  # 10% packet loss # TODO: Extract Magic Number to Constant
        elif experiment_type == ChaosExperiment.CPU_SPIKE:
            await self._inject_cpu_spike(90)  # 90% CPU usage # TODO: Extract Magic Number to Constant
        elif experiment_type == ChaosExperiment.MEMORY_LEAK:
            await self._inject_memory_pressure(0.8)  # 80% memory usage # TODO: Extract Magic Number to Constant
        elif experiment_type == ChaosExperiment.SERVICE_CRASH:
            await self._inject_service_crash(target_service)
        elif experiment_type == ChaosExperiment.DATABASE_CONNECTION_LOSS:
            await self._inject_database_failure()
        elif experiment_type == ChaosExperiment.REDIS_FAILURE:
            await self._inject_redis_failure()
        elif experiment_type == ChaosExperiment.EXTERNAL_API_FAILURE:
            await self._inject_external_api_failure()
        else:
            logger.warning(f"🌀 Unsupported chaos experiment: {experiment_type}")
    async def _inject_network_latency(self, target: Optional[str], latency_ms: int):
        """Inject network latency."""
        # In production, this would use tc (traffic control) or similar
        logger.warning(
            f"🌀 Injecting {latency_ms}ms network latency to {target or 'all'}"
        )
        # Simulate by adding delays to network calls
    async def _inject_packet_loss(self, target: Optional[str], loss_rate: float):
        """Inject packet loss."""
        logger.warning(
            f"🌀 Injecting {loss_rate*100}% packet loss to {target or 'all'}"
        )
    async def _inject_cpu_spike(self, target_cpu_percent: int):
        """Inject CPU spike."""
        logger.warning(f"🌀 Injecting CPU spike to {target_cpu_percent}%")
        # Create CPU-intensive task
        async def cpu_intensive_task():
            while True:
                # CPU intensive computation
                for _ in range(100000): # TODO: Extract Magic Number to Constant
                    _ = random.random() ** 2  # nosec B311 - not for crypto
                await asyncio.sleep(0.01) # TODO: Extract Magic Number to Constant
        # Run for experiment duration
        task = asyncio.create_task(cpu_intensive_task())
        await asyncio.sleep(10)  # Run for 10 seconds
        task.cancel()
    async def _inject_memory_pressure(self, target_memory_percent: float):
        """Inject memory pressure."""
        logger.warning(f"🌀 Injecting memory pressure to {target_memory_percent*100}%")
        # Allocate memory
        memory_hog = []
        target_mb = int(500 * target_memory_percent)  # Assume 500MB available # TODO: Extract Magic Number to Constant
        for _ in range(target_mb * 1000):  # Roughly 1MB per 1000 items
            memory_hog.append("x" * 1000)
        await asyncio.sleep(10)  # Hold memory for 10 seconds
        del memory_hog  # Release memory
    async def _inject_service_crash(self, target_service: Optional[str]):
        """Inject service crash."""
        logger.critical(f"🌀 CRASHING SERVICE: {target_service or 'current'}")
        # In safe mode, just log. In production, would kill process
        if not self.safe_mode:
            os._exit(1)  # Force crash
    async def _inject_database_failure(self):
        """Inject database connection failure."""
        logger.warning("🌀 Injecting database connection failure")
        # Would modify connection pool to simulate failures
    async def _inject_redis_failure(self):
        """Inject Redis failure."""
        logger.warning("🌀 Injecting Redis failure")
        # Would disconnect from Redis temporarily
    async def _inject_external_api_failure(self):
        """Inject external API failure."""
        logger.warning("🌀 Injecting external API failure")
        # Would mock external API responses as failures
    async def _cleanup_experiment(
        self, experiment_type: ChaosExperiment, target_service: Optional[str]
    ):
        """Cleanup after experiment."""
        logger.info(f"🌀 Cleaning up chaos experiment: {experiment_type.value}")
    async def _collect_system_metrics(self) -> Dict[str, Any]:
        """Collect system metrics before/after experiment."""
        import psutil
        return {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_usage_percent": psutil.disk_usage("/").percent,
            "network_connections": len(psutil.net_connections()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    async def _analyze_experiment_results(self, result: ChaosExperimentResult):
        """Analyze experiment results and determine success."""
        # Compare metrics
        cpu_before = result.metrics_before.get("cpu_percent", 0)
        cpu_after = result.metrics_after.get("cpu_percent", 0)
        memory_before = result.metrics_before.get("memory_percent", 0)
        memory_after = result.metrics_after.get("memory_percent", 0)
        # Basic analysis
        observations = []
        if abs(cpu_after - cpu_before) > 20: # TODO: Extract Magic Number to Constant
            observations.append(
                f"CPU usage changed significantly: {cpu_before}% -> {cpu_after}%"
            )
        if abs(memory_after - memory_before) > 15: # TODO: Extract Magic Number to Constant
            observations.append(
                f"Memory usage changed significantly: {memory_before}% -> {memory_after}%"
            )
        if not result.violations:
            observations.append("System remained stable during chaos injection")
            result.success = True
        else:
            observations.append("System experienced issues during chaos injection")
            result.success = False
        result.observations = observations
        # Generate recommendations
        if not result.success:
            result.recommendations = [
                "Implement circuit breakers for external dependencies",
                "Add retry mechanisms with exponential backoff",
                "Improve error handling and graceful degradation",
                "Consider implementing bulkhead pattern for isolation",
            ]
    def get_experiment_status(self, experiment_id: str) -> Optional[Dict[str, Any]]:
        """Get status of specific experiment."""
        if experiment_id not in self.experiments:
            return None
        result = self.experiments[experiment_id]
        return {
            "experiment_id": result.experiment_id,
            "type": result.experiment_type.value,
            "status": result.status.value,
            "start_time": result.start_time.isoformat(),
            "duration": result.duration_actual or result.hypothesis.duration_seconds,
            "success": result.success,
            "violations": result.violations,
            "observations": result.observations,
        }
    def get_all_experiments(self) -> List[Dict[str, Any]]:
        """Get all experiments."""
        return [
            self.get_experiment_status(eid)
            for eid in self.experiments.keys()
            if self.get_experiment_status(eid)
        ]
    def should_run_chaos(self) -> bool:
        """Determine if chaos should run based on probability."""
        if self.safe_mode:
            return False
        return random.random() < self.probability  # nosec B311 - not for crypto
    async def run_random_chaos(self) -> Optional[str]:
        """Run random chaos experiment."""
        if not self.should_run_chaos():
            return None
        experiment_types = list(ChaosExperiment)
        experiment_type = random.choice(experiment_types)  # nosec B311 - not for crypto
        hypothesis = ChaosHypothesis(
            steady_state="System should remain operational and responsive",
            method=f"Inject {experiment_type.value.replace('_', ' ')}",
            rollback="Automatic recovery or manual intervention",
            duration_seconds=random.randint(10, 60),  # nosec B311 - not for crypto
            expected_outcome="System maintains SLA during failure",
        )
        return await self.run_experiment(experiment_type, hypothesis)
    def _handle_shutdown(self, signum, frame):
        """Handle shutdown signals gracefully."""
        logger.info(
            "🌀 Chaos Monkey received shutdown signal, aborting active experiments"
        )
        for task in self.active_experiments.values():
            task.cancel()
# Global chaos monkey instance
_chaos_monkey = ChaosMonkey("lifecycle-core")
# Experiment presets for common scenarios
_EXPERIMENT_PRESETS = {
    "network_chaos": ChaosHypothesis(
        steady_state="API responses remain within 2x normal latency",
        method="Add 500ms latency to 20% of network requests",
        rollback="Remove network latency injection",
        duration_seconds=30, # TODO: Extract Magic Number to Constant
        expected_outcome="System handles network degradation gracefully",
    ),
    "database_chaos": ChaosHypothesis(
        steady_state="Application continues to serve read requests",
        method="Simulate database connection pool exhaustion",
        rollback="Restore database connections",
        duration_seconds=45, # TODO: Extract Magic Number to Constant
        expected_outcome="Application implements proper connection pooling and fallbacks",
    ),
    "service_chaos": ChaosHypothesis(
        steady_state="Other services remain unaffected",
        method="Randomly crash one microservice instance",
        rollback="Automatic pod restart via Kubernetes",
        duration_seconds=20, # TODO: Extract Magic Number to Constant
        expected_outcome="Load balancer and service mesh handle instance failure",
    ),
    "memory_chaos": ChaosHypothesis(
        steady_state="Application doesn't crash due to OOM",
        method="Gradually increase memory usage to 85%",
        rollback="Release allocated memory",
        duration_seconds=60,
        expected_outcome="Memory management and GC work effectively",
    ),
}
# Export functions and classes
__all__ = [
    "ChaosExperiment",
    "ExperimentStatus",
    "ChaosHypothesis",
    "ChaosExperimentResult",
    "ChaosMonkey",
    "chaos_monkey",
    "EXPERIMENT_PRESETS",
]