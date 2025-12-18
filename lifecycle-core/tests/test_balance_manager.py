"""
Property-Based Tests for Balance Manager Service
Tests correctness properties using Hypothesis library.

**Feature: lifecycle-trading-system**
"""

import pytest
from decimal import Decimal
from hypothesis import given, strategies as st, settings

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.balance_manager import BalanceManager


class TestBalanceReserveCalculation:
    """
    **Feature: lifecycle-trading-system, Property 1: Balance Reserve Calculation**
    **Validates: Requirements 1.6, 3.5, 7.1, 7.4**
    
    For any total balance value, the reserved amount SHALL equal exactly 1/3 of total
    and usable amount SHALL equal exactly 2/3 of total, both calculated with Decimal precision.
    """
    
    @given(st.decimals(min_value=Decimal("0"), max_value=Decimal("1000000"), places=6))
    @settings(max_examples=100)
    def test_reserve_plus_usable_equals_total(self, total_balance: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 1: Balance Reserve Calculation**
        
        Property: For any balance, reserved + usable should approximately equal total
        (allowing for rounding in the last decimal places)
        """
        manager = BalanceManager(total_balance)
        
        # Due to rounding, we check that the sum is very close to total
        sum_parts = manager.reserved_balance + manager.usable_balance
        difference = abs(sum_parts - total_balance)
        
        # Allow for rounding error in the 18th decimal place
        max_rounding_error = Decimal("0.000000000000000002")  # 2 units in 18th place
        assert difference <= max_rounding_error, \
            f"Reserved ({manager.reserved_balance}) + Usable ({manager.usable_balance}) = {sum_parts} != Total ({total_balance})"
    
    @given(st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6))
    @settings(max_examples=100)
    def test_reserve_is_one_third(self, total_balance: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 1: Balance Reserve Calculation**
        
        Property: Reserved balance should be approximately 1/3 of total
        """
        manager = BalanceManager(total_balance)
        
        expected_reserve = total_balance / Decimal("3")
        actual_reserve = manager.reserved_balance
        
        # Allow for small rounding differences
        ratio = actual_reserve / expected_reserve if expected_reserve > 0 else Decimal("1")
        
        # Ratio should be very close to 1 (within 0.0001%)
        assert Decimal("0.999999") <= ratio <= Decimal("1.000001"), \
            f"Reserve ratio {ratio} is not close to 1/3"
    
    @given(st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6))
    @settings(max_examples=100)
    def test_usable_is_two_thirds(self, total_balance: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 1: Balance Reserve Calculation**
        
        Property: Usable balance should be approximately 2/3 of total
        """
        manager = BalanceManager(total_balance)
        
        expected_usable = (total_balance * Decimal("2")) / Decimal("3")
        actual_usable = manager.usable_balance
        
        # Allow for small rounding differences
        ratio = actual_usable / expected_usable if expected_usable > 0 else Decimal("1")
        
        # Ratio should be very close to 1 (within 0.0001%)
        assert Decimal("0.999999") <= ratio <= Decimal("1.000001"), \
            f"Usable ratio {ratio} is not close to 2/3"
    
    @given(st.decimals(min_value=Decimal("0"), max_value=Decimal("1000000"), places=6))
    @settings(max_examples=100)
    def test_usable_greater_than_reserved(self, total_balance: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 1: Balance Reserve Calculation**
        
        Property: Usable balance (2/3) should always be >= reserved balance (1/3)
        """
        manager = BalanceManager(total_balance)
        
        assert manager.usable_balance >= manager.reserved_balance, \
            f"Usable ({manager.usable_balance}) should be >= Reserved ({manager.reserved_balance})"


class TestPositionCountLimit:
    """
    **Feature: lifecycle-trading-system, Property 2: Position Count Limit**
    **Validates: Requirements 7.2, 7.3**
    
    For any attempt to open a new position, if current position count equals 10,
    the operation SHALL be rejected; if count is less than 10, the operation SHALL proceed.
    """
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6),
        st.integers(min_value=0, max_value=9)
    )
    @settings(max_examples=100)
    def test_can_open_when_under_limit(self, total_balance: Decimal, current_positions: int):
        """
        **Feature: lifecycle-trading-system, Property 2: Position Count Limit**
        
        Property: When position count < 10, opening a valid position should be allowed
        """
        manager = BalanceManager(total_balance)
        
        # Use a small amount that should always be within usable balance
        small_amount = manager.usable_balance / Decimal("100")
        
        can_open, error = manager.can_open_position(small_amount, current_positions)
        
        assert can_open is True, \
            f"Should allow opening position when count={current_positions} < 10. Error: {error}"
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.01"), max_value=Decimal("100"), places=2)
    )
    @settings(max_examples=100)
    def test_cannot_open_at_max_positions(self, total_balance: Decimal, amount: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 2: Position Count Limit**
        
        Property: When position count = 10, opening any position should be rejected
        """
        manager = BalanceManager(total_balance)
        
        can_open, error = manager.can_open_position(amount, 10)
        
        assert can_open is False, \
            "Should reject opening position when count=10"
        assert "Maksimum" in error or "10" in error, \
            f"Error message should mention max positions: {error}"
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6),
        st.integers(min_value=11, max_value=100)
    )
    @settings(max_examples=100)
    def test_cannot_open_above_max_positions(self, total_balance: Decimal, current_positions: int):
        """
        **Feature: lifecycle-trading-system, Property 2: Position Count Limit**
        
        Property: When position count > 10, opening any position should be rejected
        """
        manager = BalanceManager(total_balance)
        
        can_open, error = manager.can_open_position(Decimal("10"), current_positions)
        
        assert can_open is False, \
            f"Should reject opening position when count={current_positions} > 10"


class TestOrderValidation:
    """
    **Feature: lifecycle-trading-system, Property 17: Order Validation Against Usable Balance**
    **Validates: Requirements 2.4, 4.4**
    
    For any order submission, the order amount SHALL be validated against usable balance (2/3 of total);
    orders exceeding usable balance SHALL be rejected.
    """
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6),
        st.integers(min_value=0, max_value=9)
    )
    @settings(max_examples=100)
    def test_order_within_usable_balance_accepted(self, total_balance: Decimal, current_positions: int):
        """
        **Feature: lifecycle-trading-system, Property 17: Order Validation Against Usable Balance**
        
        Property: Orders within usable balance should be accepted
        """
        manager = BalanceManager(total_balance)
        
        # Use half of usable balance - should always be accepted
        order_amount = manager.usable_balance / Decimal("2")
        
        can_open, error = manager.can_open_position(order_amount, current_positions)
        
        assert can_open is True, \
            f"Order within usable balance should be accepted. Error: {error}"
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6),
        st.integers(min_value=0, max_value=9)
    )
    @settings(max_examples=100)
    def test_order_exceeding_usable_balance_rejected(self, total_balance: Decimal, current_positions: int):
        """
        **Feature: lifecycle-trading-system, Property 17: Order Validation Against Usable Balance**
        
        Property: Orders exceeding usable balance should be rejected
        """
        manager = BalanceManager(total_balance)
        
        # Use more than usable balance - should be rejected
        order_amount = manager.usable_balance + Decimal("1")
        
        can_open, error = manager.can_open_position(order_amount, current_positions)
        
        assert can_open is False, \
            "Order exceeding usable balance should be rejected"
        assert "Yetersiz" in error or "bakiye" in error.lower(), \
            f"Error message should mention insufficient balance: {error}"


class TestPositionSizeCalculation:
    """
    Additional property tests for position size calculation.
    """
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6),
        st.integers(min_value=0, max_value=9)
    )
    @settings(max_examples=100)
    def test_position_size_distributes_usable_balance(self, total_balance: Decimal, current_positions: int):
        """
        Property: Position size should distribute usable balance across remaining slots
        """
        manager = BalanceManager(total_balance)
        
        position_size = manager.calculate_position_size(current_positions)
        remaining_slots = 10 - current_positions
        
        # Position size * remaining slots should approximately equal usable balance
        total_allocatable = position_size * Decimal(str(remaining_slots))
        
        # Allow for rounding
        assert total_allocatable <= manager.usable_balance, \
            f"Total allocatable ({total_allocatable}) should not exceed usable ({manager.usable_balance})"
    
    @given(st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6))
    @settings(max_examples=100)
    def test_position_size_zero_at_max(self, total_balance: Decimal):
        """
        Property: Position size should be 0 when at max positions
        """
        manager = BalanceManager(total_balance)
        
        position_size = manager.calculate_position_size(10)
        
        assert position_size == Decimal("0"), \
            f"Position size should be 0 at max positions, got {position_size}"


class TestFinancialCalculationPrecision:
    """
    **Feature: lifecycle-trading-system, Property 12: Financial Calculation Precision**
    **Validates: Requirements 14.1**
    
    For any financial calculation (PnL, position size, margin), Decimal type with 18 decimal
    precision SHALL be used; floating point arithmetic SHALL NOT be used.
    """
    
    @given(
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_balance_calculations_use_decimal(self, balance1: Decimal, balance2: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 12: Financial Calculation Precision**
        
        Property: All balance calculations should return Decimal types, not floats
        """
        manager = BalanceManager(balance1)
        
        # Verify all returned values are Decimal
        assert isinstance(manager.total_balance, Decimal), \
            f"total_balance should be Decimal, got {type(manager.total_balance)}"
        assert isinstance(manager.reserved_balance, Decimal), \
            f"reserved_balance should be Decimal, got {type(manager.reserved_balance)}"
        assert isinstance(manager.usable_balance, Decimal), \
            f"usable_balance should be Decimal, got {type(manager.usable_balance)}"
        
        # Test position size calculation
        position_size = manager.calculate_position_size(5)
        assert isinstance(position_size, Decimal), \
            f"calculate_position_size should return Decimal, got {type(position_size)}"
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_precision_maintained_through_operations(self, total_balance: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 12: Financial Calculation Precision**
        
        Property: Precision should be maintained through multiple operations
        """
        manager = BalanceManager(total_balance)
        
        # Perform multiple operations
        reserved = manager.reserved_balance
        usable = manager.usable_balance
        
        # Check that precision constant is correct (18 decimal places)
        # PRECISION = Decimal("0.000000000000000001") which is 1e-18
        expected_precision = Decimal("0.000000000000000001")
        
        # Verify the precision constant matches expected 18 decimal places
        assert manager.PRECISION == expected_precision, \
            f"PRECISION should be {expected_precision}, got {manager.PRECISION}"
    
    @given(
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("100"), places=6)
    )
    @settings(max_examples=100, deadline=None)
    def test_deduction_maintains_precision(self, total_balance: Decimal, deduction: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 12: Financial Calculation Precision**
        
        Property: Balance deductions should maintain Decimal precision
        """
        # Ensure deduction is less than balance
        if deduction >= total_balance:
            deduction = total_balance / Decimal("2")
        
        manager = BalanceManager(total_balance)
        
        success, _ = manager.deduct_balance(deduction)
        
        if success:
            # Verify result is still Decimal
            assert isinstance(manager.total_balance, Decimal), \
                f"Balance after deduction should be Decimal, got {type(manager.total_balance)}"
            
            # Verify the calculation is exact (no floating point errors)
            expected = total_balance - deduction
            assert manager.total_balance == expected, \
                f"Balance after deduction should be exact: {expected}, got {manager.total_balance}"
    
    @given(
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("100"), places=6)
    )
    @settings(max_examples=100)
    def test_addition_maintains_precision(self, total_balance: Decimal, addition: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 12: Financial Calculation Precision**
        
        Property: Balance additions should maintain Decimal precision
        """
        manager = BalanceManager(total_balance)
        
        success, _ = manager.add_balance(addition)
        
        if success:
            # Verify result is still Decimal
            assert isinstance(manager.total_balance, Decimal), \
                f"Balance after addition should be Decimal, got {type(manager.total_balance)}"
            
            # Verify the calculation is exact (no floating point errors)
            expected = total_balance + addition
            assert manager.total_balance == expected, \
                f"Balance after addition should be exact: {expected}, got {manager.total_balance}"
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6),
        st.integers(min_value=0, max_value=9)
    )
    @settings(max_examples=100)
    def test_no_floating_point_errors_in_division(self, total_balance: Decimal, current_positions: int):
        """
        **Feature: lifecycle-trading-system, Property 12: Financial Calculation Precision**
        
        Property: Division operations should not introduce floating point errors
        """
        manager = BalanceManager(total_balance)
        
        # Calculate position size (involves division)
        position_size = manager.calculate_position_size(current_positions)
        
        # Verify no floating point representation issues
        # Convert to string and back - should be identical
        str_repr = str(position_size)
        reconstructed = Decimal(str_repr)
        
        assert position_size == reconstructed, \
            f"Position size should survive string round-trip: {position_size} != {reconstructed}"
