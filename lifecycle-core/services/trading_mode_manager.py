"""
Trading Mode Manager Service
Manages trading modes and account states with complete isolation between simulation and live balances.

Requirements:
- 5.1: Simulation Mode uses Simulation_Balance (default 300 USDT)
- 5.3: Simulation_Balance completely separate from Live_Balance
- 6.1: Live Mode connects to Binance API and uses real account balance
- 6.5: Switching from Live to Simulation preserves live positions
"""

import os
import json
import logging
from enum import Enum
from typing import Dict, Optional
from decimal import Decimal
from datetime import datetime

from constants import DEFAULT_SIMULATION_BALANCE

logger = logging.getLogger("trading-mode-manager")

# State persistence directory
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)


class AccountMode(str, Enum):
    """Account mode - determines which balance is used"""
    SIMULATION = "SIMULATION"
    LIVE = "LIVE"


class MarketType(str, Enum):
    """Market type - spot or futures trading"""
    SPOT = "SPOT"
    FUTURES = "FUTURES"


class TradingMode(str, Enum):
    """Trading mode - automatic bot or manual trading"""
    AUTO = "AUTO"
    MANUAL = "MANUAL"


class TradingModeManager:
    """
    Manages trading modes and account states.
    Keeps simulation and live balances completely separate.
    
    Key Features:
    - AccountMode (SIMULATION/LIVE) switching
    - MarketType (SPOT/FUTURES) switching
    - TradingMode (AUTO/MANUAL) switching
    - Complete isolation between simulation and live balances
    
    Properties:
    - Property 5: Simulation Balance Isolation - changes to Simulation_Balance 
      SHALL NOT affect Live_Balance, and vice versa
    - Property 6: Default Simulation Balance - initial balance SHALL be exactly 
      300 USDT unless explicitly specified otherwise
    """
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self._account_mode = AccountMode.SIMULATION
        self._market_type = MarketType.SPOT
        self._trading_mode = TradingMode.AUTO
        
        # Separate balances - NEVER mix these (Requirement 5.3, 6.5)
        self._simulation_balance = Decimal(str(DEFAULT_SIMULATION_BALANCE))  # 300 USDT default
        self._live_balance = Decimal("0")
        
        # Track when modes were last changed
        self._last_mode_change = datetime.utcnow()
        
        # Load persisted state
        self._load_state()
    
    @property
    def state_file(self) -> str:
        """Get state file path for this user"""
        safe_id = self.user_id.replace("@", "_").replace(".", "_")
        return os.path.join(DATA_DIR, f"trading_mode_state_{safe_id}.json")
    
    @property
    def account_mode(self) -> AccountMode:
        """Current account mode (SIMULATION or LIVE)"""
        return self._account_mode
    
    @property
    def market_type(self) -> MarketType:
        """Current market type (SPOT or FUTURES)"""
        return self._market_type
    
    @property
    def trading_mode(self) -> TradingMode:
        """Current trading mode (AUTO or MANUAL)"""
        return self._trading_mode
    
    @property
    def simulation_balance(self) -> Decimal:
        """Simulation balance - isolated from live balance"""
        return self._simulation_balance
    
    @property
    def live_balance(self) -> Decimal:
        """Live balance - isolated from simulation balance"""
        return self._live_balance
    
    def get_active_balance(self) -> Decimal:
        """
        Get balance based on current account mode.
        Returns simulation balance in SIMULATION mode, live balance in LIVE mode.
        """
        if self._account_mode == AccountMode.SIMULATION:
            return self._simulation_balance
        return self._live_balance
    
    def set_simulation_balance(self, amount: Decimal) -> Dict:
        """
        Update simulation balance (does not affect live balance).
        Requirement 5.2: User can change simulation balance immediately.
        
        Property 5: This operation SHALL NOT affect Live_Balance.
        """
        if amount < Decimal("0"):
            return {
                "success": False,
                "error": "Bakiye negatif olamaz"
            }
        
        old_balance = self._simulation_balance
        self._simulation_balance = amount
        self._save_state()
        
        logger.info(f"Simulation balance updated for {self.user_id}: {old_balance} -> {amount}")
        
        return {
            "success": True,
            "simulation_balance": float(self._simulation_balance),
            "live_balance": float(self._live_balance),  # Unchanged - Property 5
            "account_mode": self._account_mode.value
        }
    
    def set_live_balance(self, amount: Decimal) -> Dict:
        """
        Update live balance (does not affect simulation balance).
        Typically called when syncing with exchange.
        
        Property 5: This operation SHALL NOT affect Simulation_Balance.
        """
        if amount < Decimal("0"):
            return {
                "success": False,
                "error": "Bakiye negatif olamaz"
            }
        
        old_balance = self._live_balance
        self._live_balance = amount
        self._save_state()
        
        logger.info(f"Live balance updated for {self.user_id}: {old_balance} -> {amount}")
        
        return {
            "success": True,
            "simulation_balance": float(self._simulation_balance),  # Unchanged - Property 5
            "live_balance": float(self._live_balance),
            "account_mode": self._account_mode.value
        }
    
    def switch_account_mode(self, mode: AccountMode) -> Dict:
        """
        Switch between simulation and live mode.
        Requirement 6.5: Switching preserves both balances separately.
        
        Args:
            mode: Target AccountMode (SIMULATION or LIVE)
            
        Returns:
            Dict with mode info and appropriate warnings
        """
        old_mode = self._account_mode
        self._account_mode = mode
        self._last_mode_change = datetime.utcnow()
        self._save_state()
        
        logger.info(f"Account mode switched for {self.user_id}: {old_mode.value} -> {mode.value}")
        
        # Audit logging for mode switch (Requirements: 14.5)
        try:
            from services.financial_safety import financial_safety_service
            import asyncio
            
            async def log_mode_switch():
                await financial_safety_service.log_mode_switch(
                    user_id=0,  # Will be resolved from user_id string
                    previous_mode=old_mode.value,
                    new_mode=mode.value,
                    mode_type="ACCOUNT_MODE"
                )
            
            try:
                loop = asyncio.get_running_loop()
                asyncio.create_task(log_mode_switch())
            except RuntimeError:
                pass  # No event loop, skip audit logging
        except Exception as audit_error:
            logger.warning(f"Audit logging failed: {audit_error}")
        
        result = {
            "success": True,
            "account_mode": mode.value,
            "previous_mode": old_mode.value,
            "balance": float(self.get_active_balance()),
            "simulation_balance": float(self._simulation_balance),
            "live_balance": float(self._live_balance),
            "warning": None
        }
        
        # Add warning for live mode (Requirement 6.2)
        if mode == AccountMode.LIVE:
            result["warning"] = "⚠️ GERÇEK HESAP AKTİF! Gerçek fonlarınız kullanılıyor."
        
        return result
    
    def switch_market_type(self, market_type: MarketType) -> Dict:
        """
        Switch between spot and futures market.
        
        Args:
            market_type: Target MarketType (SPOT or FUTURES)
            
        Returns:
            Dict with market type info
        """
        old_type = self._market_type
        self._market_type = market_type
        self._save_state()
        
        logger.info(f"Market type switched for {self.user_id}: {old_type.value} -> {market_type.value}")
        
        # Audit logging for market type switch (Requirements: 14.5)
        try:
            from services.financial_safety import financial_safety_service
            import asyncio
            
            async def log_mode_switch():
                await financial_safety_service.log_mode_switch(
                    user_id=0,
                    previous_mode=old_type.value,
                    new_mode=market_type.value,
                    mode_type="MARKET_TYPE"
                )
            
            try:
                loop = asyncio.get_running_loop()
                asyncio.create_task(log_mode_switch())
            except RuntimeError:
                pass
        except Exception as audit_error:
            logger.warning(f"Audit logging failed: {audit_error}")
        
        return {
            "success": True,
            "market_type": market_type.value,
            "previous_type": old_type.value,
            "account_mode": self._account_mode.value
        }
    
    def switch_trading_mode(self, trading_mode: TradingMode) -> Dict:
        """
        Switch between auto and manual trading mode.
        
        Args:
            trading_mode: Target TradingMode (AUTO or MANUAL)
            
        Returns:
            Dict with trading mode info
        """
        old_mode = self._trading_mode
        self._trading_mode = trading_mode
        self._save_state()
        
        logger.info(f"Trading mode switched for {self.user_id}: {old_mode.value} -> {trading_mode.value}")
        
        # Audit logging for trading mode switch (Requirements: 14.5)
        try:
            from services.financial_safety import financial_safety_service
            import asyncio
            
            async def log_mode_switch():
                await financial_safety_service.log_mode_switch(
                    user_id=0,
                    previous_mode=old_mode.value,
                    new_mode=trading_mode.value,
                    mode_type="TRADING_MODE"
                )
            
            try:
                loop = asyncio.get_running_loop()
                asyncio.create_task(log_mode_switch())
            except RuntimeError:
                pass
        except Exception as audit_error:
            logger.warning(f"Audit logging failed: {audit_error}")
        
        return {
            "success": True,
            "trading_mode": trading_mode.value,
            "previous_mode": old_mode.value,
            "account_mode": self._account_mode.value
        }
    
    def reset_simulation(self, new_balance: Optional[Decimal] = None) -> Dict:
        """
        Reset simulation to default state.
        Requirement 5.4: Reset clears positions/orders and resets balance to default or specified value.
        
        Property 6: If new_balance is None, balance SHALL be exactly 300 USDT.
        Property 5: This SHALL NOT affect Live_Balance.
        
        Args:
            new_balance: Optional new balance, defaults to DEFAULT_SIMULATION_BALANCE (300 USDT)
            
        Returns:
            Dict with reset confirmation
        """
        if new_balance is None:
            new_balance = Decimal(str(DEFAULT_SIMULATION_BALANCE))
        
        old_balance = self._simulation_balance
        self._simulation_balance = new_balance
        self._save_state()
        
        logger.info(f"Simulation reset for {self.user_id}: {old_balance} -> {new_balance}")
        
        return {
            "success": True,
            "simulation_balance": float(self._simulation_balance),
            "live_balance": float(self._live_balance),  # Unchanged - Property 5
            "default_balance": float(DEFAULT_SIMULATION_BALANCE),
            "message": f"Simülasyon sıfırlandı. Yeni bakiye: {new_balance} USDT"
        }
    
    def get_state(self) -> Dict:
        """
        Get complete trading mode state.
        
        Returns:
            Dict with all mode and balance information
        """
        return {
            "user_id": self.user_id,
            "account_mode": self._account_mode.value,
            "market_type": self._market_type.value,
            "trading_mode": self._trading_mode.value,
            "simulation_balance": float(self._simulation_balance),
            "live_balance": float(self._live_balance),
            "active_balance": float(self.get_active_balance()),
            "is_live_mode": self._account_mode == AccountMode.LIVE,
            "is_futures": self._market_type == MarketType.FUTURES,
            "is_auto_trading": self._trading_mode == TradingMode.AUTO,
            "last_mode_change": self._last_mode_change.isoformat()
        }
    
    def _save_state(self):
        """Persist state to file"""
        try:
            state = {
                "account_mode": self._account_mode.value,
                "market_type": self._market_type.value,
                "trading_mode": self._trading_mode.value,
                "simulation_balance": str(self._simulation_balance),
                "live_balance": str(self._live_balance),
                "last_mode_change": self._last_mode_change.isoformat()
            }
            with open(self.state_file, 'w') as f:
                json.dump(state, f)
            logger.debug(f"Saved trading mode state for {self.user_id}")
        except Exception as e:
            logger.error(f"Failed to save trading mode state for {self.user_id}: {e}")
    
    def _load_state(self):
        """Load persisted state from file"""
        try:
            if not os.path.exists(self.state_file):
                logger.debug(f"No saved state for {self.user_id}, using defaults")
                return
            
            with open(self.state_file, 'r') as f:
                state = json.load(f)
            
            self._account_mode = AccountMode(state.get("account_mode", "SIMULATION"))
            self._market_type = MarketType(state.get("market_type", "SPOT"))
            self._trading_mode = TradingMode(state.get("trading_mode", "AUTO"))
            self._simulation_balance = Decimal(state.get("simulation_balance", str(DEFAULT_SIMULATION_BALANCE)))
            self._live_balance = Decimal(state.get("live_balance", "0"))
            
            if state.get("last_mode_change"):
                self._last_mode_change = datetime.fromisoformat(state["last_mode_change"])
            
            logger.info(f"Loaded trading mode state for {self.user_id}: mode={self._account_mode.value}")
        except Exception as e:
            logger.error(f"Failed to load trading mode state for {self.user_id}: {e}")


# -----------------------------------------------------------------------------
# MULTI-TENANT MANAGER FACTORY
# -----------------------------------------------------------------------------
_managers: Dict[str, TradingModeManager] = {}


def get_trading_mode_manager(user_id: str) -> TradingModeManager:
    """
    Factory method to get or create a TradingModeManager for a specific user.
    
    Args:
        user_id: User identifier (typically email)
        
    Returns:
        TradingModeManager instance for the user
    """
    if user_id not in _managers:
        _managers[user_id] = TradingModeManager(user_id)
    return _managers[user_id]


def clear_manager_cache(user_id: Optional[str] = None):
    """
    Clear cached managers (useful for testing).
    
    Args:
        user_id: Specific user to clear, or None to clear all
    """
    global _managers
    if user_id:
        _managers.pop(user_id, None)
    else:
        _managers.clear()
