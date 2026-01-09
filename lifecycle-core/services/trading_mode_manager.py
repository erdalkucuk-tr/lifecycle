from decimal import Decimal
from enum import Enum
"""
Trading Mode Manager Service
Lifecycle Sovereign OS - LIVE ONLY
No paper trading. Real money. Real consequences.
"""
import os
import json
import logging
from typing import Dict, Optional
from datetime import timezone, datetime
logger = logging.getLogger("trading-mode-manager")
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)
class MarketType(str, Enum):
    """Market type - spot, futures or hybrid trading"""
    _SPOT = "SPOT"
    _FUTURES = "FUTURES"
    _HYBRID = "HYBRID"
class TradingModeManager:
    """
    Manages market type and balance for LIVE trading only.
    No paper trading support - Sovereign OS operates exclusively with real funds.
    """
    def __init__(self, user_id: str):
        self.user_id = str(user_id)
        self._market_type = MarketType._HYBRID
        self._live_balance = Decimal("0")
        self._last_update = datetime.now(timezone.utc)
        self._load_state()
    @property
    def state_file(self) -> str:
        """Automated docstring for state_file."""
        safe_id = self.user_id.replace("@", "_").replace(".", "_")
        return os.path.join(DATA_DIR, f"trading_state_{safe_id}.json")
    @property
    def market_type(self) -> MarketType:
        """Automated docstring for market_type."""
        return self._market_type
    @property
    def live_balance(self) -> Decimal:
        """Automated docstring for live_balance."""
        return self._live_balance
    @property
    def is_live(self) -> bool:
        """Always True - Sovereign OS is LIVE only"""
        return True
    def get_active_balance(self) -> Decimal:
        """Automated docstring for get_active_balance."""
        return self._live_balance
    def set_live_balance(self, amount: Decimal) -> Dict:
        """Automated docstring for set_live_balance."""
        if amount < Decimal("0"):
            return {"success": False, "error": "Balance cannot be negative"}
        old_balance = self._live_balance
        self._live_balance = amount
        self._save_state()
        logger.info(
            f"Balance updated for {self.user_id}: {old_balance} -> {amount}"
        )  # nosec B608
        return {
            "success": True,
            "balance": Decimal(str(self._live_balance)),
            "mode": "LIVE",
        }
    def switch_market_type(self, market_type: MarketType) -> Dict:
        """Automated docstring for switch_market_type."""
        old_type = self._market_type
        self._market_type = market_type
        self._save_state()
        logger.info(
            f"Market type switched for {self.user_id}: {old_type.value} -> {market_type.value}"
        )
        return {
            "success": True,
            "market_type": market_type.value,
            "previous_type": old_type.value,
        }
    def get_state(self) -> Dict:
        """Automated docstring for get_state."""
        return {
            "user_id": self.user_id,
            "mode": "LIVE",
            "market_type": self._market_type.value,
            "balance": Decimal(str(self._live_balance)),
            "is_live": True,
            "is_futures": self._market_type in (MarketType.FUTURES, MarketType.HYBRID),
            "last_update": self._last_update.isoformat(),
        }
    def _save_state(self):
        try:
            state = {
                "market_type": self._market_type.value,
                "balance": str(self._live_balance),
                "last_update": datetime.now(timezone.utc).isoformat(),
            }
            with open(self.state_file, "w") as f:
                json.dump(state, f)
        except Exception as e:
            logger.error(f"Failed to save state for {self.user_id}: {e}")
    def _load_state(self):
        try:
            if not os.path.exists(self.state_file):
                return
            with open(self.state_file, "r") as f:
                state = json.load(f)
            self._market_type = MarketType(state.get("market_type", "HYBRID"))
            self._live_balance = Decimal(state.get("balance", "0"))
            if state.get("last_update"):
                self._last_update = datetime.fromisoformat(state["last_update"])
        except Exception as e:
            logger.error(f"Failed to load state for {self.user_id}: {e}")
_managers: Dict[str, TradingModeManager] = {}
def get_trading_mode_manager(user_id: str) -> TradingModeManager:
    """Automated docstring for get_trading_mode_manager."""
    if user_id not in _managers:
        _managers[user_id] = TradingModeManager(user_id)
    return _managers[user_id]
def clear_manager_cache(user_id: Optional[str] = None):
    """Automated docstring for clear_manager_cache."""
    # _managers is used from module scope
    if user_id:
        _managers.pop(user_id, None)
    else:
        _managers.clear()
