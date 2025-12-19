"""
Rust Executor Client Service
High-performance trade execution via lifecycle-executor (Rust)
"""
import httpx
import logging
from typing import Optional, Dict, Any
from decimal import Decimal
from constants import EXECUTOR_URL

logger = logging.getLogger("executor-client")

class ExecutorClient:
    """
    Client for the Rust-based high-performance trade executor.
    Used for sub-millisecond order execution.
    """
    
    def __init__(self, base_url: str = None):
        self.base_url = base_url or EXECUTOR_URL
        self._client: Optional[httpx.AsyncClient] = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(30.0, connect=5.0)
            )
        return self._client
    
    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    async def health_check(self) -> Dict[str, Any]:
        """Check executor health status"""
        try:
            client = await self._get_client()
            response = await client.get("/health")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Executor health check failed: {e}")
            return {"status": "unreachable", "error": str(e)}
    
    async def execute_order(
        self,
        symbol: str,
        side: str,  # "BUY" or "SELL"
        order_type: str,  # "MARKET", "LIMIT", etc.
        quantity: Decimal,
        price: Optional[Decimal] = None,
        client_order_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute an order via the Rust executor for low-latency execution.
        
        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            side: Order side ("BUY" or "SELL")
            order_type: Order type ("MARKET", "LIMIT", "STOP_LOSS", "TAKE_PROFIT")
            quantity: Order quantity
            price: Optional price for limit orders
            client_order_id: Optional client-generated order ID
            
        Returns:
            Order execution result with latency metrics
        """
        try:
            client = await self._get_client()
            
            payload = {
                "symbol": symbol,
                "side": side.upper(),
                "order_type": order_type.upper(),
                "quantity": str(quantity),
            }
            
            if price is not None:
                payload["price"] = str(price)
            
            if client_order_id:
                payload["client_order_id"] = client_order_id
            
            logger.info(f"Executing order via Rust executor: {symbol} {side} {quantity}")
            
            response = await client.post("/api/v1/order", json=payload)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Order executed: {result.get('order_id')} in {result.get('latency_ms')}ms")
            
            return result
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Executor HTTP error: {e.response.status_code} - {e.response.text}")
            return {"error": str(e), "status": "failed"}
        except Exception as e:
            logger.error(f"Executor error: {e}")
            return {"error": str(e), "status": "failed"}
    
    async def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """Cancel an order via the executor"""
        try:
            client = await self._get_client()
            response = await client.post("/api/v1/order/cancel", json=order_id)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Cancel order failed: {e}")
            return {"error": str(e), "status": "failed"}
    
    async def is_available(self) -> bool:
        """Check if executor is available"""
        health = await self.health_check()
        return health.get("status") == "healthy"


# Singleton instance
_executor_client: Optional[ExecutorClient] = None

def get_executor_client() -> ExecutorClient:
    """Get singleton executor client instance"""
    global _executor_client
    if _executor_client is None:
        _executor_client = ExecutorClient()
    return _executor_client

async def close_executor_client():
    """Close executor client on shutdown"""
    global _executor_client
    if _executor_client:
        await _executor_client.close()
        _executor_client = None
