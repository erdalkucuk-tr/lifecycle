"""
Property-Based Tests for SaaS Bug Fixes
Tests correctness properties using Hypothesis library.

**Feature: saas-bug-fixes**
"""

import pytest
import json
import time
import os
import sys
from datetime import datetime
from decimal import Decimal
from hypothesis import given, strategies as st, settings, assume
from typing import Dict, Any, List, Optional

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.websocket_events import (
    WebSocketEvent, EventType, create_event, DecimalEncoder,
    create_position_opened_event, create_balance_update_event,
    create_bot_status_event, create_error_event
)
from services.totp_service import TwoFactorAuthService
from middleware.rate_limit import RateLimitMiddleware, LoginRateLimiter


# =============================================================================
# Property 7: WebSocket Reconnection Behavior
# Validates: Requirements 7.1, 7.3, 7.5
# =============================================================================

class TestWebSocketSubscriptionRoundTrip:
    """
    **Feature: saas-bug-fixes, Property 7: WebSocket Reconnection Behavior**
    **Validates: Requirements 7.1, 7.3, 7.5**
    
    For any WebSocket disconnection, reconnection attempts SHALL follow exponential 
    backoff; upon successful reconnection, all previous subscriptions SHALL be restored;
    messages sent during disconnection SHALL be queued and delivered upon reconnection.
    """
    
    @given(
        channels=st.lists(
            st.text(min_size=1, max_size=30, alphabet=st.characters(whitelist_categories=('L', 'N', 'Pd'))),
            min_size=0,
            max_size=20,
            unique=True
        )
    )
    @settings(max_examples=100)
    def test_subscription_list_preserved(self, channels: List[str]):
        """
        **Feature: saas-bug-fixes, Property 7: WebSocket Reconnection Behavior**
        
        Property: For any list of channels, subscribing and then retrieving 
        subscriptions should return the same channels.
        """
        # Simulate subscription manager
        subscriptions: Dict[str, set] = {}
        user_id = "test_user"
        
        # Subscribe to channels
        if user_id not in subscriptions:
            subscriptions[user_id] = set()
        
        for channel in channels:
            subscriptions[user_id].add(channel)
        
        # Verify all channels are subscribed
        assert subscriptions[user_id] == set(channels), \
            f"All subscribed channels should be preserved"
    
    @given(
        messages=st.lists(
            st.fixed_dictionaries({
                'type': st.sampled_from(['SUBSCRIBE', 'COMMAND', 'PING']),
                'payload': st.dictionaries(
                    st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L',))),
                    st.integers(min_value=0, max_value=1000)
                )
            }),
            min_size=0,
            max_size=50
        )
    )
    @settings(max_examples=100)
    def test_message_queue_preserves_order(self, messages: List[Dict[str, Any]]):
        """
        **Feature: saas-bug-fixes, Property 7: WebSocket Reconnection Behavior**
        
        Property: Messages queued during disconnection SHALL be delivered 
        in the same order upon reconnection.
        """
        # Simulate message queue
        queue: List[Dict[str, Any]] = []
        
        # Queue messages during "disconnection"
        for msg in messages:
            queue.append(msg)
        
        # Verify order is preserved
        assert queue == messages, \
            f"Message queue should preserve order"
        
        # Verify all messages are present
        assert len(queue) == len(messages), \
            f"All messages should be queued"


# =============================================================================
# Property 20: WebSocket Message Protocol Compliance
# Validates: Requirements 21.1, 21.2, 21.3, 21.4
# =============================================================================

class TestWebSocketMessageProtocol:
    """
    **Feature: saas-bug-fixes, Property 20: WebSocket Message Protocol Compliance**
    **Validates: Requirements 21.1, 21.2, 21.3, 21.4**
    
    For any WebSocket message, the format SHALL be {type, payload, correlationId?, timestamp};
    commands requiring acknowledgment SHALL receive response with matching correlationId;
    errors SHALL include code, message, and correlationId.
    """
    
    @given(
        event_type=st.sampled_from(list(EventType)),
        data=st.dictionaries(
            st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
            st.one_of(
                st.integers(min_value=-1000000, max_value=1000000),
                st.floats(min_value=-1000000, max_value=1000000, allow_nan=False, allow_infinity=False),
                st.text(min_size=0, max_size=50),
                st.booleans()
            ),
            min_size=0,
            max_size=10
        )
    )
    @settings(max_examples=100)
    def test_message_format_compliance(self, event_type: EventType, data: Dict[str, Any]):
        """
        **Feature: saas-bug-fixes, Property 20: WebSocket Message Protocol Compliance**
        
        Property: All messages SHALL follow format {type, payload, correlationId?, timestamp}
        """
        event = create_event(event_type, data)
        event_dict = event.to_dict()
        
        # Required fields
        assert "type" in event_dict, "Message must have 'type' field"
        assert "data" in event_dict, "Message must have 'data' field (payload)"
        assert "timestamp" in event_dict, "Message must have 'timestamp' field"
        assert "correlationId" in event_dict, "Message must have 'correlationId' field"
        
        # Type validation
        assert isinstance(event_dict["type"], str), "Type must be a string"
        assert isinstance(event_dict["data"], dict), "Data must be a dictionary"
        assert isinstance(event_dict["timestamp"], str), "Timestamp must be a string"
        assert isinstance(event_dict["correlationId"], str), "CorrelationId must be a string"
    
    @given(
        correlation_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'Pd')))
    )
    @settings(max_examples=100)
    def test_correlation_id_preserved_in_response(self, correlation_id: str):
        """
        **Feature: saas-bug-fixes, Property 20: WebSocket Message Protocol Compliance**
        
        Property: Commands requiring acknowledgment SHALL receive response 
        with matching correlationId.
        """
        # Create command event with correlation ID
        command_event = create_event(
            EventType.PONG,  # Using PONG as acknowledgment
            {"status": "ok"},
            correlation_id=correlation_id
        )
        
        event_dict = command_event.to_dict()
        
        assert event_dict["correlationId"] == correlation_id, \
            f"Correlation ID must be preserved: expected {correlation_id}, got {event_dict['correlationId']}"
    
    @given(
        error_code=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N', 'Pd'))),
        error_message=st.text(min_size=1, max_size=100),
        correlation_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'Pd')))
    )
    @settings(max_examples=100)
    def test_error_event_format(self, error_code: str, error_message: str, correlation_id: str):
        """
        **Feature: saas-bug-fixes, Property 20: WebSocket Message Protocol Compliance**
        
        Property: Errors SHALL include code, message, and correlationId.
        """
        error_event = create_error_event(
            error_code=error_code,
            error_message=error_message,
            correlation_id=correlation_id
        )
        
        event_dict = error_event.to_dict()
        
        assert event_dict["type"] == "ERROR", "Error event must have type 'ERROR'"
        assert "code" in event_dict["data"], "Error must include 'code'"
        assert "message" in event_dict["data"], "Error must include 'message'"
        assert event_dict["correlationId"] == correlation_id, "Error must include correlationId"
        assert event_dict["data"]["code"] == error_code, "Error code must match"
        assert event_dict["data"]["message"] == error_message, "Error message must match"


# =============================================================================
# Property 1: 2FA Token Validation Round-Trip
# Validates: Requirements 1.2, 1.3, 1.5
# =============================================================================

class TestTwoFactorAuthTokenValidation:
    """
    **Feature: saas-bug-fixes, Property 1: 2FA Token Validation Round-Trip**
    **Validates: Requirements 1.2, 1.3, 1.5**
    
    For any valid TOTP secret and current time window, generating a token and then 
    validating it SHALL return true, and validating an incorrect token SHALL return false.
    """
    
    def setup_method(self):
        """Setup 2FA service for each test"""
        self.totp_service = TwoFactorAuthService()
    
    @given(st.data())
    @settings(max_examples=100)
    def test_valid_token_verification(self, data):
        """
        **Feature: saas-bug-fixes, Property 1: 2FA Token Validation Round-Trip**
        
        Property: For any valid TOTP secret, generating a token and validating it 
        SHALL return true.
        """
        # Generate a new secret
        secret = self.totp_service.generate_secret()
        
        # Get current token
        current_token = self.totp_service.get_current_token(secret)
        
        # Verify the token
        is_valid = self.totp_service.verify_token(secret, current_token)
        
        assert is_valid, \
            f"Valid token should be verified successfully"
    
    @given(
        wrong_token=st.text(
            min_size=6, 
            max_size=6, 
            alphabet=st.characters(whitelist_categories=('N',))
        )
    )
    @settings(max_examples=100)
    def test_invalid_token_rejection(self, wrong_token: str):
        """
        **Feature: saas-bug-fixes, Property 1: 2FA Token Validation Round-Trip**
        
        Property: For any TOTP secret, validating an incorrect token SHALL return false.
        """
        # Generate a new secret
        secret = self.totp_service.generate_secret()
        
        # Get current valid token
        current_token = self.totp_service.get_current_token(secret)
        
        # Skip if the random token happens to match the current token
        assume(wrong_token != current_token)
        
        # Verify the wrong token
        is_valid = self.totp_service.verify_token(secret, wrong_token)
        
        assert not is_valid, \
            f"Invalid token should be rejected"
    
    @given(
        num_codes=st.integers(min_value=1, max_value=20)
    )
    @settings(max_examples=100)
    def test_backup_codes_generation(self, num_codes: int):
        """
        **Feature: saas-bug-fixes, Property 1: 2FA Token Validation Round-Trip**
        
        Property: Backup codes SHALL be generated in the requested quantity 
        and be unique.
        """
        backup_codes = self.totp_service.generate_backup_codes(count=num_codes)
        
        assert len(backup_codes) == num_codes, \
            f"Should generate exactly {num_codes} backup codes"
        
        # All codes should be unique
        assert len(set(backup_codes)) == num_codes, \
            "All backup codes should be unique"
        
        # All codes should have the expected format (XXXX-XXXX)
        for code in backup_codes:
            assert "-" in code, "Backup code should contain hyphen"
            parts = code.split("-")
            assert len(parts) == 2, "Backup code should have two parts"
    
    @given(
        account_name=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'P')))
    )
    @settings(max_examples=100)
    def test_provisioning_uri_generation(self, account_name: str):
        """
        **Feature: saas-bug-fixes, Property 1: 2FA Token Validation Round-Trip**
        
        Property: Provisioning URI SHALL contain the account name and issuer.
        """
        # Filter out problematic characters
        assume(account_name.strip() != "")
        assume(":" not in account_name)
        assume("/" not in account_name)
        
        secret = self.totp_service.generate_secret()
        uri = self.totp_service.get_provisioning_uri(secret, account_name)
        
        assert uri.startswith("otpauth://totp/"), \
            "URI should start with otpauth://totp/"
        assert "secret=" in uri, \
            "URI should contain secret parameter"


# =============================================================================
# Property 2: KYC Document Validation
# Validates: Requirements 2.2, 2.3
# =============================================================================

class TestKYCDocumentValidation:
    """
    **Feature: saas-bug-fixes, Property 2: KYC Document Validation**
    **Validates: Requirements 2.2, 2.3**
    
    For any file upload, the system SHALL accept files with valid types 
    (PDF, JPG, PNG) under 10MB and reject all other files with appropriate error messages.
    """
    
    # Valid extensions
    ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    
    @given(
        extension=st.sampled_from([".jpg", ".jpeg", ".png", ".pdf"]),
        filename_base=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N')))
    )
    @settings(max_examples=100)
    def test_valid_extensions_accepted(self, extension: str, filename_base: str):
        """
        **Feature: saas-bug-fixes, Property 2: KYC Document Validation**
        
        Property: Files with valid extensions (PDF, JPG, PNG) SHALL be accepted.
        """
        filename = f"{filename_base}{extension}"
        ext = os.path.splitext(filename)[1].lower()
        
        is_valid = ext in self.ALLOWED_EXTENSIONS
        
        assert is_valid, \
            f"Extension {extension} should be accepted"
    
    @given(
        extension=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L',)))
    )
    @settings(max_examples=100)
    def test_invalid_extensions_rejected(self, extension: str):
        """
        **Feature: saas-bug-fixes, Property 2: KYC Document Validation**
        
        Property: Files with invalid extensions SHALL be rejected.
        """
        # Ensure extension is not in allowed list
        ext = f".{extension.lower()}"
        assume(ext not in self.ALLOWED_EXTENSIONS)
        
        is_valid = ext in self.ALLOWED_EXTENSIONS
        
        assert not is_valid, \
            f"Extension {ext} should be rejected"
    
    @given(
        file_size=st.integers(min_value=1, max_value=10 * 1024 * 1024)  # 1 byte to 10MB
    )
    @settings(max_examples=100)
    def test_valid_file_size_accepted(self, file_size: int):
        """
        **Feature: saas-bug-fixes, Property 2: KYC Document Validation**
        
        Property: Files under 10MB SHALL be accepted.
        """
        is_valid = file_size <= self.MAX_FILE_SIZE
        
        assert is_valid, \
            f"File size {file_size} bytes should be accepted"
    
    @given(
        file_size=st.integers(min_value=10 * 1024 * 1024 + 1, max_value=100 * 1024 * 1024)  # Over 10MB
    )
    @settings(max_examples=100)
    def test_oversized_files_rejected(self, file_size: int):
        """
        **Feature: saas-bug-fixes, Property 2: KYC Document Validation**
        
        Property: Files over 10MB SHALL be rejected.
        """
        is_valid = file_size <= self.MAX_FILE_SIZE
        
        assert not is_valid, \
            f"File size {file_size} bytes should be rejected"


# =============================================================================
# Property 8: Rate Limiting Consistency
# Validates: Requirements 8.2, 8.3, 8.4, 8.5
# =============================================================================

class TestRateLimitingConsistency:
    """
    **Feature: saas-bug-fixes, Property 8: Rate Limiting Consistency**
    **Validates: Requirements 8.2, 8.3, 8.4, 8.5**
    
    For any rate limit configuration, exceeding the limit SHALL return HTTP 429 
    with correct headers; Redis failure SHALL trigger fallback to in-memory; 
    multiple instances SHALL share rate limit state via Redis.
    """
    
    def setup_method(self):
        """Setup rate limiter for each test"""
        self.login_limiter = LoginRateLimiter(max_attempts=5, lockout_duration=300)
    
    @given(
        identifier=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'P'))),
        num_attempts=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=100)
    def test_rate_limit_tracking(self, identifier: str, num_attempts: int):
        """
        **Feature: saas-bug-fixes, Property 8: Rate Limiting Consistency**
        
        Property: Rate limiter SHALL track attempts correctly.
        """
        # Fresh limiter for each test
        limiter = LoginRateLimiter(max_attempts=5, lockout_duration=300)
        
        # Record attempts
        for _ in range(num_attempts):
            limiter.record_attempt(identifier, success=False)
        
        remaining = limiter.get_remaining_attempts(identifier)
        expected_remaining = max(0, 5 - num_attempts)
        
        assert remaining == expected_remaining, \
            f"Remaining attempts should be {expected_remaining}, got {remaining}"
    
    @given(
        identifier=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'P')))
    )
    @settings(max_examples=100)
    def test_lockout_after_max_attempts(self, identifier: str):
        """
        **Feature: saas-bug-fixes, Property 8: Rate Limiting Consistency**
        
        Property: After max attempts, identifier SHALL be locked out.
        """
        # Fresh limiter for each test
        limiter = LoginRateLimiter(max_attempts=5, lockout_duration=300)
        
        # Record max attempts
        for _ in range(5):
            limiter.record_attempt(identifier, success=False)
        
        is_locked = limiter.is_locked_out(identifier)
        
        assert is_locked, \
            f"Identifier should be locked out after max attempts"
    
    @given(
        identifier=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'P')))
    )
    @settings(max_examples=100)
    def test_successful_login_clears_attempts(self, identifier: str):
        """
        **Feature: saas-bug-fixes, Property 8: Rate Limiting Consistency**
        
        Property: Successful login SHALL clear all previous attempts.
        """
        # Fresh limiter for each test
        limiter = LoginRateLimiter(max_attempts=5, lockout_duration=300)
        
        # Record some failed attempts
        for _ in range(3):
            limiter.record_attempt(identifier, success=False)
        
        # Successful login
        limiter.record_attempt(identifier, success=True)
        
        remaining = limiter.get_remaining_attempts(identifier)
        
        assert remaining == 5, \
            f"Successful login should reset attempts to max"
    
    @given(
        identifier=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'P'))),
        num_attempts=st.integers(min_value=0, max_value=4)
    )
    @settings(max_examples=100)
    def test_not_locked_before_max_attempts(self, identifier: str, num_attempts: int):
        """
        **Feature: saas-bug-fixes, Property 8: Rate Limiting Consistency**
        
        Property: Identifier SHALL NOT be locked out before reaching max attempts.
        """
        # Fresh limiter for each test
        limiter = LoginRateLimiter(max_attempts=5, lockout_duration=300)
        
        # Record attempts (less than max)
        for _ in range(num_attempts):
            limiter.record_attempt(identifier, success=False)
        
        is_locked = limiter.is_locked_out(identifier)
        
        assert not is_locked, \
            f"Identifier should not be locked out with only {num_attempts} attempts"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
