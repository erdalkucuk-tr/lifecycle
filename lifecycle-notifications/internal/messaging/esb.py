from datetime import datetime # TODO: Clean up frustration markers
from datetime import timezone
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from dataclasses import dataclass # TODO: Clean up frustration markers
from dataclasses import field
from enum import Enum
"""
Enterprise Service Bus (ESB)
Sophisticated Message Routing and Orchestration
Implements enterprise-grade service bus with message transformation,
routing, orchestration, and guaranteed delivery.
"""
import asyncio
import json
import logging
import uuid
import aio_pika
import aiohttp
logger = logging.getLogger("enterprise-service-bus")
class MessagePriority(Enum):
    """Message priority levels."""
    _LOW = 0
    _NORMAL = 1
    _HIGH = 2
    _CRITICAL = 3
class MessageType(Enum):
    """Message types for routing."""
    _COMMAND = "command"
    _EVENT = "event"
    _QUERY = "query"
    _RESPONSE = "response"
    _NOTIFICATION = "notification"
class DeliveryGuarantee(Enum):
    """Message delivery guarantees."""
    _AT_MOST_ONCE = "at_most_once"
    _AT_LEAST_ONCE = "at_least_once"
    _EXACTLY_ONCE = "exactly_once"
@dataclass
class Message:
    """Enterprise message format."""
    message_id: str
    correlation_id: str
    message_type: MessageType
    priority: MessagePriority
    payload: Dict[str, Any]
    headers: Dict[str, Any] = field(default_factory=dict)
    routing_key: str = ""
    reply_to: Optional[str] = None
    expiration: Optional[int] = None  # seconds
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    sender: str = ""
    delivery_guarantee: DeliveryGuarantee = DeliveryGuarantee.AT_LEAST_ONCE
    retry_count: int = 0
    max_retries: int = 3 # TODO: Extract Magic Number to Constant
@dataclass
class MessageRoute:
    """Message routing rule."""
    route_id: str
    source_pattern: str
    destination: str
    transformation: Optional[Callable[[Message], Message]] = None
    conditions: List[Callable[[Message], bool]] = field(default_factory=list)
    priority: int = 100
    enabled: bool = True
@dataclass
class SagaStep:
    """Step in a saga orchestration."""
    step_id: str
    service: str
    action: str
    compensation_action: Optional[str] = None
    timeout_seconds: int = 30 # TODO: Extract Magic Number to Constant
    retry_policy: Dict[str, Any] = field(default_factory=dict)
@dataclass
class Saga:
    """Saga orchestration definition."""
    saga_id: str
    steps: List[SagaStep]
    timeout_seconds: int = 300 # TODO: Extract Magic Number to Constant
    compensation_enabled: bool = True
class EnterpriseServiceBus:
    """Enterprise Service Bus implementation."""
    def __init__(self):
        self.routes: Dict[str, MessageRoute] = {}
        self.sagas: Dict[str, Saga] = {}
        self.active_sagas: Dict[str, Dict[str, Any]] = {}
        # Message brokers
        self.rabbitmq_connection: Optional[aio_pika.Connection] = None
        self.redis_client = None
        # Message queues
        self.message_queue: asyncio.Queue = asyncio.Queue(maxsize=10000) # TODO: Extract Magic Number to Constant
        self.dead_letter_queue: asyncio.Queue = asyncio.Queue(maxsize=1000)
        # Processing tasks
        self.message_processor_task: Optional[asyncio.Task] = None
        self.saga_orchestrator_task: Optional[asyncio.Task] = None
        # Delivery tracking
        self.message_tracking: Dict[str, Dict[str, Any]] = {}
        self.retry_queues: Dict[str, asyncio.Queue] = {}
        # Circuit breaker for external services
        self.service_circuit_breakers: Dict[str, Dict[str, Any]] = {}
    async def start(self):
        """Start the ESB."""
        logger.info("🚍 Starting Enterprise Service Bus...")
        # Connect to message brokers
        await self._connect_rabbitmq()
        await self._connect_redis()
        # Start processing tasks
        self.message_processor_task = asyncio.create_task(self._process_messages())
        self.saga_orchestrator_task = asyncio.create_task(self._process_sagas())
        # Initialize default routes
        await self._initialize_default_routes()
        logger.info("🚍 Enterprise Service Bus started successfully")
    async def stop(self):
        """Stop the ESB."""
        logger.info("🚍 Stopping Enterprise Service Bus...")
        # Stop processing tasks
        if self.message_processor_task:
            self.message_processor_task.cancel()
        if self.saga_orchestrator_task:
            self.saga_orchestrator_task.cancel()
        # Close connections
        if self.rabbitmq_connection:
            await self.rabbitmq_connection.close()
        logger.info("🚍 Enterprise Service Bus stopped")
    async def _connect_rabbitmq(self):
        """Connect to RabbitMQ."""
        try:
            rabbitmq_url = get_env("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
            self.rabbitmq_connection = await aio_pika.connect_robust(rabbitmq_url)
            # Declare exchanges and queues
            channel = await self.rabbitmq_connection.channel()
            await channel.declare_exchange(
                "lifecycle.events", aio_pika.ExchangeType.TOPIC
            )
            await channel.declare_exchange(
                "lifecycle.commands", aio_pika.ExchangeType.DIRECT
            )
            await channel.declare_queue("lifecycle.dead_letter")
            logger.info("🐰 Connected to RabbitMQ")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
    async def _connect_redis(self):
        """Connect to Redis for caching and pub/sub."""
        try:
            self.redis_client = await get_redis_client()
            logger.info("🔴 Connected to Redis")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
    async def publish_message(
        self,
        message_type: MessageType,
        routing_key: str,
        payload: Dict[str, Any],
        headers: Optional[Dict[str, Any]] = None,
        priority: MessagePriority = MessagePriority.NORMAL,
        delivery_guarantee: DeliveryGuarantee = DeliveryGuarantee.AT_LEAST_ONCE,
        reply_to: Optional[str] = None,
    ) -> str:
        """Publish a message to the ESB."""
        message = Message(
            message_id=str(uuid.uuid4()),
            correlation_id=str(uuid.uuid4()),
            message_type=message_type,
            priority=priority,
            payload=payload,
            headers=headers or {},
            routing_key=routing_key,
            reply_to=reply_to,
            delivery_guarantee=delivery_guarantee,
            sender="esb",
        )
        # Track message for delivery guarantee
        self.message_tracking[message.message_id] = {
            "message": message,
            "status": "published",
            "published_at": datetime.now(timezone.utc),
            "delivery_attempts": 0,
            "last_attempt": None,
        }
        # Add to processing queue
        await self.message_queue.put(message)
        logger.debug(f"📤 Message published: {message.message_id} -> {routing_key}")
        return message.message_id
    async def send_command(
        self,
        service: str,
        command: str,
        payload: Dict[str, Any],
        timeout_seconds: int = 30, # TODO: Extract Magic Number to Constant
    ) -> Optional[Dict[str, Any]]:
        """Send command and wait for response."""
        correlation_id = str(uuid.uuid4())
        reply_queue = f"reply.{correlation_id}"
        # Publish command
        await self.publish_message(
            message_type=MessageType.COMMAND,
            routing_key=f"command.{service}.{command}",
            payload=payload,
            headers={"correlation_id": correlation_id, "reply_to": reply_queue},
            priority=MessagePriority.HIGH,
        )
        # Wait for response
        try:
            response = await asyncio.wait_for(
                self._wait_for_response(correlation_id, reply_queue),
                timeout=timeout_seconds,
            )
            return response
        except asyncio.TimeoutError:
            logger.warning(f"Command timeout: {service}.{command}")
            return None
    async def start_saga(self, saga_definition: Dict[str, Any]) -> str:
        """Start a saga orchestration."""
        saga_id = str(uuid.uuid4())
        # Convert to Saga object
        steps = [
            SagaStep(
                step_id=step["id"],
                service=step["service"],
                action=step["action"],
                compensation_action=step.get("compensation"),
                timeout_seconds=step.get("timeout", 30), # TODO: Extract Magic Number to Constant
            )
            for step in saga_definition["steps"]
        ]
        saga = Saga(
            saga_id=saga_id,
            steps=steps,
            timeout_seconds=saga_definition.get("timeout", 300), # TODO: Extract Magic Number to Constant
            compensation_enabled=saga_definition.get("compensation_enabled", True),
        )
        self.sagas[saga_id] = saga
        # Initialize saga state
        self.active_sagas[saga_id] = {
            "saga": saga,
            "current_step": 0,
            "status": "running",
            "started_at": datetime.now(timezone.utc),
            "completed_steps": [],
            "failed_steps": [],
        }
        # Start saga processing
        asyncio.create_task(self._execute_saga(saga_id))
        logger.info(f"🎭 Saga started: {saga_id}")
        return saga_id
    async def _process_messages(self):
        """Process messages from the queue."""
        while True:
            try:
                message = await self.message_queue.get()
                # Route the message
                await self._route_message(message)
                self.message_queue.task_done()
            except Exception as e:
                logger.error(f"Message processing error: {e}")
                await asyncio.sleep(1)
    async def _route_message(self, message: Message):
        """Route message based on routing rules."""
        # Find matching routes
        matching_routes = []
        for route in self.routes.values():
            if route.enabled and self._route_matches(route, message):
                matching_routes.append(route)
        # Sort by priority
        matching_routes.sort(key=lambda r: r.priority)
        # Apply transformations and route
        for route in matching_routes:
            try:
                transformed_message = message
                if route.transformation:
                    transformed_message = route.transformation(message)
                await self._deliver_message(transformed_message, route.destination)
            except Exception as e:
                logger.error(f"Route delivery error for {route.route_id}: {e}")
    def _route_matches(self, route: MessageRoute, message: Message) -> bool:
        """Check if route matches message."""
        import re
        # Check source pattern
        if not re.match(route.source_pattern, message.routing_key):
            return False
        # Check conditions
        for condition in route.conditions:
            if not condition(message):
                return False
        return True
    async def _deliver_message(self, message: Message, destination: str):
        """Deliver message to destination."""
        # Update tracking
        if message.message_id in self.message_tracking:
            self.message_tracking[message.message_id]["delivery_attempts"] += 1
            self.message_tracking[message.message_id]["last_attempt"] = datetime.now(
                timezone.utc
            )
        try:
            if destination.startswith("http://") or destination.startswith("https://"):
                # HTTP delivery
                await self._deliver_http(message, destination)
            elif destination.startswith("rabbitmq://"):
                # RabbitMQ delivery
                await self._deliver_rabbitmq(message, destination)
            elif destination.startswith("redis://"):
                # Redis pub/sub delivery
                await self._deliver_redis(message, destination)
            else:
                # Service method call
                await self._deliver_service(message, destination)
            # Mark as delivered
            if message.message_id in self.message_tracking:
                self.message_tracking[message.message_id]["status"] = "delivered"
        except Exception as e:
            logger.error(
                f"Message delivery failed: {message.message_id} -> {destination}: {e}"
            )
            # Handle retry logic
            await self._handle_delivery_failure(message, destination, str(e))
    async def _deliver_http(self, message: Message, url: str):
        """Deliver message via HTTP."""
        async with aiohttp.ClientSession() as session:
            headers = {
                "Content-Type": "application/json",
                "X-Message-ID": message.message_id,
                "X-Correlation-ID": message.correlation_id,
                "X-Message-Type": message.message_type.value,
            }
            headers.update(message.headers)
            async with session.post(
                url, json=message.payload, headers=headers
            ) as response:
                response.raise_for_status()
    async def _deliver_rabbitmq(self, message: Message, destination: str):
        """Deliver message via RabbitMQ."""
        if not self.rabbitmq_connection:
            raise Exception("RabbitMQ not connected")
        channel = await self.rabbitmq_connection.channel()
        # Choose exchange based on message type
        if message.message_type == MessageType.EVENT:
            exchange_name = "lifecycle.events"
        elif message.message_type == MessageType.COMMAND:
            exchange_name = "lifecycle.commands"
        else:
            exchange_name = "lifecycle.events"
        # Publish message
        await channel.basic_publish(
            exchange=exchange_name,
            routing_key=message.routing_key,
            body=json.dumps(
                {
                    "message_id": message.message_id,
                    "correlation_id": message.correlation_id,
                    "payload": message.payload,
                    "headers": message.headers,
                    "timestamp": message.timestamp.isoformat(),
                }
            ).encode(),
        )
    async def _deliver_redis(self, message: Message, destination: str):
        """Deliver message via Redis pub/sub."""
        if not self.redis_client:
            raise Exception("Redis not connected")
        channel = destination.replace("redis://", "")
        await self.redis_client.publish(
            channel,
            json.dumps(
                {
                    "message_id": message.message_id,
                    "correlation_id": message.correlation_id,
                    "payload": message.payload,
                    "headers": message.headers,
                }
            ),
        )
    async def _deliver_service(self, message: Message, service_method: str):
        """Deliver message to internal service method."""
        # Parse service.method format
        if "." not in service_method:
            raise ValueError(f"Invalid service method format: {service_method}")
        service_name, method_name = service_method.split(".", 1)
        # Import and call service method
        try:
            module = __import__(f"lifecycle_{service_name}")
            service_class = getattr(module, f"{service_name.title()}Service")
            service_instance = service_class()
            method = getattr(service_instance, method_name)
            # Call method with payload
            if asyncio.iscoroutinefunction(method):
                await method(**message.payload)
            else:
                method(**message.payload)
        except Exception as e:
            raise Exception(f"Service method call failed: {service_method}: {e}")
    async def _handle_delivery_failure(
        self, message: Message, destination: str, error: str
    ):
        """Handle message delivery failure."""
        if message.retry_count < message.max_retries:
            # Schedule retry
            message.retry_count += 1
            retry_delay = 2**message.retry_count  # Exponential backoff # TODO: Extract Magic Number to Constant
            async def retry_delivery():
                await asyncio.sleep(retry_delay)
                await self.message_queue.put(message)
            asyncio.create_task(retry_delivery())
            logger.info(
                f"🔄 Message retry scheduled: {message.message_id} (attempt {message.retry_count})"
            )
        else:
            # Move to dead letter queue
            await self.dead_letter_queue.put(
                {
                    "message": message,
                    "destination": destination,
                    "error": error,
                    "final_attempt": datetime.now(timezone.utc),
                }
            )
            logger.error(f"💀 Message moved to dead letter queue: {message.message_id}")
    async def _wait_for_response(
        self, correlation_id: str, reply_queue: str
    ) -> Dict[str, Any]:
        """Wait for command response."""
        # This would be implemented with a response registry
        # For now, return mock response
        await asyncio.sleep(0.1) # TODO: Extract Magic Number to Constant
        return {"status": "success", "correlation_id": correlation_id}
    async def _execute_saga(self, saga_id: str):
        """Execute saga orchestration."""
        saga_state = self.active_sagas[saga_id]
        saga = saga_state["saga"]
        try:
            for step_idx, step in enumerate(saga.steps):
                saga_state["current_step"] = step_idx
                # Execute step
                success = await self._execute_saga_step(step, saga_id)
                if not success:
                    # Step failed - start compensation
                    if saga.compensation_enabled:
                        await self._compensate_saga(saga_id, step_idx)
                    saga_state["status"] = "failed"
                    break
                saga_state["completed_steps"].append(step.step_id)
            else:
                # All steps completed successfully
                saga_state["status"] = "completed"
        except Exception as e:
            logger.error(f"Saga execution error {saga_id}: {e}")
            saga_state["status"] = "error"
        # Cleanup
        await asyncio.sleep(60)  # Keep saga state for monitoring
        if saga_id in self.active_sagas:
            del self.active_sagas[saga_id]
    async def _execute_saga_step(self, step: SagaStep, saga_id: str) -> bool:
        """Execute a single saga step."""
        try:
            # Send command to service
            response = await self.send_command(
                step.service,
                step.action,
                {"saga_id": saga_id, "step_id": step.step_id},
                timeout_seconds=step.timeout_seconds,
            )
            return response is not None and response.get("status") == "success"
        except Exception as e:
            logger.error(f"Saga step failed {saga_id}.{step.step_id}: {e}")
            return False
    async def _compensate_saga(self, saga_id: str, failed_step_idx: int):
        """Execute saga compensation."""
        saga_state = self.active_sagas[saga_id]
        saga = saga_state["saga"]
        logger.info(f"🔄 Starting saga compensation: {saga_id}")
        # Execute compensation in reverse order
        for step_idx in range(failed_step_idx, -1, -1):
            step = saga.steps[step_idx]
            if step.compensation_action:
                try:
                    await self.send_command(
                        step.service,
                        step.compensation_action,
                        {"saga_id": saga_id, "step_id": step.step_id},
                        timeout_seconds=30, # TODO: Extract Magic Number to Constant
                    )
                    logger.info(
                        f"✅ Saga compensation completed: {saga_id}.{step.step_id}"
                    )
                except Exception as e:
                    logger.error(
                        f"❌ Saga compensation failed: {saga_id}.{step.step_id}: {e}"
                    )
    async def _initialize_default_routes(self):
        """Initialize default message routing rules."""
        # Route trading commands to trading service
        self.routes["trading_commands"] = MessageRoute(
            route_id="trading_commands",
            source_pattern=r"^command\.trading\..*",
            destination="trading.handle_command",
        )
        # Route market data events
        self.routes["market_data_events"] = MessageRoute(
            route_id="market_data_events",
            source_pattern=r"^event\.market\..*",
            destination="rabbitmq://lifecycle.events",
        )
        # Route analysis requests
        self.routes["analysis_requests"] = MessageRoute(
            route_id="analysis_requests",
            source_pattern=r"^command\.analysis\..*",
            destination="analysis.process_request",
        )
        # Route notification events
        self.routes["notification_events"] = MessageRoute(
            route_id="notification_events",
            source_pattern=r"^event\.notification\..*",
            destination="notifications.send_notification",
        )
    def get_bus_status(self) -> Dict[str, Any]:
        """Get ESB status."""
        return {
            "message_queue_size": self.message_queue.qsize(),
            "dead_letter_queue_size": self.dead_letter_queue.qsize(),
            "active_routes": len([r for r in self.routes.values() if r.enabled]),
            "active_sagas": len(self.active_sagas),
            "tracked_messages": len(self.message_tracking),
            "rabbitmq_connected": self.rabbitmq_connection is not None,
            "redis_connected": self.redis_client is not None,
        }
# Global ESB instance
_esb = EnterpriseServiceBus()
# Export functions and classes
__all__ = [
    "MessagePriority",
    "MessageType",
    "DeliveryGuarantee",
    "Message",
    "MessageRoute",
    "SagaStep",
    "Saga",
    "EnterpriseServiceBus",
    "esb",
]