"""
Property-Based Tests for Settings Persistence
Tests correctness properties using Hypothesis library.

**Feature: lifecycle-trading-system, Property 16: Settings Persistence**
**Validates: Requirements 10.4, 10.6**

For any settings change, the new value SHALL be persisted immediately and 
SETTINGS_UPDATE event SHALL be broadcast; settings SHALL apply without restart.
"""

import pytest
from decimal import Decimal
from hypothesis import given, strategies as st, settings, assume
import json
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.config_service import ConfigService


# Strategy for generating valid setting keys
setting_keys = st.sampled_from([
    "MAX_OPEN_POSITIONS",
    "POSITION_SIZE_PCT",
    "MIN_TRADE_AMOUNT",
    "DEFAULT_SL_MULTIPLIER",
    "DEFAULT_TP_MULTIPLIER",
    "MIN_TRADE_CONFIDENCE",
    "SCHEDULER_HEDGE_FUND_INTERVAL",
    "BLACKLIST_CONFIDENCE_THRESHOLD",
])

# Strategy for generating valid setting values based on type
setting_values = st.one_of(
    st.integers(min_value=1, max_value=1000),
    st.floats(min_value=0.01, max_value=100.0, allow_nan=False, allow_infinity=False),
    st.booleans(),
    st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N'))),
)


class MockAsyncSession:
    """Mock async database session for testing."""
    
    def __init__(self):
        self.stored_settings = {}
        self.execute_calls = []
        self.commit_called = False
    
    async def execute(self, query, params=None):
        self.execute_calls.append((str(query), params))
        
        # Handle SELECT queries
        query_str = str(query)
        if "SELECT" in query_str and "key = :key" in query_str:
            key = params.get("key") if params else None
            if key and key in self.stored_settings:
                setting = self.stored_settings[key]
                return MockResult([(setting["value"], setting["data_type"])])
            return MockResult([])
        
        # Handle SELECT all settings
        if "SELECT" in query_str and "FROM system_settings" in query_str:
            rows = [
                (k, v["value"], v["data_type"], v.get("description"))
                for k, v in self.stored_settings.items()
            ]
            return MockResult(rows)
        
        # Handle INSERT/UPDATE
        if "INSERT" in query_str or "UPDATE" in query_str:
            if params:
                key = params.get("key")
                value = params.get("value")
                data_type = params.get("data_type", "string")
                description = params.get("description")
                
                self.stored_settings[key] = {
                    "value": value,
                    "data_type": data_type,
                    "description": description,
                    "updated_at": datetime.utcnow().isoformat()
                }
            return MockResult([])
        
        return MockResult([])
    
    async def commit(self):
        self.commit_called = True


class MockResult:
    """Mock database result."""
    
    def __init__(self, rows):
        self._rows = rows
    
    def fetchone(self):
        return self._rows[0] if self._rows else None
    
    def fetchall(self):
        return self._rows


def run_async(coro):
    """Helper to run async code in sync tests."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


class TestSettingsPersistence:
    """
    **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
    **Validates: Requirements 10.4, 10.6**
    
    For any settings change, the new value SHALL be persisted immediately and 
    SETTINGS_UPDATE event SHALL be broadcast; settings SHALL apply without restart.
    """
    
    @given(
        key=setting_keys,
        value=st.integers(min_value=1, max_value=1000)
    )
    @settings(max_examples=100)
    def test_integer_setting_persisted_immediately(self, key: str, value: int):
        """
        **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
        
        Property: Integer settings should be persisted immediately after set_setting is called
        """
        async def run_test():
            db = MockAsyncSession()
            
            # Set the setting
            await ConfigService.set_setting(db, key, value)
            
            # Verify commit was called (immediate persistence)
            assert db.commit_called, "Commit should be called for immediate persistence"
            
            # Verify the setting was stored
            assert key in db.stored_settings, f"Setting {key} should be stored"
            
            # Verify the value was stored correctly
            stored = db.stored_settings[key]
            assert stored["value"] == str(value), f"Stored value should be {value}, got {stored['value']}"
            assert stored["data_type"] == "int", f"Data type should be 'int', got {stored['data_type']}"
        
        run_async(run_test())
    
    @given(
        key=setting_keys,
        value=st.floats(min_value=0.01, max_value=100.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_float_setting_persisted_immediately(self, key: str, value: float):
        """
        **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
        
        Property: Float settings should be persisted immediately after set_setting is called
        """
        async def run_test():
            db = MockAsyncSession()
            
            # Set the setting
            await ConfigService.set_setting(db, key, value)
            
            # Verify commit was called (immediate persistence)
            assert db.commit_called, "Commit should be called for immediate persistence"
            
            # Verify the setting was stored
            assert key in db.stored_settings, f"Setting {key} should be stored"
            
            # Verify the data type
            stored = db.stored_settings[key]
            assert stored["data_type"] == "float", f"Data type should be 'float', got {stored['data_type']}"
        
        run_async(run_test())
    
    @given(
        key=setting_keys,
        value=st.booleans()
    )
    @settings(max_examples=100)
    def test_boolean_setting_persisted_immediately(self, key: str, value: bool):
        """
        **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
        
        Property: Boolean settings should be persisted immediately after set_setting is called
        """
        async def run_test():
            db = MockAsyncSession()
            
            # Set the setting
            await ConfigService.set_setting(db, key, value)
            
            # Verify commit was called (immediate persistence)
            assert db.commit_called, "Commit should be called for immediate persistence"
            
            # Verify the setting was stored
            assert key in db.stored_settings, f"Setting {key} should be stored"
            
            # Verify the data type and value
            stored = db.stored_settings[key]
            assert stored["data_type"] == "bool", f"Data type should be 'bool', got {stored['data_type']}"
            assert stored["value"] == str(value).lower(), f"Boolean value should be lowercase string"
        
        run_async(run_test())
    
    @given(
        key=setting_keys,
        values=st.lists(st.text(min_size=1, max_size=10, alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ"), min_size=1, max_size=5)
    )
    @settings(max_examples=100)
    def test_list_setting_persisted_as_json(self, key: str, values: list):
        """
        **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
        
        Property: List settings should be persisted as JSON immediately
        """
        async def run_test():
            db = MockAsyncSession()
            
            # Set the setting
            await ConfigService.set_setting(db, key, values)
            
            # Verify commit was called (immediate persistence)
            assert db.commit_called, "Commit should be called for immediate persistence"
            
            # Verify the setting was stored
            assert key in db.stored_settings, f"Setting {key} should be stored"
            
            # Verify the data type and value
            stored = db.stored_settings[key]
            assert stored["data_type"] == "json", f"Data type should be 'json', got {stored['data_type']}"
            
            # Verify JSON can be parsed back
            parsed = json.loads(stored["value"])
            assert parsed == values, f"Parsed JSON should equal original list"
        
        run_async(run_test())


class TestSettingsRoundTrip:
    """
    **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
    
    Tests that settings can be set and retrieved correctly (round-trip).
    """
    
    @given(
        key=setting_keys,
        value=st.integers(min_value=1, max_value=1000)
    )
    @settings(max_examples=100)
    def test_integer_setting_round_trip(self, key: str, value: int):
        """
        **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
        
        Property: Integer settings should survive a set/get round-trip
        """
        async def run_test():
            db = MockAsyncSession()
            
            # Set the setting
            await ConfigService.set_setting(db, key, value)
            
            # Get the setting back
            retrieved = await ConfigService.get_setting(db, key)
            
            # Verify round-trip
            assert retrieved == value, f"Retrieved value {retrieved} should equal original {value}"
        
        run_async(run_test())
    
    @given(
        key=setting_keys,
        value=st.floats(min_value=0.01, max_value=100.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_float_setting_round_trip(self, key: str, value: float):
        """
        **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
        
        Property: Float settings should survive a set/get round-trip
        """
        async def run_test():
            db = MockAsyncSession()
            
            # Set the setting
            await ConfigService.set_setting(db, key, value)
            
            # Get the setting back
            retrieved = await ConfigService.get_setting(db, key)
            
            # Verify round-trip (allow small floating point differences)
            assert abs(retrieved - value) < 0.0001, f"Retrieved value {retrieved} should be close to original {value}"
        
        run_async(run_test())
    
    @given(
        key=setting_keys,
        value=st.booleans()
    )
    @settings(max_examples=100)
    def test_boolean_setting_round_trip(self, key: str, value: bool):
        """
        **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
        
        Property: Boolean settings should survive a set/get round-trip
        """
        async def run_test():
            db = MockAsyncSession()
            
            # Set the setting
            await ConfigService.set_setting(db, key, value)
            
            # Get the setting back
            retrieved = await ConfigService.get_setting(db, key)
            
            # Verify round-trip
            assert retrieved == value, f"Retrieved value {retrieved} should equal original {value}"
        
        run_async(run_test())


class TestSettingsApplyWithoutRestart:
    """
    **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
    
    Tests that settings apply without requiring a restart.
    """
    
    @given(
        key=setting_keys,
        old_value=st.integers(min_value=1, max_value=500),
        new_value=st.integers(min_value=501, max_value=1000)
    )
    @settings(max_examples=100)
    def test_setting_update_applies_immediately(self, key: str, old_value: int, new_value: int):
        """
        **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
        
        Property: Updated settings should be retrievable immediately without restart
        """
        async def run_test():
            db = MockAsyncSession()
            
            # Set initial value
            await ConfigService.set_setting(db, key, old_value)
            
            # Verify initial value
            initial = await ConfigService.get_setting(db, key)
            assert initial == old_value, f"Initial value should be {old_value}"
            
            # Update to new value
            await ConfigService.set_setting(db, key, new_value)
            
            # Verify new value is immediately available (no restart needed)
            updated = await ConfigService.get_setting(db, key)
            assert updated == new_value, f"Updated value should be {new_value}, got {updated}"
        
        run_async(run_test())
    
    @given(
        keys=st.lists(setting_keys, min_size=2, max_size=5, unique=True),
        values=st.lists(st.integers(min_value=1, max_value=1000), min_size=5, max_size=5)
    )
    @settings(max_examples=50)
    def test_multiple_settings_update_independently(self, keys: list, values: list):
        """
        **Feature: lifecycle-trading-system, Property 16: Settings Persistence**
        
        Property: Multiple settings can be updated independently and all apply immediately
        """
        async def run_test():
            db = MockAsyncSession()
            
            # Set multiple settings
            for i, key in enumerate(keys):
                await ConfigService.set_setting(db, key, values[i])
            
            # Verify all settings are retrievable
            for i, key in enumerate(keys):
                retrieved = await ConfigService.get_setting(db, key)
                assert retrieved == values[i], f"Setting {key} should be {values[i]}, got {retrieved}"
            
            # Update one setting
            if keys:
                await ConfigService.set_setting(db, keys[0], values[-1])
                
                # Verify the updated setting
                updated = await ConfigService.get_setting(db, keys[0])
                assert updated == values[-1], f"Updated setting should be {values[-1]}"
                
                # Verify other settings are unchanged
                for i, key in enumerate(keys[1:], 1):
                    retrieved = await ConfigService.get_setting(db, key)
                    assert retrieved == values[i], f"Setting {key} should still be {values[i]}"
        
        run_async(run_test())


class TestSettingsDefaultValues:
    """
    Tests for default value handling when settings don't exist.
    """
    
    @given(
        key=st.text(min_size=5, max_size=20, alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ_"),
        default=st.integers(min_value=1, max_value=1000)
    )
    @settings(max_examples=100)
    def test_nonexistent_setting_returns_default(self, key: str, default: int):
        """
        Property: Non-existent settings should return the provided default value
        """
        async def run_test():
            db = MockAsyncSession()
            
            # Get a setting that doesn't exist
            retrieved = await ConfigService.get_setting(db, key, default)
            
            # Should return the default
            assert retrieved == default, f"Non-existent setting should return default {default}, got {retrieved}"
        
        run_async(run_test())
    
    @given(
        key=st.text(min_size=5, max_size=20, alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ_")
    )
    @settings(max_examples=100)
    def test_nonexistent_setting_returns_none_without_default(self, key: str):
        """
        Property: Non-existent settings without default should return None
        """
        async def run_test():
            db = MockAsyncSession()
            
            # Get a setting that doesn't exist without providing default
            retrieved = await ConfigService.get_setting(db, key)
            
            # Should return None
            assert retrieved is None, f"Non-existent setting without default should return None, got {retrieved}"
        
        run_async(run_test())
