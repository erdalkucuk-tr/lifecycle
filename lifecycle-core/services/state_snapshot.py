"""
State Snapshot Service - Complete Trading State for WebSocket Reconnection
Requirements: 11.5

This module provides complete state snapshots for WebSocket reconnection,
ensuring clients can synchronize all trading data after reconnection.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, Optional, List
import logging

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
        include_ai_stats: bool = True
    ) -> Dict[str, Any]:
        """
        Get a complete state snapshot for a user.
        
        Args:
            user_email: User email for user-specific state
            include_settings: Whether to include bot settings
            include_ai_stats: Whether to include AI analysis stats
        
        Returns:
            Complete state snapshot dictionary
        
        Requirements: 11.5
        """
        from services.paper_trading import get_paper_engine
        from services.trading_mode_manager import get_trading_mode_manager
        from services.balance_manager import BalanceManager
        from routers.paper_trading import get_current_mode, is_bot_running
        
        snapshot = {
            "timestamp": datetime.utcnow().isoformat(),
            "version": "2.0"  # Snapshot format version
        }
        
        # 1. Paper Trading Engine State
        engine = get_paper_engine(user_email)
        
        # Balance with reserve/usable breakdown
        balance_manager = BalanceManager(engine.balance)
        
        snapshot["balance"] = {
            "total": float(engine.balance),
            "equity": float(engine.equity),
            "reserved": float(balance_manager.reserved_balance),
            "usable": float(balance_manager.usable_balance),
            "initial": float(engine.initial_balance)
        }
        
        # Positions
        positions = engine.get_positions()
        snapshot["positions"] = positions
        snapshot["positionsCount"] = len(positions)
        snapshot["maxPositions"] = 10
        
        # Orders
        orders = [o.to_dict() for o in engine.orders]
        snapshot["orders"] = orders
        
        # Trade History
        trades = engine.get_trade_history()
        snapshot["tradeHistory"] = trades
        
        # 2. Bot Status
        snapshot["botRunning"] = is_bot_running(user_email)
        
        # 3. Trading Mode Manager State
        mode_manager = get_trading_mode_manager(user_email)
        mode_state = mode_manager.get_state()
        
        snapshot["accountMode"] = mode_state["account_mode"]
        snapshot["marketType"] = mode_state["market_type"]
        snapshot["tradingMode"] = mode_state["trading_mode"]
        snapshot["simulationBalance"] = mode_state["simulation_balance"]
        snapshot["liveBalance"] = mode_state["live_balance"]
        snapshot["isLiveMode"] = mode_state["is_live_mode"]
        
        # Legacy trading mode for backward compatibility
        snapshot["legacyTradingMode"] = get_current_mode(user_email)
        
        # 4. AI Stats (optional)
        if include_ai_stats:
            try:
                import services.scheduler as scheduler_service
                snapshot["aiStats"] = getattr(scheduler_service, "LAST_ANALYSIS_STATS", {})
            except Exception as e:
                logger.warning(f"Failed to get AI stats: {e}")
                snapshot["aiStats"] = {}
        
        # 5. Bot Settings (optional)
        if include_settings:
            try:
                from services.config_service import ConfigService
                from database import get_db_context
                
                async with get_db_context() as db:
                    settings = await ConfigService.get_all_settings(db)
                    snapshot["botSettings"] = settings
            except Exception as e:
                logger.warning(f"Failed to get settings: {e}")
                snapshot["botSettings"] = {}
        
        return snapshot
    
    def get_minimal_snapshot(self, user_email: Optional[str] = None) -> Dict[str, Any]:
        """
        Get a minimal state snapshot (synchronous, no DB calls).
        
        Useful for quick state checks without async overhead.
        
        Args:
            user_email: User email for user-specific state
        
        Returns:
            Minimal state snapshot dictionary
        """
        from services.paper_trading import get_paper_engine
        from services.trading_mode_manager import get_trading_mode_manager
        from services.balance_manager import BalanceManager
        from routers.paper_trading import is_bot_running
        
        engine = get_paper_engine(user_email)
        balance_manager = BalanceManager(engine.balance)
        mode_manager = get_trading_mode_manager(user_email)
        mode_state = mode_manager.get_state()
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "balance": float(engine.balance),
            "equity": float(engine.equity),
            "reserved": float(balance_manager.reserved_balance),
            "usable": float(balance_manager.usable_balance),
            "positionsCount": len(engine.positions),
            "ordersCount": len(engine.orders),
            "botRunning": is_bot_running(user_email),
            "accountMode": mode_state["account_mode"],
            "marketType": mode_state["market_type"],
            "tradingMode": mode_state["trading_mode"]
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
    include_ai_stats: bool = True
) -> Dict[str, Any]:
    """
    Convenience function to get complete state snapshot.
    
    Requirements: 11.5
    """
    service = get_state_snapshot_service()
    return await service.get_complete_snapshot(
        user_email=user_email,
        include_settings=include_settings,
        include_ai_stats=include_ai_stats
    )


def get_minimal_state_snapshot(user_email: Optional[str] = None) -> Dict[str, Any]:
    """
    Convenience function to get minimal state snapshot.
    """
    service = get_state_snapshot_service()
    return service.get_minimal_snapshot(user_email=user_email)
