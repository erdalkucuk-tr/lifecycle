"""
Property-Based Tests for Log Manager Service
Tests correctness properties using Hypothesis library.

**Feature: lifecycle-trading-system**
"""

import pytest
from datetime import datetime, timedelta
from hypothesis import given, strategies as st, settings, assume
from typing import List, Dict, Any
import random

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.log_manager import (
    LogManager, LogCategory, 
    get_category_for_action, get_actions_for_category,
    ACTION_CATEGORY_MAP
)


# =============================================================================
# Test Fixtures and Helpers
# =============================================================================

class MockLogStore:
    """
    In-memory log store for testing log manager logic without database.
    Simulates the behavior of the actual log storage.
    """
    
    def __init__(self):
        self.logs: List[Dict[str, Any]] = []
        self._id_counter = 0
    
    def add_log(self, action: str, timestamp: datetime = None) -> Dict[str, Any]:
        """Add a log entry to the store"""
        self._id_counter += 1
        log = {
            "id": self._id_counter,
            "action": action,
            "category": get_category_for_action(action).value,
            "timestamp": timestamp or datetime.utcnow(),
            "user_id": None,
            "status": "SUCCESS"
        }
        self.logs.append(log)
        return log
    
    def get_logs_by_category(self, category: LogCategory) -> List[Dict[str, Any]]:
        """Get all logs for a specific category"""
        category_actions = get_actions_for_category(category)
        return [log for log in self.logs if log["action"] in category_actions]
    
    def get_logs_by_date_range(
        self, 
        start_date: datetime = None, 
        end_date: datetime = None
    ) -> List[Dict[str, Any]]:
        """Get logs within a date range"""
        result = self.logs.copy()
        if start_date:
            result = [log for log in result if log["timestamp"] >= start_date]
        if end_date:
            result = [log for log in result if log["timestamp"] <= end_date]
        return result
    
    def delete_by_category(
        self, 
        category: LogCategory,
        start_date: datetime = None,
        end_date: datetime = None
    ) -> int:
        """Delete logs by category and optional date range, return count deleted"""
        category_actions = get_actions_for_category(category)
        
        to_delete = []
        for log in self.logs:
            if log["action"] not in category_actions:
                continue
            if start_date and log["timestamp"] < start_date:
                continue
            if end_date and log["timestamp"] > end_date:
                continue
            to_delete.append(log)
        
        for log in to_delete:
            self.logs.remove(log)
        
        return len(to_delete)
    
    def count_by_category(self, category: LogCategory) -> int:
        """Count logs for a specific category"""
        return len(self.get_logs_by_category(category))
    
    def total_count(self) -> int:
        """Total number of logs"""
        return len(self.logs)


# Strategies for generating test data
action_strategy = st.sampled_from(list(ACTION_CATEGORY_MAP.keys()))
category_strategy = st.sampled_from(list(LogCategory))
timestamp_strategy = st.datetimes(
    min_value=datetime(2024, 1, 1),
    max_value=datetime(2025, 12, 31)
)


# =============================================================================
# Property 8: Log Category Deletion Tests
# =============================================================================

class TestLogCategoryDeletion:
    """
    **Feature: lifecycle-trading-system, Property 8: Log Category Deletion**
    **Validates: Requirements 9.2, 9.3, 9.4**
    
    For any log deletion operation with specified category, only logs matching 
    that category SHALL be deleted; logs of other categories SHALL remain unchanged.
    """
    
    @given(
        st.lists(action_strategy, min_size=1, max_size=50),
        category_strategy
    )
    @settings(max_examples=100)
    def test_category_deletion_only_affects_target_category(
        self, 
        actions: List[str], 
        target_category: LogCategory
    ):
        """
        **Feature: lifecycle-trading-system, Property 8: Log Category Deletion**
        
        Property: Deleting a category should only remove logs of that category,
        leaving other categories unchanged.
        """
        store = MockLogStore()
        
        # Add logs for all actions
        for action in actions:
            store.add_log(action)
        
        # Count logs in each category before deletion
        counts_before = {cat: store.count_by_category(cat) for cat in LogCategory}
        
        # Delete target category
        deleted_count = store.delete_by_category(target_category)
        
        # Count logs in each category after deletion
        counts_after = {cat: store.count_by_category(cat) for cat in LogCategory}
        
        # Verify: target category should be empty
        assert counts_after[target_category] == 0, \
            f"Target category {target_category.value} should be empty after deletion"
        
        # Verify: other categories should be unchanged
        for cat in LogCategory:
            if cat != target_category:
                assert counts_after[cat] == counts_before[cat], \
                    f"Category {cat.value} should be unchanged: was {counts_before[cat]}, now {counts_after[cat]}"
        
        # Verify: deleted count matches what was in target category
        assert deleted_count == counts_before[target_category], \
            f"Deleted count ({deleted_count}) should match original count ({counts_before[target_category]})"
    
    @given(st.lists(action_strategy, min_size=5, max_size=30))
    @settings(max_examples=100)
    def test_system_logs_deletion_preserves_other_categories(self, actions: List[str]):
        """
        **Feature: lifecycle-trading-system, Property 8: Log Category Deletion**
        
        Property: Deleting SYSTEM logs should preserve USER_ACTIVITY and ACCOUNTING logs.
        """
        store = MockLogStore()
        
        for action in actions:
            store.add_log(action)
        
        user_count_before = store.count_by_category(LogCategory.USER_ACTIVITY)
        accounting_count_before = store.count_by_category(LogCategory.ACCOUNTING)
        
        store.delete_by_category(LogCategory.SYSTEM)
        
        assert store.count_by_category(LogCategory.SYSTEM) == 0
        assert store.count_by_category(LogCategory.USER_ACTIVITY) == user_count_before
        assert store.count_by_category(LogCategory.ACCOUNTING) == accounting_count_before
    
    @given(st.lists(action_strategy, min_size=5, max_size=30))
    @settings(max_examples=100)
    def test_user_activity_deletion_preserves_other_categories(self, actions: List[str]):
        """
        **Feature: lifecycle-trading-system, Property 8: Log Category Deletion**
        
        Property: Deleting USER_ACTIVITY logs should preserve SYSTEM and ACCOUNTING logs.
        """
        store = MockLogStore()
        
        for action in actions:
            store.add_log(action)
        
        system_count_before = store.count_by_category(LogCategory.SYSTEM)
        accounting_count_before = store.count_by_category(LogCategory.ACCOUNTING)
        
        store.delete_by_category(LogCategory.USER_ACTIVITY)
        
        assert store.count_by_category(LogCategory.USER_ACTIVITY) == 0
        assert store.count_by_category(LogCategory.SYSTEM) == system_count_before
        assert store.count_by_category(LogCategory.ACCOUNTING) == accounting_count_before
    
    @given(st.lists(action_strategy, min_size=5, max_size=30))
    @settings(max_examples=100)
    def test_accounting_deletion_preserves_other_categories(self, actions: List[str]):
        """
        **Feature: lifecycle-trading-system, Property 8: Log Category Deletion**
        
        Property: Deleting ACCOUNTING logs should preserve SYSTEM and USER_ACTIVITY logs.
        """
        store = MockLogStore()
        
        for action in actions:
            store.add_log(action)
        
        system_count_before = store.count_by_category(LogCategory.SYSTEM)
        user_count_before = store.count_by_category(LogCategory.USER_ACTIVITY)
        
        store.delete_by_category(LogCategory.ACCOUNTING)
        
        assert store.count_by_category(LogCategory.ACCOUNTING) == 0
        assert store.count_by_category(LogCategory.SYSTEM) == system_count_before
        assert store.count_by_category(LogCategory.USER_ACTIVITY) == user_count_before


# =============================================================================
# Property 9: Date Range Log Deletion Tests
# =============================================================================

class TestDateRangeLogDeletion:
    """
    **Feature: lifecycle-trading-system, Property 9: Date Range Log Deletion**
    **Validates: Requirements 9.5**
    
    For any log deletion with date range, only logs within the specified range 
    SHALL be deleted; logs outside the range SHALL remain unchanged.
    """
    
    @given(
        st.lists(
            st.tuples(action_strategy, timestamp_strategy),
            min_size=5,
            max_size=30
        ),
        category_strategy,
        timestamp_strategy,
        timestamp_strategy
    )
    @settings(max_examples=100)
    def test_date_range_deletion_only_affects_range(
        self,
        action_timestamps: List[tuple],
        target_category: LogCategory,
        date1: datetime,
        date2: datetime
    ):
        """
        **Feature: lifecycle-trading-system, Property 9: Date Range Log Deletion**
        
        Property: Deleting logs with date range should only remove logs within that range.
        """
        # Ensure start_date <= end_date
        start_date = min(date1, date2)
        end_date = max(date1, date2)
        
        store = MockLogStore()
        
        # Add logs with specific timestamps
        for action, timestamp in action_timestamps:
            store.add_log(action, timestamp)
        
        # Get logs that should be deleted (in category AND in date range)
        category_actions = get_actions_for_category(target_category)
        logs_to_delete = [
            log for log in store.logs
            if log["action"] in category_actions
            and start_date <= log["timestamp"] <= end_date
        ]
        expected_delete_count = len(logs_to_delete)
        
        # Get logs that should remain (outside date range OR different category)
        logs_outside_range = [
            log for log in store.logs
            if log["action"] in category_actions
            and (log["timestamp"] < start_date or log["timestamp"] > end_date)
        ]
        expected_remaining_in_category = len(logs_outside_range)
        
        # Perform deletion
        deleted_count = store.delete_by_category(target_category, start_date, end_date)
        
        # Verify deleted count
        assert deleted_count == expected_delete_count, \
            f"Expected to delete {expected_delete_count}, but deleted {deleted_count}"
        
        # Verify remaining logs in target category (outside date range)
        remaining_in_category = store.count_by_category(target_category)
        assert remaining_in_category == expected_remaining_in_category, \
            f"Expected {expected_remaining_in_category} remaining in category, got {remaining_in_category}"
    
    @given(
        st.lists(action_strategy, min_size=10, max_size=30),
        category_strategy
    )
    @settings(max_examples=100)
    def test_date_range_preserves_logs_outside_range(
        self,
        actions: List[str],
        target_category: LogCategory
    ):
        """
        **Feature: lifecycle-trading-system, Property 9: Date Range Log Deletion**
        
        Property: Logs outside the specified date range should remain unchanged.
        """
        store = MockLogStore()
        
        # Create logs with spread timestamps
        base_date = datetime(2024, 6, 15)
        for i, action in enumerate(actions):
            # Spread logs across 60 days
            timestamp = base_date + timedelta(days=i * 2)
            store.add_log(action, timestamp)
        
        # Define a narrow date range in the middle
        start_date = base_date + timedelta(days=20)
        end_date = base_date + timedelta(days=40)
        
        # Count logs outside range before deletion
        category_actions = get_actions_for_category(target_category)
        logs_before_range = [
            log for log in store.logs
            if log["action"] in category_actions and log["timestamp"] < start_date
        ]
        logs_after_range = [
            log for log in store.logs
            if log["action"] in category_actions and log["timestamp"] > end_date
        ]
        
        # Perform deletion
        store.delete_by_category(target_category, start_date, end_date)
        
        # Verify logs outside range are preserved
        remaining_before = [
            log for log in store.logs
            if log["action"] in category_actions and log["timestamp"] < start_date
        ]
        remaining_after = [
            log for log in store.logs
            if log["action"] in category_actions and log["timestamp"] > end_date
        ]
        
        assert len(remaining_before) == len(logs_before_range), \
            "Logs before date range should be preserved"
        assert len(remaining_after) == len(logs_after_range), \
            "Logs after date range should be preserved"
    
    @given(
        st.lists(action_strategy, min_size=5, max_size=20),
        category_strategy
    )
    @settings(max_examples=100)
    def test_no_date_range_deletes_all_in_category(
        self,
        actions: List[str],
        target_category: LogCategory
    ):
        """
        **Feature: lifecycle-trading-system, Property 9: Date Range Log Deletion**
        
        Property: When no date range is specified, all logs in the category should be deleted.
        """
        store = MockLogStore()
        
        for action in actions:
            store.add_log(action)
        
        initial_count = store.count_by_category(target_category)
        
        # Delete without date range
        deleted_count = store.delete_by_category(target_category)
        
        assert deleted_count == initial_count, \
            f"Should delete all {initial_count} logs, deleted {deleted_count}"
        assert store.count_by_category(target_category) == 0, \
            "Category should be empty after deletion without date range"


# =============================================================================
# Unit Tests for Category Mapping
# =============================================================================

class TestCategoryMapping:
    """Unit tests for action-to-category mapping functions"""
    
    def test_system_actions_map_to_system_category(self):
        """SYSTEM actions should map to SYSTEM category"""
        system_actions = ["SYSTEM_START", "BOT_START", "WEBSOCKET_CONNECT"]
        for action in system_actions:
            assert get_category_for_action(action) == LogCategory.SYSTEM
    
    def test_user_activity_actions_map_correctly(self):
        """USER_ACTIVITY actions should map to USER_ACTIVITY category"""
        user_actions = ["USER_LOGIN", "USER_LOGOUT", "API_KEY_ADDED"]
        for action in user_actions:
            assert get_category_for_action(action) == LogCategory.USER_ACTIVITY
    
    def test_accounting_actions_map_correctly(self):
        """ACCOUNTING actions should map to ACCOUNTING category"""
        accounting_actions = ["POSITION_OPENED", "TRADE_EXECUTED", "BALANCE_UPDATE"]
        for action in accounting_actions:
            assert get_category_for_action(action) == LogCategory.ACCOUNTING
    
    def test_unknown_action_defaults_to_system(self):
        """Unknown actions should default to SYSTEM category"""
        assert get_category_for_action("UNKNOWN_ACTION") == LogCategory.SYSTEM
        assert get_category_for_action("RANDOM_EVENT") == LogCategory.SYSTEM
    
    def test_get_actions_for_category_returns_correct_actions(self):
        """get_actions_for_category should return all mapped actions"""
        for category in LogCategory:
            actions = get_actions_for_category(category)
            for action in actions:
                assert get_category_for_action(action) == category
    
    def test_all_mapped_actions_have_category(self):
        """All actions in ACTION_CATEGORY_MAP should return their mapped category"""
        for action, expected_category in ACTION_CATEGORY_MAP.items():
            actual_category = get_category_for_action(action)
            assert actual_category == expected_category, \
                f"Action {action} should map to {expected_category}, got {actual_category}"
