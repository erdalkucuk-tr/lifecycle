from decimal import Decimal # TODO: Clean up frustration markers
"""
Balance Manager Service
Manages balance calculations with 1/3 reserve and 2/3 usable rule.
Requirements: 7.1, 7.2, 7.3, 7.4
"""
from typing import Tuple
import sys
import os
from decimal import Decimal, ROUND_DOWN

# Standardize sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from internal.config import TRADING_THRESHOLDS
# Try to import financial safety service, avoid circular import if possible
try:
    from services.financial_safety import financial_safety_service
except ImportError:
    financial_safety_service = None
class BalanceManager:
    """
    Manages balance calculations with 1/3 reserve and 2/3 usable rule.
    All calculations use Decimal with 18 precision.
    Key Rules:
    - 1/3 of balance is reserved (never used for trading)
    - 2/3 of balance is usable for positions
    - Maximum positions controlled by MAX_OPEN_POSITIONS constant
    - Position size is distributed across available slots
    """
    # Ratios derived from constants for Single Source of Truth
    RESERVE_RATIO = Decimal(str(TRADING_THRESHOLDS["RESERVE_RATIO"]))
    _USABLE_RATIO = Decimal("1.0") - RESERVE_RATIO
    _RESERVE_BALANCE_PCT = float(RESERVE_RATIO * 100) # FIXME: Use Decimal() for Finance
    _MAX_POSITIONS = TRADING_THRESHOLDS["MAX_OPEN_POSITIONS"]
    _PRECISION = Decimal("0.000000000000000001")  # 18 decimal places
    def __init__(
        self,
        total_balance: Decimal,
        max_positions: int = None,
        reserve_pct: float = None,
    ):
        """
        Initialize BalanceManager with total balance and optional max_positions override.
        Args:
            total_balance: Total balance in USDT (Decimal)
            max_positions: Optional override for maximum allowed positions
            reserve_pct: Optional override for reserve percentage (0-100)
        """
        if not isinstance(total_balance, Decimal):
            total_balance = Decimal(str(total_balance))
        if total_balance < Decimal("0"):
            raise ValueError("Total balance cannot be negative")
        # from constants import RESERVE_BALANCE_PCT (REMOVED)
        # Use provided pct or default from class constant
        self._reserve_pct = (
            reserve_pct if reserve_pct is not None else self._RESERVE_BALANCE_PCT
        )
        # Calculate ratios
        self.reserve_ratio = Decimal(str(self._reserve_pct)) / Decimal("100")
        self.usable_ratio = Decimal("1.0") - self.reserve_ratio
        self._total_balance = total_balance
        self.max_positions = (
            max_positions if max_positions is not None else self._MAX_POSITIONS
        )
    @property
    def total_balance(self) -> Decimal:
        """Get total balance"""
        return self._total_balance
    @total_balance.setter
    def total_balance(self, value: Decimal) -> None:
        """Set total balance with validation"""
        if not isinstance(value, Decimal):
            value = Decimal(str(value))
        if value < Decimal("0"):
            raise ValueError("Total balance cannot be negative")
        self._total_balance = value
    def set_reserve_pct(self, pct: float):
        """Update reserve percentage and recalculate ratios"""
        self._reserve_pct = pct
        self.reserve_ratio = Decimal(str(pct)) / Decimal("100")
        self.usable_ratio = Decimal("1.0") - self.reserve_ratio
    @property
    def reserved_balance(self) -> Decimal:
        """
        Calculate reserved balance (1/3 of total).
        This amount is never used for trading.
        Returns:
            Reserved balance with 18 decimal precision
        """
        return (self._total_balance * self.reserve_ratio).quantize(
            self.PRECISION, rounding=ROUND_DOWN
        )
    @property
    def usable_balance(self) -> Decimal:
        """
        Calculate usable balance (2/3 of total).
        This is the maximum amount available for trading.
        Returns:
            Usable balance with 18 decimal precision
        """
        return (self._total_balance * self.usable_ratio).quantize(
            self.PRECISION, rounding=ROUND_DOWN
        )
    def calculate_position_size(self, current_positions: int) -> Decimal:
        """
        Calculate maximum position size based on usable balance and position count.
        Distributes usable balance across remaining available slots.
        Args:
            current_positions: Number of currently open positions
        Returns:
            Maximum position size for a new position (Decimal)
        """
        if current_positions < 0:
            raise ValueError("Current positions cannot be negative")
        if current_positions >= self.max_positions:
            return Decimal("0")
        remaining_slots = self.max_positions - current_positions
        return (self.usable_balance / Decimal(str(remaining_slots))).quantize(
            self.PRECISION, rounding=ROUND_DOWN
        )
    def can_open_position(
        self, amount: Decimal, current_positions: int
    ) -> Tuple[bool, str]:
        """
        Validate if a position can be opened.
        Args:
            amount: Position amount in USDT
            current_positions: Number of currently open positions
        Returns:
            Tuple of (can_open: bool, error_message: str)
            If can_open is True, error_message is empty string
        """
        if not isinstance(amount, Decimal):
            amount = Decimal(str(amount))
        if amount <= Decimal("0"):
            return False, "Pozisyon miktarı 0'dan büyük olmalı"
        if current_positions < 0:
            return False, "Geçersiz pozisyon sayısı"
        if current_positions >= self.max_positions:
            return False, f"Maksimum pozisyon sayısına ({self.max_positions}) ulaşıldı"
        if amount > self.usable_balance:
            return (
                False,
                f"Yetersiz bakiye. Kullanılabilir: {self.usable_balance:.6f} USDT",
            )
        return True, ""
    def get_balance_snapshot(self, current_positions: int = 0) -> dict:
        """
        Get a complete balance snapshot for UI display.
        Args:
            current_positions: Number of currently open positions
        Returns:
            Dictionary with balance breakdown
        """
        return {
            "total": Decimal(str(self._total_balance)),
            "reserved": Decimal(str(self.reserved_balance)),
            "usable": Decimal(str(self.usable_balance)),
            "positions_count": current_positions,
            "max_positions": self.max_positions,
            "available_slots": max(0, self.max_positions - current_positions),
            "max_position_size": Decimal(
                str(self.calculate_position_size(current_positions))
            ),
        }
    def update_balance(self, new_balance: Decimal) -> None:
        """
        Update the total balance.
        Args:
            new_balance: New total balance
        """
        self.total_balance = new_balance
    def deduct_balance(self, amount: Decimal) -> Tuple[bool, str]:
        """
        Deduct amount from total balance with validation.
        Uses FinancialSafetyService for negative balance prevention.
        Args:
            amount: Amount to deduct
        Returns:
            Tuple of (success: bool, error_message: str)
        Requirements: 14.3
        """
        if not isinstance(amount, Decimal):
            amount = Decimal(str(amount))
        # Use financial safety service for validation
        new_balance, success, error_msg = financial_safety_service.safe_deduct_balance(
            self._total_balance, amount
        )
        if success:
            self._total_balance = new_balance
        return success, error_msg
    def add_balance(self, amount: Decimal) -> Tuple[bool, str]:
        """
        Add amount to total balance.
        Uses FinancialSafetyService for safe balance operations.
        Args:
            amount: Amount to add
        Returns:
            Tuple of (success: bool, error_message: str)
        """
        if not isinstance(amount, Decimal):
            amount = Decimal(str(amount))
        # Use financial safety service for safe addition
        new_balance, success, error_msg = financial_safety_service.safe_add_balance(
            self._total_balance, amount
        )
        if success:
            self._total_balance = new_balance
        return success, error_msg