"""
Property-Based Tests for Trading Mode Manager Service
Tests correctness properties using Hypothesis library.

**Feature: lifecycle-trading-system**
"""

import pytest
from decimal import Decimal
from hypothesis import given, strategies as st, settings, assume

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.trading_mode_manager import (
    TradingModeManager, 
    AccountMode, 
    MarketType, 
    TradingMode,
    get_trading_mode_manager,
    clear_manager_cache
)
from constants import DEFAULT_SIMULATION_BALANCE


@pytest.fixture(autouse=True)
def cleanup_managers():
    """Clean up manager cache before and after each test"""
    clear_manager_cache()
    yield
    clear_manager_cache()


class TestSimulationBalanceIsolation:
    """
    **Feature: lifecycle-trading-system, Property 5: Simulation Balance Isolation**
    **Validates: Requirements 5.3, 6.5**
    
    For any operation in Simulation Mode, changes to Simulation_Balance 
    SHALL NOT affect Live_Balance, and vice versa.
    """
    
    @given(
        st.decimals(min_value=Decimal("0.01"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.01"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_simulation_balance_change_does_not_affect_live(
        self, 
        initial_live: Decimal, 
        new_simulation: Decimal
    ):
        """
        **Feature: lifecycle-trading-system, Property 5: Simulation Balance Isolation**
        
        Property: Changing simulation balance SHALL NOT affect live balance
        """
        manager = TradingModeManager("test_user_isolation_1")
        
        # Set initial live balance
        manager.set_live_balance(initial_live)
        live_before = manager.live_balance
        
        # Change simulation balance
        manager.set_simulation_balance(new_simulation)
        live_after = manager.live_balance
        
        # Live balance should be unchanged
        assert live_before == live_after, \
            f"Live balance changed from {live_before} to {live_after} when simulation was modified"
    
    @given(
        st.decimals(min_value=Decimal("0.01"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.01"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_live_balance_change_does_not_affect_simulation(
        self, 
        initial_simulation: Decimal, 
        new_live: Decimal
    ):
        """
        **Feature: lifecycle-trading-system, Property 5: Simulation Balance Isolation**
        
        Property: Changing live balance SHALL NOT affect simulation balance
        """
        manager = TradingModeManager("test_user_isolation_2")
        
        # Set initial simulation balance
        manager.set_simulation_balance(initial_simulation)
        simulation_before = manager.simulation_balance
        
        # Change live balance
        manager.set_live_balance(new_live)
        simulation_after = manager.simulation_balance
        
        # Simulation balance should be unchanged
        assert simulation_before == simulation_after, \
            f"Simulation balance changed from {simulation_before} to {simulation_after} when live was modified"
    
    @given(
        st.decimals(min_value=Decimal("0.01"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.01"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_mode_switch_preserves_both_balances(
        self, 
        simulation_balance: Decimal, 
        live_balance: Decimal
    ):
        """
        **Feature: lifecycle-trading-system, Property 5: Simulation Balance Isolation**
        
        Property: Switching account mode SHALL preserve both balances independently
        """
        manager = TradingModeManager("test_user_isolation_3")
        
        # Set both balances
        manager.set_simulation_balance(simulation_balance)
        manager.set_live_balance(live_balance)
        
        # Switch to LIVE mode
        manager.switch_account_mode(AccountMode.LIVE)
        
        # Both balances should be preserved
        assert manager.simulation_balance == simulation_balance, \
            f"Simulation balance changed after switching to LIVE"
        assert manager.live_balance == live_balance, \
            f"Live balance changed after switching to LIVE"
        
        # Switch back to SIMULATION mode
        manager.switch_account_mode(AccountMode.SIMULATION)
        
        # Both balances should still be preserved
        assert manager.simulation_balance == simulation_balance, \
            f"Simulation balance changed after switching back to SIMULATION"
        assert manager.live_balance == live_balance, \
            f"Live balance changed after switching back to SIMULATION"
    
    @given(
        st.lists(
            st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10000"), places=2),
            min_size=1,
            max_size=10
        )
    )
    @settings(max_examples=100)
    def test_multiple_simulation_changes_never_affect_live(self, balance_changes: list):
        """
        **Feature: lifecycle-trading-system, Property 5: Simulation Balance Isolation**
        
        Property: Multiple simulation balance changes SHALL NEVER affect live balance
        """
        manager = TradingModeManager("test_user_isolation_4")
        
        # Set initial live balance
        initial_live = Decimal("5000.00")
        manager.set_live_balance(initial_live)
        
        # Apply multiple simulation balance changes
        for new_balance in balance_changes:
            manager.set_simulation_balance(new_balance)
            
            # After each change, live balance must remain unchanged
            assert manager.live_balance == initial_live, \
                f"Live balance changed to {manager.live_balance} after simulation change to {new_balance}"
    
    @given(
        st.lists(
            st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10000"), places=2),
            min_size=1,
            max_size=10
        )
    )
    @settings(max_examples=100)
    def test_multiple_live_changes_never_affect_simulation(self, balance_changes: list):
        """
        **Feature: lifecycle-trading-system, Property 5: Simulation Balance Isolation**
        
        Property: Multiple live balance changes SHALL NEVER affect simulation balance
        """
        manager = TradingModeManager("test_user_isolation_5")
        
        # Set initial simulation balance
        initial_simulation = Decimal("300.00")
        manager.set_simulation_balance(initial_simulation)
        
        # Apply multiple live balance changes
        for new_balance in balance_changes:
            manager.set_live_balance(new_balance)
            
            # After each change, simulation balance must remain unchanged
            assert manager.simulation_balance == initial_simulation, \
                f"Simulation balance changed to {manager.simulation_balance} after live change to {new_balance}"


class TestDefaultSimulationBalance:
    """
    **Feature: lifecycle-trading-system, Property 6: Default Simulation Balance**
    **Validates: Requirements 5.1, 5.4**
    
    For any new simulation session or reset, the initial balance 
    SHALL be exactly 300 USDT unless explicitly specified otherwise.
    """
    
    def test_new_manager_has_default_balance(self):
        """
        **Feature: lifecycle-trading-system, Property 6: Default Simulation Balance**
        
        Property: New TradingModeManager should have exactly 300 USDT simulation balance
        """
        manager = TradingModeManager("test_user_default_1")
        
        expected = Decimal(str(DEFAULT_SIMULATION_BALANCE))
        assert manager.simulation_balance == expected, \
            f"Default simulation balance should be {expected}, got {manager.simulation_balance}"
    
    def test_reset_without_amount_uses_default(self):
        """
        **Feature: lifecycle-trading-system, Property 6: Default Simulation Balance**
        
        Property: Reset without specifying amount should use exactly 300 USDT
        """
        manager = TradingModeManager("test_user_default_2")
        
        # Change balance first
        manager.set_simulation_balance(Decimal("1000.00"))
        
        # Reset without specifying amount
        result = manager.reset_simulation()
        
        expected = Decimal(str(DEFAULT_SIMULATION_BALANCE))
        assert manager.simulation_balance == expected, \
            f"Reset should restore to {expected}, got {manager.simulation_balance}"
        assert result["success"] is True
    
    @given(st.decimals(min_value=Decimal("0.01"), max_value=Decimal("1000000"), places=2))
    @settings(max_examples=100)
    def test_reset_with_amount_uses_specified(self, specified_amount: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 6: Default Simulation Balance**
        
        Property: Reset with specified amount should use that amount
        """
        manager = TradingModeManager("test_user_default_3")
        
        # Reset with specified amount
        result = manager.reset_simulation(specified_amount)
        
        assert manager.simulation_balance == specified_amount, \
            f"Reset should use specified {specified_amount}, got {manager.simulation_balance}"
        assert result["success"] is True
    
    @given(st.integers(min_value=1, max_value=20))
    @settings(max_examples=50)
    def test_factory_creates_managers_with_default_balance(self, num_users: int):
        """
        **Feature: lifecycle-trading-system, Property 6: Default Simulation Balance**
        
        Property: Factory should create all new managers with default 300 USDT balance
        """
        expected = Decimal(str(DEFAULT_SIMULATION_BALANCE))
        
        for i in range(num_users):
            manager = get_trading_mode_manager(f"test_factory_user_{i}")
            assert manager.simulation_balance == expected, \
                f"User {i} should have default balance {expected}, got {manager.simulation_balance}"
    
    def test_default_balance_constant_is_300(self):
        """
        **Feature: lifecycle-trading-system, Property 6: Default Simulation Balance**
        
        Property: DEFAULT_SIMULATION_BALANCE constant should be exactly 300
        """
        assert DEFAULT_SIMULATION_BALANCE == 300, \
            f"DEFAULT_SIMULATION_BALANCE should be 300, got {DEFAULT_SIMULATION_BALANCE}"


class TestAccountModeSwitching:
    """
    Additional tests for account mode switching behavior.
    """
    
    @given(st.sampled_from([AccountMode.SIMULATION, AccountMode.LIVE]))
    @settings(max_examples=50)
    def test_switch_returns_correct_active_balance(self, target_mode: AccountMode):
        """
        Property: After switching mode, active balance should match the mode's balance
        """
        manager = TradingModeManager("test_user_switch_1")
        
        # Set different balances
        sim_balance = Decimal("300.00")
        live_balance = Decimal("1000.00")
        manager.set_simulation_balance(sim_balance)
        manager.set_live_balance(live_balance)
        
        # Switch to target mode
        result = manager.switch_account_mode(target_mode)
        
        expected_balance = sim_balance if target_mode == AccountMode.SIMULATION else live_balance
        assert manager.get_active_balance() == expected_balance, \
            f"Active balance should be {expected_balance} in {target_mode.value} mode"
        assert result["success"] is True
    
    def test_live_mode_shows_warning(self):
        """
        Property: Switching to LIVE mode should include a warning
        """
        manager = TradingModeManager("test_user_switch_2")
        
        result = manager.switch_account_mode(AccountMode.LIVE)
        
        assert result["warning"] is not None, \
            "LIVE mode should include a warning"
        assert "GERÇEK" in result["warning"] or "⚠️" in result["warning"], \
            f"Warning should mention real account: {result['warning']}"
    
    def test_simulation_mode_no_warning(self):
        """
        Property: Switching to SIMULATION mode should not include a warning
        """
        manager = TradingModeManager("test_user_switch_3")
        
        # First switch to LIVE
        manager.switch_account_mode(AccountMode.LIVE)
        
        # Then switch back to SIMULATION
        result = manager.switch_account_mode(AccountMode.SIMULATION)
        
        assert result["warning"] is None, \
            "SIMULATION mode should not include a warning"


class TestMarketTypeSwitching:
    """
    Tests for market type switching behavior.
    """
    
    @given(st.sampled_from([MarketType.SPOT, MarketType.FUTURES]))
    @settings(max_examples=50)
    def test_market_type_switch_succeeds(self, target_type: MarketType):
        """
        Property: Market type switching should always succeed
        """
        manager = TradingModeManager("test_user_market_1")
        
        result = manager.switch_market_type(target_type)
        
        assert result["success"] is True
        assert manager.market_type == target_type
        assert result["market_type"] == target_type.value


class TestTradingModeSwitching:
    """
    Tests for trading mode switching behavior.
    """
    
    @given(st.sampled_from([TradingMode.AUTO, TradingMode.MANUAL]))
    @settings(max_examples=50)
    def test_trading_mode_switch_succeeds(self, target_mode: TradingMode):
        """
        Property: Trading mode switching should always succeed
        """
        manager = TradingModeManager("test_user_trading_1")
        
        result = manager.switch_trading_mode(target_mode)
        
        assert result["success"] is True
        assert manager.trading_mode == target_mode
        assert result["trading_mode"] == target_mode.value


class TestStateConsistency:
    """
    Tests for state consistency and persistence.
    """
    
    @given(
        st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10000"), places=2),
        st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10000"), places=2),
        st.sampled_from([AccountMode.SIMULATION, AccountMode.LIVE]),
        st.sampled_from([MarketType.SPOT, MarketType.FUTURES]),
        st.sampled_from([TradingMode.AUTO, TradingMode.MANUAL])
    )
    @settings(max_examples=50)
    def test_get_state_returns_consistent_data(
        self,
        sim_balance: Decimal,
        live_balance: Decimal,
        account_mode: AccountMode,
        market_type: MarketType,
        trading_mode: TradingMode
    ):
        """
        Property: get_state() should return data consistent with individual properties
        """
        manager = TradingModeManager("test_user_state_1")
        
        # Set all values
        manager.set_simulation_balance(sim_balance)
        manager.set_live_balance(live_balance)
        manager.switch_account_mode(account_mode)
        manager.switch_market_type(market_type)
        manager.switch_trading_mode(trading_mode)
        
        # Get state
        state = manager.get_state()
        
        # Verify consistency
        assert Decimal(str(state["simulation_balance"])) == sim_balance
        assert Decimal(str(state["live_balance"])) == live_balance
        assert state["account_mode"] == account_mode.value
        assert state["market_type"] == market_type.value
        assert state["trading_mode"] == trading_mode.value
        assert state["is_live_mode"] == (account_mode == AccountMode.LIVE)
        assert state["is_futures"] == (market_type == MarketType.FUTURES)
        assert state["is_auto_trading"] == (trading_mode == TradingMode.AUTO)
