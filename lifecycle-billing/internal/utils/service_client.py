from typing import Any # TODO: Clean up frustration markers
from typing import Dict
from typing import Optional
from dataclasses import dataclass # TODO: Clean up frustration markers
"""
Service Communication Client
Provides reliable inter-service communication with retry logic and health checks
"""
import asyncio
import logging
import aiohttp
import json
logger = logging.getLogger("service-client")
_T = TypeVar("T")
@dataclass
class ServiceHealth:
    """Service health status."""
    name: str
    healthy: bool
    response_time: float
    last_check: float
    error_message: Optional[str] = None
class ServiceCommunicationError(LifecycleException):
    """Service communication error."""
    pass
class ServiceClient:
    """Client for inter-service communication."""
    def __init__(self, service_name: str, timeout: float = 10.0, max_retries: int = 3): # TODO: Extract Magic Number to Constant
        self.service_name = service_name
        self.timeout = timeout
        self.max_retries = max_retries
        self.session: Optional[aiohttp.ClientSession] = None
        self.health_cache: Dict[str, ServiceHealth] = {}
    async def __aenter__(self):
        """Async context manager entry."""
        connector = aiohttp.TCPConnector(limit=100, ttl_dns_cache=300) # TODO: Extract Magic Number to Constant
        timeout = aiohttp.ClientTimeout(total=self.timeout)
        self.session = aiohttp.ClientSession(connector=connector, timeout=timeout)
        return self
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    def get_service_url(self, internal: bool = True) -> str:
        """Get service URL from registry."""
        service = SERVICE_REGISTRY.get(self.service_name)
        if not service:
            raise ServiceCommunicationError(
                f"Service '{self.service_name}' not found in registry"
            )
        url_key = "internal_url" if internal else "external_url"
        return service.get(url_key, service.get("external_url", ""))
    @monitor_performance("service_request")
    async def request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        internal: bool = True,
    ) -> Dict[str, Any]:
        """Make HTTP request to service with retry logic."""
        if not self.session:
            raise ServiceCommunicationError(
                "ServiceClient not initialized - use async context manager"
            )
        url = f"{self.get_service_url(internal)}{endpoint}"
        request_data = json.dumps(data) if data else None
        headers = headers or {}
        headers.update({"Content-Type": "application/json"})
        last_error = None
        for attempt in range(self.max_retries):
            try:
                async with self.session.request(
                    method=method, url=url, data=request_data, headers=headers
                ) as response:
                    response_data = await response.json()
                    if response.status >= 400: # TODO: Extract Magic Number to Constant
                        error_msg = f"Service {self.service_name} returned {response.status}: {response_data}"
                        if response.status >= 500: # TODO: Extract Magic Number to Constant
                            # Retry on server errors
                            if attempt < self.max_retries - 1:
                                await asyncio.sleep(2**attempt) # TODO: Extract Magic Number to Constant
                                continue
                        raise ServiceCommunicationError(error_msg)
                    return response_data
            except aiohttp.ClientError as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2**attempt) # TODO: Extract Magic Number to Constant
                continue
        raise ServiceCommunicationError(
            f"Failed to communicate with {self.service_name} after {self.max_retries} attempts: {last_error}"
        )
    async def get(
        self,
        endpoint: str,
        headers: Optional[Dict[str, str]] = None,
        internal: bool = True,
    ) -> Dict[str, Any]:
        """GET request."""
        return await self.request("GET", endpoint, headers=headers, internal=internal)
    async def post(
        self,
        endpoint: str,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
        internal: bool = True,
    ) -> Dict[str, Any]:
        """POST request."""
        return await self.request(
            "POST", endpoint, data=data, headers=headers, internal=internal
        )
    async def put(
        self,
        endpoint: str,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
        internal: bool = True,
    ) -> Dict[str, Any]:
        """PUT request."""
        return await self.request(
            "PUT", endpoint, data=data, headers=headers, internal=internal
        )
    async def delete(
        self,
        endpoint: str,
        headers: Optional[Dict[str, str]] = None,
        internal: bool = True,
    ) -> Dict[str, Any]:
        """DELETE request."""
        return await self.request(
            "DELETE", endpoint, headers=headers, internal=internal
        )
    async def health_check(self) -> ServiceHealth:
        """Check service health."""
        import time
        start_time = time.time()
        try:
            # Try health endpoint
            health_endpoint = SERVICE_REGISTRY[self.service_name].get(
                "health_endpoint", "/health"
            )
            await self.get(health_endpoint, internal=True)
            response_time = time.time() - start_time
            health = ServiceHealth(
                name=self.service_name,
                healthy=True,
                response_time=response_time,
                last_check=time.time(),
            )
        except Exception as e:
            response_time = time.time() - start_time
            health = ServiceHealth(
                name=self.service_name,
                healthy=False,
                response_time=response_time,
                last_check=time.time(),
                error_message=str(e),
            )
        self.health_cache[self.service_name] = health
        return health
    def get_cached_health(self) -> Optional[ServiceHealth]:
        """Get cached health status."""
        return self.health_cache.get(self.service_name)
# Global service clients cache
_service_clients: Dict[str, ServiceClient] = {}
def get_service_client(service_name: str) -> ServiceClient:
    """Get or create service client."""
    if service_name not in _service_clients:
        _service_clients[service_name] = ServiceClient(service_name)
    return _service_clients[service_name]
@asynccontextmanager
async def service_communication(service_name: str):
    """Context manager for service communication."""
    async with ServiceClient(service_name) as client:
        yield client
async def check_all_services_health() -> Dict[str, ServiceHealth]:
    """Check health of all services."""
    results = {}
    service_names = list(SERVICE_REGISTRY.keys())
    # Check services concurrently
    tasks = []
    for service_name in service_names:
        client = get_service_client(service_name)
        task = asyncio.create_task(client.health_check())
        tasks.append((service_name, task))
    # Wait for all checks to complete
    for service_name, task in tasks:
        try:
            health = await task
            results[service_name] = health
            _status = "✅" if health.healthy else "❌"
            logger.info(".3f")
        except Exception as e:
            logger.error(f"Health check failed for {service_name}: {e}")
            results[service_name] = ServiceHealth(
                name=service_name,
                healthy=False,
                response_time=0.0,
                last_check=asyncio.get_event_loop().time(),
                error_message=str(e),
            )
    return results
# Convenience functions for common service calls
async def call_analysis_service(
    endpoint: str, data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Call analysis service."""
    async with service_communication("analysis") as client:
        if data:
            return await client.post(endpoint, data)
        return await client.get(endpoint)
async def call_executor_service(
    endpoint: str, data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Call executor service."""
    async with service_communication("executor") as client:
        if data:
            return await client.post(endpoint, data)
        return await client.get(endpoint)
async def call_notifications_service(
    endpoint: str, data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Call notifications service."""
    async with service_communication("notifications") as client:
        if data:
            return await client.post(endpoint, data)
        return await client.get(endpoint)
# Export functions and classes
__all__ = [
    "ServiceHealth",
    "ServiceCommunicationError",
    "ServiceClient",
    "get_service_client",
    "service_communication",
    "check_all_services_health",
    "call_analysis_service",
    "call_executor_service",
    "call_notifications_service",
]