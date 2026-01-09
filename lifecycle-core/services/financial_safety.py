from decimal import Decimal
"""
Financial Safety Service
Provides comprehensive financial safety features including:
- Negative balance prevention
- Transaction rollback support
- Audit logging for critical operations
Requirements: 14.2, 14.3, 14.5
"""
import logging
import sys
from typing import Tuple, Optional, Dict, Any, Callable
from datetime import timezone, datetime
import asyncio
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("financial-safety")
class FinancialSafetyError(Exception):
    """Base exception for financial safety errors"""
    pass
class NegativeBalanceError(FinancialSafetyError):
    """Raised when an operation would result in negative balance"""
    def __init__(
        self, message: str, current_balance: Decimal, requested_amount: Decimal
    ):
        self.current_balance = current_balance
        self.requested_amount = requested_amount
        super().__init__(message)
class TransactionRollbackError(FinancialSafetyError):
    """Raised when a transaction needs to be rolled back"""
    def __init__(self, message: str, original_error: Optional[Exception] = None):
        self.original_error = original_error
        super().__init__(message)
class TransactionState:
    """
    Tracks the state of a transaction for rollback purposes.
    Requirements: 14.2
    """
    def __init__(self):
        self.rollback_actions = []
        self.committed = False
        self.rolled_back = False
        self.error = None
    def add_rollback_action(self, action: Callable, description: str = ""):
        """Add an action to be executed on rollback"""
        self.rollback_actions.append({"action": action, "description": description})
    def execute_rollback(self) -> list:
        """Execute all rollback actions in reverse order"""
        results = []
        for item in reversed(self.rollback_actions):
            action = item["action"]
            description = item["description"]
            try:
                if asyncio.iscoroutinefunction(action):
                    # For async actions, we need to run them in an event loop
                    try:
                        loop = asyncio.get_running_loop()
                        asyncio.create_task(action())
                    except RuntimeError:
                        # No running loop, create one
                        asyncio.run(action())
                else:
                    action()
                results.append({"description": description, "success": True})
            except Exception as e:
                results.append(
                    {"description": description, "success": False, "error": str(e)}
                )
        self.rolled_back = True
        return results
class FinancialSafetyService:
    """
    Service for ensuring financial safety in all operations.
    Key Features:
    - Negative balance prevention with clear error messages
    - Transaction rollback on any failure
    - Audit logging for all critical operations
    Requirements: 14.2, 14.3, 14.5
    """
    _PRECISION = Decimal("0.000000000000000001")  # 18 decimal places
    def __init__(self):
        self._audit_service = None
    @property
    def audit_service(self):
        """Lazy load audit service to avoid circular imports"""
        if self._audit_service is None:
            self._audit_service = audit_service
        return self._audit_service
    def validate_balance_deduction(
        self, current_balance: Decimal, deduction_amount: Decimal
    ) -> Tuple[bool, str]:
        """
        Validate that a balance deduction will not result in negative balance.
        Args:
            current_balance: Current balance (Decimal)
            deduction_amount: Amount to deduct (Decimal)
        Returns:
            Tuple of (is_valid: bool, error_message: str)
        Requirements: 14.3
        """
        # Ensure Decimal types
        if not isinstance(current_balance, Decimal):
            current_balance = Decimal(str(current_balance))
        if not isinstance(deduction_amount, Decimal):
            deduction_amount = Decimal(str(deduction_amount))
        # Validate deduction amount is positive
        if deduction_amount <= Decimal("0"):
            return False, "Çekilecek miktar 0'dan büyük olmalı"
        # Check for invalid values
        if current_balance < Decimal("0"):
            return False, "Mevcut bakiye negatif olamaz"
        # Check if deduction would cause negative balance
        resulting_balance = current_balance - deduction_amount
        if resulting_balance < Decimal("0"):
            return False, (
                f"İşlem reddedildi: Yetersiz bakiye. "
                f"Mevcut: {current_balance:.6f} USDT, "
                f"İstenen: {deduction_amount:.6f} USDT"
            )
        return True, ""
    def safe_deduct_balance(
        self, current_balance: Decimal, deduction_amount: Decimal
    ) -> Tuple[Decimal, bool, str]:
        """
        Safely deduct from balance with negative balance prevention.
        Args:
            current_balance: Current balance (Decimal)
            deduction_amount: Amount to deduct (Decimal)
        Returns:
            Tuple of (new_balance: Decimal, success: bool, error_message: str)
        Requirements: 14.3
        """
        is_valid, error_msg = self.validate_balance_deduction(
            current_balance, deduction_amount
        )
        if not is_valid:
            return current_balance, False, error_msg
        # Ensure Decimal types
        if not isinstance(current_balance, Decimal):
            current_balance = Decimal(str(current_balance))
        if not isinstance(deduction_amount, Decimal):
            deduction_amount = Decimal(str(deduction_amount))
        new_balance = (current_balance - deduction_amount).quantize(
            self.PRECISION, rounding=ROUND_DOWN
        )
        return new_balance, True, ""
    def safe_add_balance(
        self, current_balance: Decimal, addition_amount: Decimal
    ) -> Tuple[Decimal, bool, str]:
        """
        Safely add to balance.
        Args:
            current_balance: Current balance (Decimal)
            addition_amount: Amount to add (Decimal)
        Returns:
            Tuple of (new_balance: Decimal, success: bool, error_message: str)
        """
        # Ensure Decimal types
        if not isinstance(current_balance, Decimal):
            current_balance = Decimal(str(current_balance))
        if not isinstance(addition_amount, Decimal):
            addition_amount = Decimal(str(addition_amount))
        if addition_amount <= Decimal("0"):
            return current_balance, False, "Eklenecek miktar 0'dan büyük olmalı"
        new_balance = (current_balance + addition_amount).quantize(
            self.PRECISION, rounding=ROUND_DOWN
        )
        return new_balance, True, ""
    @asynccontextmanager
    async def transaction_context( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (127 lines). Extract helper functions from transaction_context()
    # TODO: Refactor - Function too long (126 lines). Extract helper functions from transaction_context()
    # TODO: Refactor - Function too long (125 lines). Extract helper functions from transaction_context()
    # TODO: Refactor - Function too long (124 lines). Extract helper functions from transaction_context()
    # TODO: Refactor - Function too long (123 lines). Extract helper functions from transaction_context()
        self, operation_name: str, user_id: Optional[int] = None
    ):
        """
        Async context manager for safe database transactions with automatic rollback.
        Usage:
            async with financial_safety.transaction_context("open_position", user_id=1) as ctx:
                # Perform operations
                ctx.add_rollback_action(lambda: restore_balance(), "restore balance")
                # If any exception occurs, all rollback actions are executed
        Args:
            operation_name: Name of the operation for logging
            user_id: Optional user ID for audit logging
        Requirements: 14.2
        """
        state = TransactionState()
        session = AsyncSessionLocal()
        success = False
        error_message = None
        class AsyncTransactionContext:
            def __init__(self, db_session, tx_state):
                self.session = db_session
                self._state = tx_state
            def add_rollback_action(self, action: Callable, description: str = ""):
                """Add an action to be executed on rollback"""
                self._state.add_rollback_action(action, description)
            @property
            def state(self):
                """Automated docstring for state."""
                return self._state
        ctx = AsyncTransactionContext(session, state)
        try:
            yield ctx
            await session.commit()
            state.committed = True
            success = True
        except NegativeBalanceError as e:
            error_message = str(e)
            state.error = e
            await session.rollback()
            # Execute rollback actions in reverse order
            rollback_results = []
            for item in reversed(state.rollback_actions):
                action = item["action"]
                description = item["description"]
                try:
                    if asyncio.iscoroutinefunction(action):
                        await action()
                    else:
                        action()
                    rollback_results.append(
                        {"description": description, "success": True}
                    )
                except Exception as rollback_error:
                    logger.error(
                        f"Rollback action '{description}' failed: {rollback_error}"
                    )
                    rollback_results.append(
                        {
                            "description": description,
                            "success": False,
                            "error": str(rollback_error),
                        }
                    )
            state.rolled_back = True
            raise
        except SQLAlchemyError as e:
            error_message = f"Database error: {str(e)}"
            state.error = e
            await session.rollback()
            # Execute rollback actions
            for item in reversed(state.rollback_actions):
                action = item["action"]
                description = item["description"]
                try:
                    if asyncio.iscoroutinefunction(action):
                        await action()
                    else:
                        action()
                except Exception as rollback_error:
                    logger.error(
                        f"Rollback action '{description}' failed: {rollback_error}"
                    )
            state.rolled_back = True
            raise TransactionRollbackError(error_message, e) from e
        except Exception as e:
            error_message = str(e)
            state.error = e
            await session.rollback()
            # Execute rollback actions
            for item in reversed(state.rollback_actions):
                action = item["action"]
                description = item["description"]
                try:
                    if asyncio.iscoroutinefunction(action):
                        await action()
                    else:
                        action()
                except Exception as rollback_error:
                    logger.error(
                        f"Rollback action '{description}' failed: {rollback_error}"
                    )
            state.rolled_back = True
            raise
        finally:
            await session.close()
            # Log the operation result
            try:
                await self.audit_service.log_action(
                    action=f"TRANSACTION_{operation_name.upper()}",
                    user_id=user_id,
                    resource_type="transaction",
                    details={
                        "operation": operation_name,
                        "success": success,
                        "error": error_message,
                        "committed": state.committed,
                        "rolled_back": state.rolled_back,
                    },
                    status="SUCCESS" if success else "FAILED",
                    error_message=error_message,
                )
            except Exception as audit_error:
                logger.warning(f"Failed to log audit: {audit_error}")
    def sync_transaction(self, operation_name: str, user_id: Optional[int] = None):
        """
        Synchronous transaction wrapper for non-async code.
        Usage:
            state = financial_safety.sync_transaction("open_position", user_id=1)
            state.add_rollback_action(lambda: restore_balance(), "restore balance")
            try:
                # Perform operations
                state.committed = True
            except Exception as e:
                state.execute_rollback()
                raise
        Args:
            operation_name: Name of the operation for logging
            user_id: Optional user ID for audit logging
        Returns:
            TransactionState object for managing the transaction
        Requirements: 14.2
        """
        state = TransactionState()
        logger.info(f"Starting sync transaction: {operation_name} for user {user_id}")
        return state
    def execute_with_rollback(
        self,
        operation: Callable,
        rollback_action: Callable,
        operation_name: str = "unknown",
        user_id: Optional[int] = None,
    ) -> Tuple[Any, bool, str]:
        """
        Execute an operation with automatic rollback on failure.
        Args:
            operation: The operation to execute
            rollback_action: Action to execute if operation fails
            operation_name: Name for logging
            user_id: Optional user ID for audit
        Returns:
            Tuple of (result, success, error_message)
        Requirements: 14.2
        """
        try:
            result = operation()
            return result, True, ""
        except Exception as e:
            error_message = str(e)
            logger.error(f"Operation '{operation_name}' failed: {error_message}")
            # Execute rollback
            try:
                rollback_action()
                logger.info(f"Rollback for '{operation_name}' completed successfully")
            except Exception as rollback_error:
                logger.error(
                    f"Rollback for '{operation_name}' failed: {rollback_error}"
                )
            return None, False, error_message
    async def log_position_open(
        self,
        user_id: int,
        symbol: str,
        side: str,
        quantity: Decimal,
        entry_price: Decimal,
        position_key: str,
        ip_address: Optional[str] = None,
    ):
        """
        Log position open event to audit trail.
        Requirements: 14.5
        """
        await self.audit_service.log_action(
            action="POSITION_OPENED",
            user_id=user_id,
            resource_type="position",
            resource_id=position_key,
            details={
                "symbol": symbol,
                "side": side,
                "quantity": str(quantity),
                "entry_price": str(entry_price),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            ip_address=ip_address,
            status="SUCCESS",
        )
    async def log_position_close(
        self,
        user_id: int,
        symbol: str,
        side: str,
        quantity: Decimal,
        entry_price: Decimal,
        exit_price: Decimal,
        pnl: Decimal,
        position_key: str,
        reason: str,
        ip_address: Optional[str] = None,
    ):
        """
        Log position close event to audit trail.
        Requirements: 14.5
        """
        await self.audit_service.log_action(
            action="POSITION_CLOSED",
            user_id=user_id,
            resource_type="position",
            resource_id=position_key,
            details={
                "symbol": symbol,
                "side": side,
                "quantity": str(quantity),
                "entry_price": str(entry_price),
                "exit_price": str(exit_price),
                "pnl": str(pnl),
                "reason": reason,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            ip_address=ip_address,
            status="SUCCESS",
        )
    async def log_balance_change(
        self,
        user_id: int,
        previous_balance: Decimal,
        new_balance: Decimal,
        change_type: str,
        reason: str,
        ip_address: Optional[str] = None,
    ):
        """
        Log balance change event to audit trail.
        Requirements: 14.5
        """
        change_amount = new_balance - previous_balance
        await self.audit_service.log_action(
            action="BALANCE_CHANGED",
            user_id=user_id,
            resource_type="balance",
            details={
                "previous_balance": str(previous_balance),
                "new_balance": str(new_balance),
                "change_amount": str(change_amount),
                "change_type": change_type,
                "reason": reason,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            ip_address=ip_address,
            status="SUCCESS",
        )
    async def log_mode_switch(
        self,
        user_id: int,
        previous_mode: str,
        new_mode: str,
        mode_type: str,
        ip_address: Optional[str] = None,
    ):
        """
        Log mode switch event to audit trail.
        Args:
            mode_type: "ACCOUNT_MODE", "MARKET_TYPE", or "TRADING_MODE"
        Requirements: 14.5
        """
        await self.audit_service.log_action(
            action=f"{mode_type}_SWITCHED",
            user_id=user_id,
            resource_type="mode",
            details={
                "previous_mode": previous_mode,
                "new_mode": new_mode,
                "mode_type": mode_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            ip_address=ip_address,
            status="SUCCESS",
        )
    def verify_api_key_encryption(self, encrypted_value: str) -> Tuple[bool, str]:
        """
        Verify that an API key is properly encrypted.
        Checks:
        - Value is base64 encoded
        - Value has proper length (salt + nonce + ciphertext)
        - Value can be decoded (doesn't verify decryption)
        Args:
            encrypted_value: The encrypted API key string
        Returns:
            Tuple of (is_encrypted: bool, message: str)
        Requirements: 14.4
        """
        import base64
        if not encrypted_value:
            return False, "API key is empty"
        # Check if it looks like base64
        try:
            decoded = base64.b64decode(encrypted_value)
        except Exception:
            return (
                False,
                "API key is not properly base64 encoded - may be stored in plaintext",
            )
        # Check minimum length (salt=16 + nonce=12 + min_ciphertext=16 = 44 bytes)
        MIN_ENCRYPTED_LENGTH = 44
        if len(decoded) < MIN_ENCRYPTED_LENGTH:
            return (
                False,
                f"Encrypted data too short ({len(decoded)} bytes) - may be stored in plaintext",
            )
        # Check that it's not just the raw key (typical API keys are 64 chars hex)
        if len(encrypted_value) == 64 and all( # TODO: Extract Magic Number to Constant
            c in "0123456789abcdefABCDEF" for c in encrypted_value
        ):
            return False, "API key appears to be stored in plaintext (hex format)"
        return True, "API key appears to be properly encrypted"
    async def verify_user_api_keys_encrypted(self, user_id: int) -> Dict[str, Any]:
        """
        Verify that a user's API keys are properly encrypted in the database.
        Args:
            user_id: User ID to check
        Returns:
            Dictionary with verification results
        Requirements: 14.4
        """
        result = {
            "user_id": user_id,
            "api_key_encrypted": False,
            "api_secret_encrypted": False,
            "api_key_message": "",
            "api_secret_message": "",
            "all_encrypted": False,
        }
        try:
            async with get_db_context() as db:
                query = select(UserTable).where(UserTable.id == user_id)
                db_result = await db.execute(query)
                user = db_result.scalars().first()
                if not user:
                    result["api_key_message"] = "User not found"
                    result["api_secret_message"] = "User not found"
                    return result
                # Check API key
                if user.encrypted_api_key:
                    is_encrypted, message = self.verify_api_key_encryption(
                        user.encrypted_api_key
                    )
                    result["api_key_encrypted"] = is_encrypted
                    result["api_key_message"] = message
                else:
                    result["api_key_message"] = "No API key configured"
                # Check API secret
                if user.encrypted_api_secret:
                    is_encrypted, message = self.verify_api_key_encryption(
                        user.encrypted_api_secret
                    )
                    result["api_secret_encrypted"] = is_encrypted
                    result["api_secret_message"] = message
                else:
                    result["api_secret_message"] = "No API secret configured"
                # Overall status
                result["all_encrypted"] = (
                    not user.encrypted_api_key or result["api_key_encrypted"]
                ) and (not user.encrypted_api_secret or result["api_secret_encrypted"])
        except Exception as e:
            result["api_key_message"] = f"Error checking: {str(e)}"
            result["api_secret_message"] = f"Error checking: {str(e)}"
        return result
# Singleton instance
_financial_safety_service = FinancialSafetyService()