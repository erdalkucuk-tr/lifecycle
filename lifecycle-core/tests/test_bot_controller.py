"""
Property-Based Tests for Bot Controller Service
Tests correctness properties using Hypothesis library.

**Feature: lifecycle-trading-system**
"""

import pytest
import asyncio
import sys
import os
from hypothesis import given, strategies as st, settings

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.bot_controller import (
    BotController, 
    BotStatus,
    get_bot_controller,
    start_bot_for_user,
    stop_bot_for_user,
    is_bot_running_for_user
)


def run_async(coro):
    """Helper to run async code in sync context"""
    return asyncio.run(coro)


class TestBotStartStopPerformance:
    """
    **Feature: lifecycle-trading-system, Property 4: Bot Start/Stop Performance**
    **Validates: Requirements 8.1, 8.2, 8.3**
    
    For any bot start or stop command, the operation SHALL complete and 
    broadcast BOT_STATUS_UPDATE event within 500 milliseconds.
    """
    
    # Performance threshold in milliseconds
    MAX_RESPONSE_TIME_MS = 500
    
    @given(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N'))))
    @settings(max_examples=100)
    def test_bot_start_completes_within_500ms(self, user_id: str):
        """
        **Feature: lifecycle-trading-system, Property 4: Bot Start/Stop Performance**
        
        Property: Bot start operation SHALL complete within 500ms
        """
        async def run_test():
            controller = BotController(user_id)
            
            result = await controller.start(market_type="SPOT")
            
            assert result["success"] is True, \
                f"Bot start should succeed. Error: {result.get('error')}"
            assert result["startup_time_ms"] < self.MAX_RESPONSE_TIME_MS, \
                f"Bot start took {result['startup_time_ms']}ms, should be < {self.MAX_RESPONSE_TIME_MS}ms"
            assert result["is_running"] is True, \
                "Bot should be running after start"
            
            # Cleanup
            await controller.stop()
        
        run_async(run_test())
    
    @given(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N'))))
    @settings(max_examples=100)
    def test_bot_stop_completes_within_500ms(self, user_id: str):
        """
        **Feature: lifecycle-trading-system, Property 4: Bot Start/Stop Performance**
        
        Property: Bot stop operation SHALL complete within 500ms
        """
        async def run_test():
            controller = BotController(user_id)
            
            # First start the bot
            await controller.start(market_type="SPOT")
            
            # Then stop and measure
            result = await controller.stop()
            
            assert result["success"] is True, \
                f"Bot stop should succeed. Error: {result.get('error')}"
            assert result["shutdown_time_ms"] < self.MAX_RESPONSE_TIME_MS, \
                f"Bot stop took {result['shutdown_time_ms']}ms, should be < {self.MAX_RESPONSE_TIME_MS}ms"
            assert result["is_running"] is False, \
                "Bot should not be running after stop"
        
        run_async(run_test())
    
    @given(st.sampled_from(["SPOT", "FUTURES"]))
    @settings(max_examples=100)
    def test_bot_start_with_market_type(self, market_type: str):
        """
        **Feature: lifecycle-trading-system, Property 4: Bot Start/Stop Performance**
        
        Property: Bot start with any valid market type SHALL complete within 500ms
        """
        async def run_test():
            controller = BotController("test_user_market")
            
            result = await controller.start(market_type=market_type)
            
            assert result["success"] is True, \
                f"Bot start should succeed for market type {market_type}"
            assert result["startup_time_ms"] < self.MAX_RESPONSE_TIME_MS, \
                f"Bot start took {result['startup_time_ms']}ms"
            assert result["market_type"] == market_type, \
                f"Market type should be {market_type}, got {result['market_type']}"
            
            # Cleanup
            await controller.stop()
        
        run_async(run_test())
    
    @given(st.integers(min_value=1, max_value=10))
    @settings(max_examples=50)
    def test_repeated_start_stop_performance(self, iterations: int):
        """
        **Feature: lifecycle-trading-system, Property 4: Bot Start/Stop Performance**
        
        Property: Repeated start/stop cycles SHALL each complete within 500ms
        """
        async def run_test():
            controller = BotController("test_user_repeated")
            
            for i in range(iterations):
                # Start
                start_result = await controller.start(market_type="SPOT")
                assert start_result["startup_time_ms"] < self.MAX_RESPONSE_TIME_MS, \
                    f"Start iteration {i+1} took {start_result['startup_time_ms']}ms"
                
                # Stop
                stop_result = await controller.stop()
                assert stop_result["shutdown_time_ms"] < self.MAX_RESPONSE_TIME_MS, \
                    f"Stop iteration {i+1} took {stop_result['shutdown_time_ms']}ms"
        
        run_async(run_test())


class TestBotStatusConsistency:
    """
    Additional property tests for bot status consistency.
    """
    
    @given(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N'))))
    @settings(max_examples=100)
    def test_bot_status_after_start(self, user_id: str):
        """
        Property: After start, bot status should be RUNNING
        """
        async def run_test():
            controller = BotController(user_id)
            
            await controller.start()
            
            assert controller.is_running is True
            assert controller.status == BotStatus.RUNNING
            
            # Cleanup
            await controller.stop()
        
        run_async(run_test())
    
    @given(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N'))))
    @settings(max_examples=100)
    def test_bot_status_after_stop(self, user_id: str):
        """
        Property: After stop, bot status should be STOPPED
        """
        async def run_test():
            controller = BotController(user_id)
            
            await controller.start()
            await controller.stop()
            
            assert controller.is_running is False
            assert controller.status == BotStatus.STOPPED
        
        run_async(run_test())
    
    @given(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N'))))
    @settings(max_examples=100)
    def test_double_start_is_idempotent(self, user_id: str):
        """
        Property: Starting an already running bot should be idempotent
        """
        async def run_test():
            controller = BotController(user_id)
            
            result1 = await controller.start()
            result2 = await controller.start()
            
            assert result1["success"] is True
            assert result2["success"] is True
            assert controller.is_running is True
            
            # Cleanup
            await controller.stop()
        
        run_async(run_test())
    
    @given(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N'))))
    @settings(max_examples=100)
    def test_double_stop_is_idempotent(self, user_id: str):
        """
        Property: Stopping an already stopped bot should be idempotent
        """
        async def run_test():
            controller = BotController(user_id)
            
            await controller.start()
            result1 = await controller.stop()
            result2 = await controller.stop()
            
            assert result1["success"] is True
            assert result2["success"] is True
            assert controller.is_running is False
        
        run_async(run_test())


class TestBotControllerRegistry:
    """
    Tests for the global bot controller registry.
    """
    
    @given(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N'))))
    @settings(max_examples=50)
    def test_get_controller_returns_same_instance(self, user_id: str):
        """
        Property: get_bot_controller should return the same instance for same user
        """
        controller1 = get_bot_controller(user_id)
        controller2 = get_bot_controller(user_id)
        
        assert controller1 is controller2, \
            "Should return same controller instance for same user"
    
    @given(
        st.text(min_size=1, max_size=25, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        st.text(min_size=1, max_size=25, alphabet=st.characters(whitelist_categories=('L', 'N')))
    )
    @settings(max_examples=50)
    def test_different_users_get_different_controllers(self, user1: str, user2: str):
        """
        Property: Different users should get different controller instances
        """
        # Ensure users are different
        if user1 == user2:
            user2 = user2 + "_different"
        
        controller1 = get_bot_controller(user1)
        controller2 = get_bot_controller(user2)
        
        assert controller1 is not controller2, \
            "Different users should get different controller instances"
        assert controller1.user_id == user1
        assert controller2.user_id == user2
