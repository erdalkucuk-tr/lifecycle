import logging
from typing import List, Dict, Any, Optional
from decimal import Decimal
import httpx
from datetime import datetime
import asyncio

# Local
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from internal.config.central_config import get_service_url

logger = logging.getLogger("trading-service")

class TradingService:
    def __init__(self):
        self.executor_url = get_service_url("executor", internal=True)
        self.market_url = get_service_url("market", internal=True)
        # In-memory store for demo/fallback
        self.orders = {}
        self.positions = {}

    async def create_order(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new order.
        For production, this would validate against risk limits, then send to Executor.
        """
        symbol = order_data.get("symbol")
        side = order_data.get("side")
        quantity = order_data.get("quantity")
        
        logger.info(f"Received Order Request: {symbol} {side} {quantity}")
        
        # Risk Check (Stub)
        if not symbol or not side:
             return {"status": "failed", "error": "Invalid order data"}

        # Determine route: Live Execution or Paper Trading?
        # For now, let's proxy to Executor Service
        try:
             async with httpx.AsyncClient(timeout=10.0) as client:
                 payload = order_data.copy()
                 # Pass through relevant fields
                 resp = await client.post(f"{self.executor_url}/api/v1/order", json=payload)
                 if resp.status_code != 200:
                     logger.error(f"Executor failed: {resp.text}")
                     return {"status": "failed", "error": f"Executor Error: {resp.text}"}
                 
                 result = resp.json()
                 # Save local record
                 order_id = result.get("order_id", f"ord_{len(self.orders)}")
                 self.orders[order_id] = {
                     "id": order_id,
                     "symbol": symbol,
                     "status": result.get("status"),
                     "timestamp": datetime.utcnow().isoformat(),
                     "details": result
                 }
                 return result
        except Exception as e:
             logger.error(f"Failed to route to executor: {e}")
             return {"status": "failed", "error": str(e)}

    async def get_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """List orders."""
        return list(self.orders.values())

    async def get_positions(self) -> List[Dict[str, Any]]:
        """Get current open positions."""
        # In a real app, we'd query the exchange or DB
        return list(self.positions.values())

# Singleton
_trading_service = None

def get_trading_service():
    global _trading_service
    if _trading_service is None:
        _trading_service = TradingService()
    return _trading_service
