"""
Property-Based Tests for Financial Safety Service
Tests correctness properties using Hypothesis library.

**Feature: lifecycle-trading-system**
"""

import pytest
from decimal import Decimal
from hypothesis import given, strategies as st, settings, assume

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.financial_safety import (
    FinancialSafetyService,
    NegativeBalanceError,
    TransactionRollbackError,
    financial_safety_service
)
from services.balance_manager import BalanceManager


class TestNegativeBalancePrevention:
    """
    **Feature: lifecycle-trading-system, Property 11: Negative Balance Prevention**
    **Validates: Requirements 14.3**
    
    For any operation that would result in negative balance, the operation SHALL be 
    rejected with clear error message; balance SHALL never go below zero.
    """
    
    @given(
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("2000000"), places=6)
    )
    @settings(max_examples=100)
    def test_deduction_exceeding_balance_rejected(
        self, 
        current_balance: Decimal, 
        deduction_amount: Decimal
    ):
        """
        **Feature: lifecycle-trading-system, Property 11: Negative Balance Prevention**
        
        Property: Any deduction that would result in negative balance SHALL be rejected
        """
        # Only test cases where deduction exceeds balance
        assume(deduction_amount > current_balance)
        
        service = FinancialSafetyService()
        
        is_valid, error_msg = service.validate_balance_deduction(
            current_balance, deduction_amount
        )
        
        assert is_valid is False, \
            f"Deduction of {deduction_amount} from {current_balance} should be rejected"
        assert error_msg != "", \
            "Error message should not be empty when deduction is rejected"
        assert "Yetersiz" in error_msg or "bakiye" in error_msg.lower(), \
            f"Error message should mention insufficient balance: {error_msg}"
    
    @given(
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_valid_deduction_accepted(
        self, 
        current_balance: Decimal, 
        deduction_amount: Decimal
    ):
        """
        **Feature: lifecycle-trading-system, Property 11: Negative Balance Prevention**
        
        Property: Deductions within available balance SHALL be accepted
        """
        # Only test cases where deduction is within balance
        assume(deduction_amount <= current_balance)
        
        service = FinancialSafetyService()
        
        is_valid, error_msg = service.validate_balance_deduction(
            current_balance, deduction_amount
        )
        
        assert is_valid is True, \
            f"Deduction of {deduction_amount} from {current_balance} should be accepted. Error: {error_msg}"
        assert error_msg == "", \
            f"Error message should be empty when deduction is valid: {error_msg}"
    
    @given(
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("2000000"), places=6)
    )
    @settings(max_examples=100)
    def test_safe_deduct_never_goes_negative(
        self, 
        current_balance: Decimal, 
        deduction_amount: Decimal
    ):
        """
        **Feature: lifecycle-trading-system, Property 11: Negative Balance Prevention**
        
        Property: safe_deduct_balance SHALL never result in negative balance
        """
        service = FinancialSafetyService()
        
        new_balance, success, error_msg = service.safe_deduct_balance(
            current_balance, deduction_amount
        )
        
        # Balance should never be negative
        assert new_balance >= Decimal("0"), \
            f"Balance should never be negative, got {new_balance}"
        
        # If deduction exceeds balance, it should fail
        if deduction_amount > current_balance:
            assert success is False, \
                "Deduction exceeding balance should fail"
            assert new_balance == current_balance, \
                "Balance should remain unchanged on failed deduction"
        else:
            assert success is True, \
                f"Valid deduction should succeed. Error: {error_msg}"
            expected = current_balance - deduction_amount
            # Allow for small rounding differences
            assert abs(new_balance - expected) < Decimal("0.000000000000000002"), \
                f"New balance {new_balance} should equal {expected}"
    
    @given(
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("2000000"), places=6)
    )
    @settings(max_examples=100)
    def test_balance_manager_deduct_never_negative(
        self, 
        total_balance: Decimal, 
        deduction_amount: Decimal
    ):
        """
        **Feature: lifecycle-trading-system, Property 11: Negative Balance Prevention**
        
        Property: BalanceManager.deduct_balance SHALL never result in negative balance
        """
        manager = BalanceManager(total_balance)
        
        success, error_msg = manager.deduct_balance(deduction_amount)
        
        # Balance should never be negative
        assert manager.total_balance >= Decimal("0"), \
            f"Balance should never be negative, got {manager.total_balance}"
        
        # If deduction exceeds balance, it should fail
        if deduction_amount > total_balance:
            assert success is False, \
                "Deduction exceeding balance should fail"
            assert manager.total_balance == total_balance, \
                "Balance should remain unchanged on failed deduction"
        else:
            assert success is True, \
                f"Valid deduction should succeed. Error: {error_msg}"
    
    @given(
        st.decimals(min_value=Decimal("-1000"), max_value=Decimal("-0.000001"), places=6)
    )
    @settings(max_examples=100)
    def test_negative_deduction_rejected(self, negative_amount: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 11: Negative Balance Prevention**
        
        Property: Negative deduction amounts SHALL be rejected
        """
        service = FinancialSafetyService()
        
        is_valid, error_msg = service.validate_balance_deduction(
            Decimal("1000"), negative_amount
        )
        
        assert is_valid is False, \
            "Negative deduction amount should be rejected"
        assert error_msg != "", \
            "Error message should not be empty for negative deduction"
    
    @given(
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_zero_deduction_rejected(self, current_balance: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 11: Negative Balance Prevention**
        
        Property: Zero deduction amounts SHALL be rejected
        """
        service = FinancialSafetyService()
        
        is_valid, error_msg = service.validate_balance_deduction(
            current_balance, Decimal("0")
        )
        
        assert is_valid is False, \
            "Zero deduction amount should be rejected"
        assert error_msg != "", \
            "Error message should not be empty for zero deduction"


class TestBalanceOperationsSafety:
    """
    Additional property tests for balance operation safety.
    """
    
    @given(
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_safe_add_balance_always_positive(
        self, 
        current_balance: Decimal, 
        addition_amount: Decimal
    ):
        """
        Property: safe_add_balance should always result in positive balance
        """
        service = FinancialSafetyService()
        
        new_balance, success, error_msg = service.safe_add_balance(
            current_balance, addition_amount
        )
        
        assert new_balance >= Decimal("0"), \
            f"Balance should always be positive after addition, got {new_balance}"
        
        if success:
            expected = current_balance + addition_amount
            # Allow for small rounding differences
            assert abs(new_balance - expected) < Decimal("0.000000000000000002"), \
                f"New balance {new_balance} should equal {expected}"
    
    @given(
        st.decimals(min_value=Decimal("-1000"), max_value=Decimal("-0.000001"), places=6)
    )
    @settings(max_examples=100)
    def test_negative_addition_rejected(self, negative_amount: Decimal):
        """
        Property: Negative addition amounts SHALL be rejected
        """
        service = FinancialSafetyService()
        
        new_balance, success, error_msg = service.safe_add_balance(
            Decimal("1000"), negative_amount
        )
        
        assert success is False, \
            "Negative addition amount should be rejected"
        assert error_msg != "", \
            "Error message should not be empty for negative addition"
    
    @given(
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_zero_addition_rejected(self, current_balance: Decimal):
        """
        Property: Zero addition amounts SHALL be rejected
        """
        service = FinancialSafetyService()
        
        new_balance, success, error_msg = service.safe_add_balance(
            current_balance, Decimal("0")
        )
        
        assert success is False, \
            "Zero addition amount should be rejected"
        assert error_msg != "", \
            "Error message should not be empty for zero addition"
    
    @given(
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("1000000"), places=6),
        st.lists(
            st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("100"), places=6),
            min_size=1,
            max_size=10
        )
    )
    @settings(max_examples=50)
    def test_multiple_deductions_never_negative(
        self, 
        initial_balance: Decimal, 
        deductions: list
    ):
        """
        Property: Multiple sequential deductions SHALL never result in negative balance
        """
        manager = BalanceManager(initial_balance)
        
        for deduction in deductions:
            success, _ = manager.deduct_balance(deduction)
            
            # Balance should never be negative regardless of success
            assert manager.total_balance >= Decimal("0"), \
                f"Balance should never be negative, got {manager.total_balance}"
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("50"), places=6),
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("50"), places=6)
    )
    @settings(max_examples=100)
    def test_deduct_then_add_maintains_consistency(
        self, 
        initial_balance: Decimal, 
        deduction: Decimal,
        addition: Decimal
    ):
        """
        Property: Deduct then add operations should maintain balance consistency
        """
        # Ensure deduction is within balance
        assume(deduction <= initial_balance)
        
        manager = BalanceManager(initial_balance)
        
        # Deduct
        success1, _ = manager.deduct_balance(deduction)
        assert success1, "Valid deduction should succeed"
        
        balance_after_deduct = manager.total_balance
        
        # Add
        success2, _ = manager.add_balance(addition)
        assert success2, "Valid addition should succeed"
        
        # Verify consistency
        expected = balance_after_deduct + addition
        assert abs(manager.total_balance - expected) < Decimal("0.000000000000000002"), \
            f"Balance {manager.total_balance} should equal {expected}"



class TestTransactionRollback:
    """
    **Feature: lifecycle-trading-system, Property 13: Transaction Rollback**
    **Validates: Requirements 14.2**
    
    For any failed transaction, all partial changes SHALL be rolled back;
    database state SHALL remain consistent with pre-transaction state.
    """
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6),
        st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("50"), places=6)
    )
    @settings(max_examples=100)
    def test_rollback_restores_original_state(
        self, 
        initial_balance: Decimal, 
        deduction: Decimal
    ):
        """
        **Feature: lifecycle-trading-system, Property 13: Transaction Rollback**
        
        Property: On transaction failure, state SHALL be restored to pre-transaction state
        """
        from services.financial_safety import TransactionState
        
        # Ensure deduction is within balance for this test
        assume(deduction <= initial_balance)
        
        # Track state changes
        current_balance = initial_balance
        original_balance = initial_balance
        
        # Create transaction state
        state = TransactionState()
        
        # Add rollback action to restore balance
        def restore_balance():
            nonlocal current_balance
            current_balance = original_balance
        
        state.add_rollback_action(restore_balance, "restore balance")
        
        # Simulate operation that modifies state
        current_balance = current_balance - deduction
        
        # Simulate failure and rollback
        state.execute_rollback()
        
        # Verify state is restored
        assert current_balance == original_balance, \
            f"Balance should be restored to {original_balance}, got {current_balance}"
        assert state.rolled_back is True, \
            "Transaction state should be marked as rolled back"
    
    @given(
        st.lists(
            st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("10"), places=6),
            min_size=1,
            max_size=5
        )
    )
    @settings(max_examples=50)
    def test_multiple_rollback_actions_executed_in_reverse(self, amounts: list):
        """
        **Feature: lifecycle-trading-system, Property 13: Transaction Rollback**
        
        Property: Multiple rollback actions SHALL be executed in reverse order
        """
        from services.financial_safety import TransactionState
        
        execution_order = []
        
        state = TransactionState()
        
        # Add multiple rollback actions
        for i, amount in enumerate(amounts):
            def create_action(idx):
                def action():
                    execution_order.append(idx)
                return action
            state.add_rollback_action(create_action(i), f"action_{i}")
        
        # Execute rollback
        state.execute_rollback()
        
        # Verify reverse order execution
        expected_order = list(range(len(amounts) - 1, -1, -1))
        assert execution_order == expected_order, \
            f"Rollback actions should execute in reverse order. Expected {expected_order}, got {execution_order}"
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_execute_with_rollback_on_success(self, initial_balance: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 13: Transaction Rollback**
        
        Property: On successful operation, rollback SHALL NOT be executed
        """
        service = FinancialSafetyService()
        
        rollback_executed = False
        
        def successful_operation():
            return initial_balance * Decimal("2")
        
        def rollback_action():
            nonlocal rollback_executed
            rollback_executed = True
        
        result, success, error = service.execute_with_rollback(
            successful_operation,
            rollback_action,
            "test_operation"
        )
        
        assert success is True, "Successful operation should return success=True"
        assert rollback_executed is False, "Rollback should not be executed on success"
        assert result == initial_balance * Decimal("2"), \
            f"Result should be {initial_balance * Decimal('2')}, got {result}"
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_execute_with_rollback_on_failure(self, initial_balance: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 13: Transaction Rollback**
        
        Property: On failed operation, rollback SHALL be executed
        """
        service = FinancialSafetyService()
        
        rollback_executed = False
        
        def failing_operation():
            raise ValueError("Simulated failure")
        
        def rollback_action():
            nonlocal rollback_executed
            rollback_executed = True
        
        result, success, error = service.execute_with_rollback(
            failing_operation,
            rollback_action,
            "test_operation"
        )
        
        assert success is False, "Failed operation should return success=False"
        assert rollback_executed is True, "Rollback should be executed on failure"
        assert result is None, "Result should be None on failure"
        assert "Simulated failure" in error, \
            f"Error message should contain failure reason: {error}"
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6),
        st.lists(
            st.decimals(min_value=Decimal("0.000001"), max_value=Decimal("10"), places=6),
            min_size=1,
            max_size=5
        )
    )
    @settings(max_examples=50)
    def test_transaction_state_tracks_all_changes(
        self, 
        initial_balance: Decimal, 
        changes: list
    ):
        """
        **Feature: lifecycle-trading-system, Property 13: Transaction Rollback**
        
        Property: TransactionState SHALL track all registered rollback actions
        """
        from services.financial_safety import TransactionState
        
        state = TransactionState()
        
        # Register multiple rollback actions
        for i, change in enumerate(changes):
            state.add_rollback_action(lambda: None, f"change_{i}")
        
        # Verify all actions are tracked
        assert len(state.rollback_actions) == len(changes), \
            f"Should track {len(changes)} rollback actions, got {len(state.rollback_actions)}"
        
        # Verify initial state
        assert state.committed is False, "Initial state should not be committed"
        assert state.rolled_back is False, "Initial state should not be rolled back"
        assert state.error is None, "Initial state should have no error"
    
    @given(
        st.decimals(min_value=Decimal("100"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_rollback_handles_action_failures_gracefully(self, initial_balance: Decimal):
        """
        **Feature: lifecycle-trading-system, Property 13: Transaction Rollback**
        
        Property: Rollback SHALL continue even if individual actions fail
        """
        from services.financial_safety import TransactionState
        
        successful_rollbacks = []
        
        state = TransactionState()
        
        # Add a failing rollback action
        def failing_action():
            raise ValueError("Rollback action failed")
        
        # Add a successful rollback action
        def successful_action():
            successful_rollbacks.append(True)
        
        state.add_rollback_action(successful_action, "successful_action")
        state.add_rollback_action(failing_action, "failing_action")
        state.add_rollback_action(successful_action, "another_successful_action")
        
        # Execute rollback - should not raise even with failing action
        results = state.execute_rollback()
        
        # Verify rollback completed
        assert state.rolled_back is True, "State should be marked as rolled back"
        
        # Verify successful actions were executed (2 successful actions)
        assert len(successful_rollbacks) == 2, \
            f"Both successful rollback actions should execute, got {len(successful_rollbacks)}"
        
        # Verify results contain both successes and failures
        success_count = sum(1 for r in results if r.get("success", False))
        failure_count = sum(1 for r in results if not r.get("success", True))
        
        assert success_count == 2, f"Should have 2 successful rollbacks, got {success_count}"
        assert failure_count == 1, f"Should have 1 failed rollback, got {failure_count}"
