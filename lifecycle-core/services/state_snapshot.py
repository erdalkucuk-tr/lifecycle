from typing import Any
from typing import Dict
from typing import Optional
from decimal import Decimal
"""
State Snapshot Service - Complete Trading State for WebSocket Reconnection (LIVE MODE ONLY)
Requirements: 11.5
This module provides complete state snapshots for WebSocket reconnection,
ensuring clients can synchronize all trading data after reconnection.
"""
import sys
from datetime import timezone, datetime
import logging
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("lifecycle-state")
class StateSnapshotService:
    """
    Provides complete trading state snapshots for WebSocket reconnection.
    Requirements: 11.5
    - Complete state snapshot on reconnection
    - Include all trading state (positions, orders, balance, bot status, etc.)
    """
    async def get_complete_snapshot(
        self,
        user_email: Optional[str] = None,
        include_settings: bool = True,
        include_ai_stats: bool = True,
    ) -> Dict[str, Any]:
        """
        Get a complete state snapshot for a user.
        """
        snapshot = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "version": "3.0",  # Unified Live Version
        }
        if not user_email:
            snapshot["balance"] = {"total": 0, "equity": 0}
            snapshot["positions"] = []
            snapshot["orders"] = []
            snapshot["tradeHistory"] = []
            snapshot["botRunning"] = False
            snapshot["isLiveMode"] = True
            return snapshot
        async with get_db_context() as db:
            live_service = await create_live_trading_service(user_email, db)
            # Real Balance
            balance = await live_service.get_balance("USDT")
            snapshot["balance"] = {
                "total": Decimal(str(balance)),
                "equity": Decimal(str(balance)),
                "reserved": 0.0,
                "usable": Decimal(str(balance)),
                "initial": 0.0,
            }
            # Positions
            positions = await live_service.get_positions()
            snapshot["positions"] = [
                p.to_dict() if hasattr(p, "to_dict") else p for p in positions
            ]
            snapshot["positionsCount"] = len(positions)
            snapshot["maxPositions"] = 10
            # Orders - Get real open orders from Binance
            try:
                orders = await live_service.get_open_orders()
                snapshot["orders"] = orders if orders else []
            except Exception as e:
                logger.warning(f"Failed to get open orders: {e}")
                snapshot["orders"] = []
            # Trade History
            trades = await live_service.get_trade_history(limit=50) # TODO: Extract Magic Number to Constant
            snapshot["tradeHistory"] = [
                t.to_dict() if hasattr(t, "to_dict") else t for t in trades
            ]
            # Bot Status
            snapshot["botRunning"] = is_bot_running_for_user(user_email)
            # Mode State - LIVE ONLY
            mode_manager = get_trading_mode_manager(user_email)
            mode_state = mode_manager.get_state()
            snapshot["marketType"] = mode_state["market_type"]
            snapshot["isLiveMode"] = True
            # AI Stats
            if include_ai_stats:
                try:
                    snapshot["aiStats"] = getattr(
                        scheduler_service, "LAST_ANALYSIS_STATS", {}
                    )
                except Exception as e:
                    logger.warning(f"Failed to get AI stats: {e}")
                    snapshot["aiStats"] = {}
            # Settings
            if include_settings:
                try:
                    settings = await ConfigService.get_all_settings(db)
                    snapshot["botSettings"] = settings
                except Exception as e:
                    logger.warning(f"Failed to get settings: {e}")
                    snapshot["botSettings"] = {}
            return snapshot
    def get_minimal_snapshot(self, user_email: Optional[str] = None) -> Dict[str, Any]:
        """
        Get a minimal state snapshot.
        """
        mode_manager = get_trading_mode_manager(user_email) if user_email else None
        mode_state = mode_manager.get_state() if mode_manager else {}
        balance = Decimal(str(mode_state.get("balance", 0)))
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "balance": balance,
            "equity": balance,
            "reserved": 0.0,
            "usable": balance,
            "positionsCount": 0,
            "botRunning": is_bot_running_for_user(user_email) if user_email else False,
            "marketType": mode_state.get("market_type", "HYBRID"),
            "isLiveMode": True,
        }
# Global service instance
_snapshot_service: Optional[StateSnapshotService] = None
def get_state_snapshot_service() -> StateSnapshotService:
    """Get the global state snapshot service instance"""
    global _snapshot_service
    if _snapshot_service is None:
        _snapshot_service = StateSnapshotService()
    return _snapshot_service
async def get_complete_state_snapshot(
    user_email: Optional[str] = None,
    include_settings: bool = True,
    include_ai_stats: bool = True,
) -> Dict[str, Any]:
    """
    Convenience function to get complete state snapshot.
    """
    service = get_state_snapshot_service()
    return await service.get_complete_snapshot(
        user_email=user_email,
        include_settings=include_settings,
        include_ai_stats=include_ai_stats,
    )
def get_minimal_state_snapshot(user_email: Optional[str] = None) -> Dict[str, Any]:
    """
    Convenience function to get minimal state snapshot.
    """
    service = get_state_snapshot_service()
    return service.get_minimal_snapshot(user_email=user_email)