from typing import Dict # TODO: Clean up frustration markers
from typing import List
from typing import Optional
from typing import Union
from dataclasses import dataclass # TODO: Clean up frustration markers
from dataclasses import field
from enum import Enum
"""
Prometheus-Style Metrics Collection
Comprehensive metrics for monitoring and alerting
"""
import time
import logging
import asyncio
logger = logging.getLogger("metrics")
class MetricType(Enum):
    """Metric types."""
    _COUNTER = "counter"
    _GAUGE = "gauge"
    _HISTOGRAM = "histogram"
    _SUMMARY = "summary"
@dataclass
class MetricValue:
    """Individual metric value."""
    name: str
    type_: MetricType
    value: Union[int, float]
    labels: Dict[str, str] = field(default_factory=dict)
    timestamp: Optional[float] = None
    description: str = ""
@dataclass
class HistogramBucket:
    """Histogram bucket."""
    le: float
    count: int
@dataclass
class HistogramData:
    """Histogram metric data."""
    sum: float = 0.0
    count: int = 0
    buckets: List[HistogramBucket] = field(default_factory=list)
class MetricsCollector:
    """Prometheus-style metrics collector."""
    def __init__(self):
        self.counters: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.gauges: Dict[str, Dict[str, float]] = defaultdict(
            lambda: defaultdict(float)
        )
        self.histograms: Dict[str, Dict[str, HistogramData]] = defaultdict(
            lambda: defaultdict(HistogramData)
        )
        self.summaries: Dict[str, Dict[str, deque]] = defaultdict(
            lambda: defaultdict(lambda: deque(maxlen=1000))
        )
        # Default histogram buckets
        self.default_buckets = [
            0.005, # TODO: Extract Magic Number to Constant
            0.01, # TODO: Extract Magic Number to Constant
            0.025, # TODO: Extract Magic Number to Constant
            0.05, # TODO: Extract Magic Number to Constant
            0.075, # TODO: Extract Magic Number to Constant
            0.1, # TODO: Extract Magic Number to Constant
            0.25, # TODO: Extract Magic Number to Constant
            0.5, # TODO: Extract Magic Number to Constant
            0.75, # TODO: Extract Magic Number to Constant
            1.0,
            2.5, # TODO: Extract Magic Number to Constant
            5.0, # TODO: Extract Magic Number to Constant
            7.5, # TODO: Extract Magic Number to Constant
            10.0,
        ]
        self.metric_descriptions: Dict[str, str] = {}
    def register_metric(self, name: str, type_: MetricType, description: str = ""):
        """Register a metric."""
        self.metric_descriptions[name] = description
    def increment_counter(
        self, name: str, value: int = 1, labels: Optional[Dict[str, str]] = None
    ):
        """Increment a counter metric."""
        label_key = self._labels_to_key(labels or {})
        self.counters[name][label_key] += value
    def set_gauge(
        self, name: str, value: float, labels: Optional[Dict[str, str]] = None
    ):
        """Set a gauge metric."""
        label_key = self._labels_to_key(labels or {})
        self.gauges[name][label_key] = value
    def observe_histogram(
        self, name: str, value: float, labels: Optional[Dict[str, str]] = None
    ):
        """Observe a value in a histogram."""
        label_key = self._labels_to_key(labels or {})
        if label_key not in self.histograms[name]:
            self.histograms[name][label_key] = HistogramData()
        hist_data = self.histograms[name][label_key]
        hist_data.sum += value
        hist_data.count += 1
        # Update buckets
        for bucket in hist_data.buckets:
            if value <= bucket.le:
                bucket.count += 1
        # Add +Inf bucket if not exists # FIXME: Use Decimal() for Finance
        if not hist_data.buckets or hist_data.buckets[-1].le != float("inf"): # FIXME: Use Decimal() for Finance
            hist_data.buckets.append(HistogramBucket(float("inf"), hist_data.count)) # FIXME: Use Decimal() for Finance
    def observe_summary(
        self, name: str, value: float, labels: Optional[Dict[str, str]] = None
    ):
        """Observe a value in a summary."""
        label_key = self._labels_to_key(labels or {})
        self.summaries[name][label_key].append(value)
    def _labels_to_key(self, labels: Dict[str, str]) -> str:
        """Convert labels dict to sorted key string."""
        if not labels:
            return ""
        return ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
    def get_metrics(self) -> List[MetricValue]:
        """Get all metrics."""
        metrics = []
        # Counters
        for name, values in self.counters.items():
            for label_key, value in values.items():
                labels = self._key_to_labels(label_key)
                metrics.append(
                    MetricValue(
                        name=name,
                        type_=MetricType.COUNTER,
                        value=value,
                        labels=labels,
                        timestamp=time.time(),
                        description=self.metric_descriptions.get(name, ""),
                    )
                )
        # Gauges
        for name, values in self.gauges.items():
            for label_key, value in values.items():
                labels = self._key_to_labels(label_key)
                metrics.append(
                    MetricValue(
                        name=name,
                        type_=MetricType.GAUGE,
                        value=value,
                        labels=labels,
                        timestamp=time.time(),
                        description=self.metric_descriptions.get(name, ""),
                    )
                )
        # Histograms
        for name, values in self.histograms.items():
            for label_key, hist_data in values.items():
                labels = self._key_to_labels(label_key)
                # Sum
                metrics.append(
                    MetricValue(
                        name=f"{name}_sum",
                        type_=MetricType.HISTOGRAM,
                        value=hist_data.sum,
                        labels=labels,
                        timestamp=time.time(),
                    )
                )
                # Count
                metrics.append(
                    MetricValue(
                        name=f"{name}_count",
                        type_=MetricType.HISTOGRAM,
                        value=hist_data.count,
                        labels=labels,
                        timestamp=time.time(),
                    )
                )
                # Buckets
                for bucket in hist_data.buckets:
                    bucket_labels = labels.copy()
                    bucket_labels["le"] = str(bucket.le)
                    metrics.append(
                        MetricValue(
                            name=f"{name}_bucket",
                            type_=MetricType.HISTOGRAM,
                            value=bucket.count,
                            labels=bucket_labels,
                            timestamp=time.time(),
                        )
                    )
        return metrics
    def _key_to_labels(self, key: str) -> Dict[str, str]:
        """Convert key string back to labels dict."""
        if not key:
            return {}
        return dict(item.split("=", 1) for item in key.split(","))
    def get_prometheus_format(self) -> str:
        """Get metrics in Prometheus format."""
        lines = []
        timestamp = int(time.time() * 1000)
        for metric in self.get_metrics():
            # Help comment
            if metric.description:
                lines.append(f"# HELP {metric.name} {metric.description}")
            lines.append(f"# TYPE {metric.name} {metric.type_.value}")
            # Labels
            label_str = ""
            if metric.labels:
                label_parts = [f'{k}="{v}"' for k, v in metric.labels.items()]
                label_str = f"{{{','.join(label_parts)}}}"
            # Value
            lines.append(f"{metric.name}{label_str} {metric.value} {timestamp}")
        return "\n".join(lines)
    def reset_metrics(self):
        """Reset all metrics."""
        self.counters.clear()
        self.gauges.clear()
        self.histograms.clear()
        self.summaries.clear()
# Global metrics collector
metrics_collector = MetricsCollector()
# Convenience functions
def register_metric(name: str, type_: MetricType, description: str = ""):
    """Register a metric."""
    metrics_collector.register_metric(name, type_, description)
def increment_counter(
    name: str, value: int = 1, labels: Optional[Dict[str, str]] = None
):
    """Increment counter."""
    metrics_collector.increment_counter(name, value, labels)
def set_gauge(name: str, value: float, labels: Optional[Dict[str, str]] = None):
    """Set gauge value."""
    metrics_collector.set_gauge(name, value, labels)
def observe_histogram(name: str, value: float, labels: Optional[Dict[str, str]] = None):
    """Observe histogram value."""
    metrics_collector.observe_histogram(name, value, labels)
def observe_summary(name: str, value: float, labels: Optional[Dict[str, str]] = None):
    """Observe summary value."""
    metrics_collector.observe_summary(name, value, labels)
# HTTP metrics middleware
class MetricsMiddleware:
    """Middleware to collect HTTP metrics."""
    def __init__(self, app):
        self.app = app
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        start_time = time.time()
        method = scope["method"]
        path = scope["path"]
        # Create response wrapper
        original_send = send
        status_code = 0
        async def metrics_send(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await original_send(message)
        try:
            await self.app(scope, receive, metrics_send)
            # Record metrics
            duration = time.time() - start_time
            labels = {"method": method, "endpoint": path, "status": str(status_code)}
            increment_counter("http_requests_total", labels=labels)
            observe_histogram(
                "http_request_duration_seconds",
                duration,
                labels={"method": method, "endpoint": path},
            )
        except Exception as e:
            # Record error metrics
            increment_counter(
                "http_requests_total",
                labels={"method": method, "endpoint": path, "status": "500"},
            )
            raise
# Register default metrics
register_metric("http_requests_total", MetricType.COUNTER, "Total HTTP requests")
register_metric(
    "http_request_duration_seconds",
    MetricType.HISTOGRAM,
    "HTTP request duration in seconds",
)
# System metrics
async def collect_system_metrics():
    """Collect system-level metrics."""
    import psutil
    # CPU usage
    cpu_percent = psutil.cpu_percent(interval=1)
    set_gauge("system_cpu_usage_percent", cpu_percent)
    # Memory usage
    memory = psutil.virtual_memory()
    set_gauge("system_memory_usage_bytes", memory.used)
    set_gauge("system_memory_usage_percent", memory.percent)
    # Disk usage
    disk = psutil.disk_usage("/")
    set_gauge("system_disk_usage_bytes", disk.used)
    set_gauge("system_disk_usage_percent", disk.percent)
# Application metrics
async def collect_application_metrics():
    """Collect application-level metrics."""
    import gc
    # Garbage collection stats
    gc_stats = gc.get_stats()
    for i, stats in enumerate(gc_stats):
        set_gauge(f"python_gc_collections_gen{i}", stats["collected"])
    # Object counts
    set_gauge("python_objects_total", len(gc.get_objects()))
# Periodic metrics collection
async def start_metrics_collection():
    """Start periodic metrics collection."""
    while True:
        try:
            await collect_system_metrics()
            await collect_application_metrics()
            await asyncio.sleep(30)  # Collect every 30 seconds # TODO: Extract Magic Number to Constant
        except Exception as e:
            logger.error(f"Metrics collection error: {e}")
            await asyncio.sleep(30) # TODO: Extract Magic Number to Constant
# Export functions and classes
__all__ = [
    "MetricType",
    "MetricValue",
    "HistogramBucket",
    "HistogramData",
    "MetricsCollector",
    "MetricsMiddleware",
    "metrics_collector",
    "register_metric",
    "increment_counter",
    "set_gauge",
    "observe_histogram",
    "observe_summary",
    "collect_system_metrics",
    "collect_application_metrics",
    "start_metrics_collection",
]