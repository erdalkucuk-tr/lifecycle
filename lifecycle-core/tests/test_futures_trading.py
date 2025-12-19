"""
Property-Based Tests for Futures Trading Service
Tests correctness properties using Hypothesis library.

**Feature: lifecycle-trading-system**
"""

import pytest
from decimal import Decimal
from hypothesis import given, strategies as st, settings, assume

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.futures_trading import FuturesCalculator, FuturesPositionManager, get_futures_position_manager
from models import OrderSide


class TestFuturesLeverageApplication:
    """
    **Feature: lifecycle-trading-system, Property 14: Futures Leverage Application**
    **Validates: Requirements 3.3, 4.1**
    
    For any futures position, the specified leverage SHALL be applied to margin calculation,
    and liquidation price SHALL be calculated based on entry price and leverage.
    """
    
    @given(
        entry_price=st.decimals(min_value=Decimal("0.01"), max_value=Decimal("100000"), places=6),
        leverage=st.integers(min_value=1, max_value=125)
    )
    @settings(max_examples=100)
    def test_long_liquidation_price_below_entry(self, entry_price: Decimal, leverage: int):
        """
        **Feature: lifecycle-trading-system, Property 14: Futures Leverage Application**
        
        Property: For LONG positions, liquidation price should always be below entry price
        """
        liquidation_price = FuturesCalculator.calculate_liquidation_price(
            entry_price, leverage, OrderSide.BUY
        )
        
        assert liquidation_price < entry_price, \
            f"LONG liquidation price ({liquidation_price}) should be below entry ({entry_price})"
    
    @given(
        entry_price=st.decimals(min_value=Decimal("0.01"), max_value=Decimal("100000"), places=6),
        leverage=st.integers(min_value=1, max_value=125)
    )
    @settings(max_examples=100)
    def test_short_liquidation_price_above_entry(self, entry_price: Decimal, leverage: int):
        """
        **Feature: lifecycle-trading-system, Property 14: Futures Leverage Application**
        
        Property: For SHORT positions, liquidation price should always be above entry price
        """
        liquidation_price = FuturesCalculator.calculate_liquidation_price(
            entry_price, leverage, OrderSide.SELL
        )
        
        assert liquidation_price > entry_price, \
            f"SHORT liquidation price ({liquidation_price}) should be above entry ({entry_price})"
    
    @given(
        entry_price=st.decimals(min_value=Decimal("1"), max_value=Decimal("100000"), places=6),
        leverage1=st.integers(min_value=1, max_value=50),
        leverage2=st.integers(min_value=51, max_value=125)
    )
    @settings(max_examples=100)
    def test_higher_leverage_closer_liquidation_long(self, entry_price: Decimal, leverage1: int, leverage2: int):
        """
        **Feature: lifecycle-trading-system, Property 14: Futures Leverage Application**
        
        Property: Higher leverage should result in liquidation price closer to entry for LONG
        """
        liq_low_lev = FuturesCalculator.calculate_liquidation_price(
            entry_price, leverage1, OrderSide.BUY
        )
        liq_high_lev = FuturesCalculator.calculate_liquidation_price(
            entry_price, leverage2, OrderSide.BUY
        )
        
        # Higher leverage = closer liquidation to entry (smaller distance)
        distance_low = entry_price - liq_low_lev
        distance_high = entry_price - liq_high_lev
        
        assert distance_high < distance_low, \
            f"Higher leverage ({leverage2}) should have closer liquidation. " \
            f"Low lev distance: {distance_low}, High lev distance: {distance_high}"
    
    @given(
        entry_price=st.decimals(min_value=Decimal("1"), max_value=Decimal("100000"), places=6),
        leverage1=st.integers(min_value=1, max_value=50),
        leverage2=st.integers(min_value=51, max_value=125)
    )
    @settings(max_examples=100)
    def test_higher_leverage_closer_liquidation_short(self, entry_price: Decimal, leverage1: int, leverage2: int):
        """
        **Feature: lifecycle-trading-system, Property 14: Futures Leverage Application**
        
        Property: Higher leverage should result in liquidation price closer to entry for SHORT
        """
        liq_low_lev = FuturesCalculator.calculate_liquidation_price(
            entry_price, leverage1, OrderSide.SELL
        )
        liq_high_lev = FuturesCalculator.calculate_liquidation_price(
            entry_price, leverage2, OrderSide.SELL
        )
        
        # Higher leverage = closer liquidation to entry (smaller distance)
        distance_low = liq_low_lev - entry_price
        distance_high = liq_high_lev - entry_price
        
        assert distance_high < distance_low, \
            f"Higher leverage ({leverage2}) should have closer liquidation. " \
            f"Low lev distance: {distance_low}, High lev distance: {distance_high}"
    
    @given(
        quantity=st.decimals(min_value=Decimal("0.001"), max_value=Decimal("1000"), places=6),
        entry_price=st.decimals(min_value=Decimal("1"), max_value=Decimal("100000"), places=6),
        leverage=st.integers(min_value=1, max_value=125)
    )
    @settings(max_examples=100)
    def test_margin_calculation_with_leverage(self, quantity: Decimal, entry_price: Decimal, leverage: int):
        """
        **Feature: lifecycle-trading-system, Property 14: Futures Leverage Application**
        
        Property: Margin = (Quantity * Entry Price) / Leverage
        """
        margin = FuturesCalculator.calculate_margin(quantity, entry_price, leverage)
        
        expected_margin = (quantity * entry_price) / Decimal(str(leverage))
        
        # Allow for small rounding differences
        difference = abs(margin - expected_margin)
        max_error = Decimal("0.000000000000000002")  # 2 units in 18th decimal
        
        assert difference <= max_error, \
            f"Margin ({margin}) should equal (qty * price) / leverage = {expected_margin}"
    
    @given(
        quantity=st.decimals(min_value=Decimal("0.001"), max_value=Decimal("1000"), places=6),
        entry_price=st.decimals(min_value=Decimal("1"), max_value=Decimal("100000"), places=6),
        leverage1=st.integers(min_value=1, max_value=50),
        leverage2=st.integers(min_value=51, max_value=125)
    )
    @settings(max_examples=100)
    def test_higher_leverage_lower_margin(self, quantity: Decimal, entry_price: Decimal, leverage1: int, leverage2: int):
        """
        **Feature: lifecycle-trading-system, Property 14: Futures Leverage Application**
        
        Property: Higher leverage should require less margin for the same position size
        """
        margin_low_lev = FuturesCalculator.calculate_margin(quantity, entry_price, leverage1)
        margin_high_lev = FuturesCalculator.calculate_margin(quantity, entry_price, leverage2)
        
        assert margin_high_lev < margin_low_lev, \
            f"Higher leverage ({leverage2}) should require less margin. " \
            f"Low lev margin: {margin_low_lev}, High lev margin: {margin_high_lev}"
    
    @given(
        entry_price=st.decimals(min_value=Decimal("1"), max_value=Decimal("100000"), places=6),
        leverage=st.integers(min_value=1, max_value=125)
    )
    @settings(max_examples=100)
    def test_liquidation_price_positive(self, entry_price: Decimal, leverage: int):
        """
        **Feature: lifecycle-trading-system, Property 14: Futures Leverage Application**
        
        Property: Liquidation price should always be positive
        """
        liq_long = FuturesCalculator.calculate_liquidation_price(
            entry_price, leverage, OrderSide.BUY
        )
        liq_short = FuturesCalculator.calculate_liquidation_price(
            entry_price, leverage, OrderSide.SELL
        )
        
        assert liq_long > Decimal("0"), \
            f"LONG liquidation price should be positive, got {liq_long}"
        assert liq_short > Decimal("0"), \
            f"SHORT liquidation price should be positive, got {liq_short}"


class TestFuturesPnLCalculation:
    """
    Additional property tests for futures PnL calculations.
    """
    
    @given(
        quantity=st.decimals(min_value=Decimal("0.001"), max_value=Decimal("1000"), places=6),
        entry_price=st.decimals(min_value=Decimal("1"), max_value=Decimal("100000"), places=6),
        price_change_pct=st.decimals(min_value=Decimal("-50"), max_value=Decimal("50"), places=2)
    )
    @settings(max_examples=100)
    def test_long_pnl_positive_when_price_increases(self, quantity: Decimal, entry_price: Decimal, price_change_pct: Decimal):
        """
        Property: LONG position PnL should be positive when price increases
        """
        # Skip if price change is zero
        assume(price_change_pct != Decimal("0"))
        
        current_price = entry_price * (Decimal("1") + price_change_pct / Decimal("100"))
        
        # Ensure current price is positive
        assume(current_price > Decimal("0"))
        
        pnl = FuturesCalculator.calculate_unrealized_pnl(
            quantity, entry_price, current_price, OrderSide.BUY
        )
        
        if price_change_pct > Decimal("0"):
            assert pnl > Decimal("0"), \
                f"LONG PnL should be positive when price increases. Got {pnl}"
        else:
            assert pnl < Decimal("0"), \
                f"LONG PnL should be negative when price decreases. Got {pnl}"
    
    @given(
        quantity=st.decimals(min_value=Decimal("0.001"), max_value=Decimal("1000"), places=6),
        entry_price=st.decimals(min_value=Decimal("1"), max_value=Decimal("100000"), places=6),
        price_change_pct=st.decimals(min_value=Decimal("-50"), max_value=Decimal("50"), places=2)
    )
    @settings(max_examples=100)
    def test_short_pnl_positive_when_price_decreases(self, quantity: Decimal, entry_price: Decimal, price_change_pct: Decimal):
        """
        Property: SHORT position PnL should be positive when price decreases
        """
        # Skip if price change is zero
        assume(price_change_pct != Decimal("0"))
        
        current_price = entry_price * (Decimal("1") + price_change_pct / Decimal("100"))
        
        # Ensure current price is positive
        assume(current_price > Decimal("0"))
        
        pnl = FuturesCalculator.calculate_unrealized_pnl(
            quantity, entry_price, current_price, OrderSide.SELL
        )
        
        if price_change_pct < Decimal("0"):
            assert pnl > Decimal("0"), \
                f"SHORT PnL should be positive when price decreases. Got {pnl}"
        else:
            assert pnl < Decimal("0"), \
                f"SHORT PnL should be negative when price increases. Got {pnl}"


class TestLiquidationApproaching:
    """
    Property tests for liquidation detection.
    """
    
    @given(
        entry_price=st.decimals(min_value=Decimal("100"), max_value=Decimal("100000"), places=6),
        leverage=st.integers(min_value=10, max_value=125)
    )
    @settings(max_examples=100)
    def test_liquidation_detected_when_price_at_liquidation(self, entry_price: Decimal, leverage: int):
        """
        Property: Should detect liquidation when price equals liquidation price
        """
        liq_price = FuturesCalculator.calculate_liquidation_price(
            entry_price, leverage, OrderSide.BUY
        )
        
        # Price at liquidation level
        is_approaching, distance = FuturesCalculator.is_approaching_liquidation(
            liq_price, liq_price, OrderSide.BUY, threshold_pct=Decimal("5")
        )
        
        # Distance should be 0 or very close
        assert distance <= Decimal("0.01"), \
            f"Distance should be ~0 at liquidation price, got {distance}"
    
    @given(
        entry_price=st.decimals(min_value=Decimal("100"), max_value=Decimal("100000"), places=6),
        leverage=st.integers(min_value=1, max_value=15)  # Low leverage only
    )
    @settings(max_examples=100)
    def test_no_liquidation_warning_at_entry(self, entry_price: Decimal, leverage: int):
        """
        Property: Should not warn about liquidation when price is at entry with low leverage
        
        Note: At leverage X, distance to liquidation is approximately 1/X (e.g., 10x = ~10% distance)
        With 5% warning threshold, leverage <= 15 should not trigger warning at entry
        """
        liq_price = FuturesCalculator.calculate_liquidation_price(
            entry_price, leverage, OrderSide.BUY
        )
        
        # Price at entry (far from liquidation)
        is_approaching, distance = FuturesCalculator.is_approaching_liquidation(
            entry_price, liq_price, OrderSide.BUY, threshold_pct=Decimal("5")
        )
        
        # For low leverage (<=15x), entry should be far from liquidation (>6.6% distance)
        # 1/15 = 6.67% which is > 5% threshold
        assert not is_approaching, \
            f"Should not warn at entry price with {leverage}x leverage. Distance: {distance}%"


class TestFuturesPositionManager:
    """
    Property tests for FuturesPositionManager.
    """
    
    @given(
        entry_price=st.decimals(min_value=Decimal("1"), max_value=Decimal("100000"), places=6),
        quantity=st.decimals(min_value=Decimal("0.001"), max_value=Decimal("100"), places=6),
        leverage=st.integers(min_value=1, max_value=125)
    )
    @settings(max_examples=100)
    def test_position_created_with_correct_leverage(self, entry_price: Decimal, quantity: Decimal, leverage: int):
        """
        Property: Created position should have correct leverage and liquidation price
        """
        manager = FuturesPositionManager(leverage)
        
        position = manager.create_futures_position(
            symbol="BTCUSDT",
            side=OrderSide.BUY,
            quantity=quantity,
            entry_price=entry_price,
            leverage=leverage
        )
        
        assert position.leverage == leverage, \
            f"Position leverage should be {leverage}, got {position.leverage}"
        
        assert position.liquidation_price > Decimal("0"), \
            f"Position should have positive liquidation price, got {position.liquidation_price}"
        
        assert position.liquidation_price < entry_price, \
            f"LONG position liquidation ({position.liquidation_price}) should be below entry ({entry_price})"
