"""
Balance Manager Service
Manages balance calculations with 1/3 reserve and 2/3 usable rule.
All calculations use Decimal with 18 precision for financial safety.

Requirements: 7.1, 7.2, 7.3, 7.4
"""

from decimal import Decimal, ROUND_DOWN
from typing import Tuple

# Import constants
from constants import MAX_OPEN_POSITIONS, RESERVE_BALANCE_PCT, USABLE_BALANCE_PCT


class BalanceManager:
    """
    Manages balance calculations with 1/3 reserve and 2/3 usable rule.
    All calculations use Decimal with 18 precision.
    
    Key Rules:
    - 1/3 of balance is reserved (never used for trading)
    - 2/3 of balance is usable for positions
    - Maximum 10 simultaneous positions
    - Position size is distributed across available slots
    """
    
    # Precise ratios using Decimal for accuracy
    RESERVE_RATIO = Decimal("0.333333333333333333")  # 1/3
    USABLE_RATIO = Decimal("0.666666666666666667")   # 2/3
    MAX_POSITIONS = MAX_OPEN_POSITIONS  # 10 from constants
    PRECISION = Decimal("0.000000000000000001")  # 18 decimal places
    
    def __init__(self, total_balance: Decimal):
        """
        Initialize BalanceManager with total balance.
        
        Args:
            total_balance: Total balance in USDT (Decimal)
        """
        if not isinstance(total_balance, Decimal):
            total_balance = Decimal(str(total_balance))
        
        if total_balance < Decimal("0"):
            raise ValueError("Total balance cannot be negative")
        
        self._total_balance = total_balance
    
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
    
    @property
    def reserved_balance(self) -> Decimal:
        """
        Calculate reserved balance (1/3 of total).
        This amount is never used for trading.
        
        Returns:
            Reserved balance with 18 decimal precision
        """
        return (self._total_balance * self.RESERVE_RATIO).quantize(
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
        return (self._total_balance * self.USABLE_RATIO).quantize(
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
        
        if current_positions >= self.MAX_POSITIONS:
            return Decimal("0")
        
        remaining_slots = self.MAX_POSITIONS - current_positions
        return (self.usable_balance / Decimal(str(remaining_slots))).quantize(
            self.PRECISION, rounding=ROUND_DOWN
        )
    
    def can_open_position(
        self, 
        amount: Decimal, 
        current_positions: int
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
        
        if current_positions >= self.MAX_POSITIONS:
            return False, f"Maksimum pozisyon sayısına ({self.MAX_POSITIONS}) ulaşıldı"
        
        if amount > self.usable_balance:
            return False, f"Yetersiz bakiye. Kullanılabilir: {self.usable_balance:.6f} USDT"
        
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
            "total": float(self._total_balance),
            "reserved": float(self.reserved_balance),
            "usable": float(self.usable_balance),
            "positions_count": current_positions,
            "max_positions": self.MAX_POSITIONS,
            "available_slots": max(0, self.MAX_POSITIONS - current_positions),
            "max_position_size": float(self.calculate_position_size(current_positions))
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
        from services.financial_safety import financial_safety_service
        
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
        from services.financial_safety import financial_safety_service
        
        if not isinstance(amount, Decimal):
            amount = Decimal(str(amount))
        
        # Use financial safety service for safe addition
        new_balance, success, error_msg = financial_safety_service.safe_add_balance(
            self._total_balance, amount
        )
        
        if success:
            self._total_balance = new_balance
        
        return success, error_msg
