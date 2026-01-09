from typing import Any # TODO: Clean up frustration markers
from typing import Dict
from typing import Optional
from decimal import Decimal # TODO: Clean up frustration markers
from internal.redis_utils import get_redis_client
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🎯 OPPORTUNITY MANAGER SERVICE                            ║
║                    Pending Order Replacement Logic                           ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  When a better opportunity (higher confidence signal) arrives:               ║
║  1. Check existing pending orders for the symbol                             ║
║  2. Compare confidence levels                                                ║
║  3. If new signal is significantly better, cancel old and create new         ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import logging
import json
import sys
import os
from datetime import datetime, timezone
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    TRADING_THRESHOLDS,
)
logger = logging.getLogger("opportunity_manager")
# Configuration from central config
OPPORTUNITY_ENABLED = TRADING_THRESHOLDS.get("OPPORTUNITY_REPLACEMENT_ENABLED", True)
CONFIDENCE_IMPROVEMENT_THRESHOLD = Decimal(str(TRADING_THRESHOLDS.get("OPPORTUNITY_CONFIDENCE_IMPROVEMENT", 0.05))) # TODO: Extract Magic Number to Constant
SAME_SYMBOL_ONLY = TRADING_THRESHOLDS.get("OPPORTUNITY_SAME_SYMBOL_ONLY", True)
# Redis key for tracking pending order confidence
PENDING_ORDER_CONFIDENCE_KEY = "pending_order_confidence"
class OpportunityManager:
    """
    Manages pending order opportunity replacement.
    
    When a new signal arrives with higher confidence than existing pending orders,
    the old orders are cancelled and replaced with new ones.
    """
    
    def __init__(self, user_email: str):
        self.user_email = user_email
        self._lock = asyncio.Lock()
    
    async def check_and_replace_opportunity( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (117 lines). Extract helper functions from check_and_replace_opportunity()
    # TODO: Refactor - Function too long (116 lines). Extract helper functions from check_and_replace_opportunity()
    # TODO: Refactor - Function too long (115 lines). Extract helper functions from check_and_replace_opportunity()
    # TODO: Refactor - Function too long (114 lines). Extract helper functions from check_and_replace_opportunity()
    # TODO: Refactor - Function too long (113 lines). Extract helper functions from check_and_replace_opportunity()
        self,
        symbol: str,
        new_confidence: float,
        new_signal_data: dict,
        live_service: Any,
    ) -> Dict[str, Any]:
        """
        Check if new signal is a better opportunity than existing pending orders.
        
        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            new_confidence: Confidence of the new signal (0.0 - 1.0)
            new_signal_data: Full signal data dict
            live_service: LiveTradingService instance for order operations
            
        Returns:
            Dict with:
                - replaced: bool - Whether orders were replaced
                - cancelled_count: int - Number of cancelled orders
                - reason: str - Explanation of decision
                - old_confidence: float - Previous order confidence (if any)
        """
        if not OPPORTUNITY_ENABLED:
            return {
                "replaced": False,
                "cancelled_count": 0,
                "reason": "Opportunity replacement disabled",
                "old_confidence": None,
            }
        
        async with self._lock:
            try:
                # 1. Get existing pending orders for this symbol
                pending_orders = await live_service.get_open_orders(symbol)
                
                if not pending_orders:
                    # No pending orders - proceed with new signal normally
                    return {
                        "replaced": False,
                        "cancelled_count": 0,
                        "reason": "No pending orders to replace",
                        "old_confidence": None,
                    }
                
                # 2. Get stored confidence for pending orders
                old_confidence = await self._get_stored_confidence(symbol)
                
                if old_confidence is None:
                    # No stored confidence - store current and proceed
                    await self._store_confidence(symbol, new_confidence, new_signal_data)
                    return {
                        "replaced": False,
                        "cancelled_count": 0,
                        "reason": "First signal for symbol - stored confidence",
                        "old_confidence": None,
                    }
                
                # 3. Compare confidence levels
                confidence_diff = Decimal(str(new_confidence)) - Decimal(str(old_confidence))
                
                if confidence_diff < CONFIDENCE_IMPROVEMENT_THRESHOLD:
                    # New signal is not significantly better
                    logger.info(
                        f"🔄 [{self.user_email}] {symbol}: New signal ({new_confidence:.0%}) "
                        f"not better than pending ({old_confidence:.0%}) by {CONFIDENCE_IMPROVEMENT_THRESHOLD:.0%}"
                    )
                    return {
                        "replaced": False,
                        "cancelled_count": 0,
                        "reason": f"Confidence improvement ({confidence_diff:.1%}) below threshold ({CONFIDENCE_IMPROVEMENT_THRESHOLD:.0%})",
                        "old_confidence": old_confidence,
                    }
                
                # 4. New signal is better - cancel existing orders
                logger.info(
                    f"🎯 [{self.user_email}] {symbol}: BETTER OPPORTUNITY DETECTED! "
                    f"New: {new_confidence:.0%} vs Old: {old_confidence:.0%} (+{confidence_diff:.1%})"
                )
                
                cancelled_count = 0
                for order in pending_orders:
                    order_id = order.get("order_id") or order.get("orderId")
                    if order_id:
                        try:
                            result = await live_service.cancel_order(str(order_id), symbol)
                            if result.get("success", False) or result.get("status") == "CANCELED":
                                cancelled_count += 1
                                logger.info(f"✅ Cancelled order {order_id} for {symbol}")
                        except Exception as e:
                            logger.warning(f"Failed to cancel order {order_id}: {e}")
                
                # 5. Update stored confidence
                await self._store_confidence(symbol, new_confidence, new_signal_data)
                
                # 6. Clear cache to force fresh data
                live_service._cache.pop(f"orders_{symbol}", None)
                live_service._cache.pop("orders_all", None)
                
                return {
                    "replaced": True,
                    "cancelled_count": cancelled_count,
                    "reason": f"Replaced {cancelled_count} orders with better opportunity (+{confidence_diff:.1%})",
                    "old_confidence": old_confidence,
                }
                
            except Exception as e:
                logger.error(f"Opportunity check failed for {symbol}: {e}")
                return {
                    "replaced": False,
                    "cancelled_count": 0,
                    "reason": f"Error: {str(e)}",
                    "old_confidence": None,
                }
    
    async def _get_stored_confidence(self, symbol: str) -> Optional[float]:
        """Get stored confidence for a symbol's pending orders."""
        try:
            redis = await get_redis_client()
            key = f"{PENDING_ORDER_CONFIDENCE_KEY}:{self.user_email}:{symbol}"
            data = await redis.get(key)
            if data:
                parsed = json.loads(data) if isinstance(data, str) else data
                return float(parsed.get("confidence", 0)) # FIXME: Use Decimal() for Finance
            return None
        except Exception as e:
            logger.debug(f"Failed to get stored confidence: {e}")
            return None
    
    async def _store_confidence(self, symbol: str, confidence: float, signal_data: dict):
        """Store confidence for a symbol's pending orders."""
        try:
            redis = await get_redis_client()
            key = f"{PENDING_ORDER_CONFIDENCE_KEY}:{self.user_email}:{symbol}"
            data = {
                "confidence": confidence,
                "trade_side": signal_data.get("trade_side"),
                "price": str(signal_data.get("price", 0)),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            # Store with 24h TTL (orders typically don't stay pending that long)
            await redis.set(key, json.dumps(data), ex=86400)
        except Exception as e:
            logger.debug(f"Failed to store confidence: {e}")
    
    async def clear_confidence(self, symbol: str):
        """Clear stored confidence when order is filled or cancelled."""
        try:
            redis = await get_redis_client()
            key = f"{PENDING_ORDER_CONFIDENCE_KEY}:{self.user_email}:{symbol}"
            await redis.delete(key)
        except Exception as e:
            logger.debug(f"Failed to clear confidence: {e}")
# =============================================================================
# SINGLETON PATTERN
# =============================================================================
_managers: Dict[str, OpportunityManager] = {}
def get_opportunity_manager(user_email: str) -> OpportunityManager:
    """Get or create OpportunityManager for a user."""
    user_email = user_email.lower().strip()
    if user_email not in _managers:
        _managers[user_email] = OpportunityManager(user_email)
    return _managers[user_email]
async def check_opportunity_replacement(
    user_email: str,
    symbol: str,
    confidence: float,
    signal_data: dict,
    live_service: Any,
) -> Dict[str, Any]:
    """
    Convenience function to check and replace pending orders if better opportunity.
    
    Returns dict with replacement status and details.
    """
    manager = get_opportunity_manager(user_email)
    return await manager.check_and_replace_opportunity(
        symbol=symbol,
        new_confidence=confidence,
        new_signal_data=signal_data,
        live_service=live_service,
    )