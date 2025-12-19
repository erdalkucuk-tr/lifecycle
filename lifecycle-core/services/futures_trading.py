"""
Futures Trading Service
Implements futures-specific trading logic with leverage and liquidation management.

Requirements: 3.1, 3.3, 3.4, 3.5, 3.6
"""

import logging
from decimal import Decimal, ROUND_DOWN
from typing import Dict, Optional, Tuple
from datetime import datetime

from models import OrderSide, MarketType, PaperPosition
from constants import FUTURES_DEFAULT_LEVERAGE, MAX_OPEN_POSITIONS

logger = logging.getLogger("futures-trading")


class FuturesCalculator:
    """
    Calculates futures-specific values like liquidation price, margin, and PnL.
    All calculations use Decimal with 18 precision for financial safety.
    
    Requirements: 3.3, 3.4 - Apply leverage and calculate liquidation prices
    """
    
    PRECISION = Decimal("0.000000000000000001")  # 18 decimal places
    
    # Maintenance margin rate (Binance standard for most pairs)
    # This is simplified - real exchanges have tiered rates
    MAINTENANCE_MARGIN_RATE = Decimal("0.004")  # 0.4%
    
    @staticmethod
    def calculate_margin(
        quantity: Decimal,
        entry_price: Decimal,
        leverage: int
    ) -> Decimal:
        """
        Calculate required margin for a futures position.
        
        Margin = (Quantity * Entry Price) / Leverage
        
        Args:
            quantity: Position quantity
            entry_price: Entry price
            leverage: Leverage multiplier (e.g., 125)
            
        Returns:
            Required margin in USDT
        """
        if leverage <= 0:
            raise ValueError("Leverage must be positive")
        
        notional_value = quantity * entry_price
        margin = notional_value / Decimal(str(leverage))
        
        return margin.quantize(FuturesCalculator.PRECISION, rounding=ROUND_DOWN)
    
    @staticmethod
    def calculate_liquidation_price(
        entry_price: Decimal,
        leverage: int,
        side: OrderSide,
        maintenance_margin_rate: Decimal = None
    ) -> Decimal:
        """
        Calculate liquidation price for a futures position.
        
        For LONG: Liquidation Price = Entry Price * (1 - 1/Leverage + MMR)
        For SHORT: Liquidation Price = Entry Price * (1 + 1/Leverage - MMR)
        
        Where MMR = Maintenance Margin Rate
        
        Args:
            entry_price: Position entry price
            leverage: Leverage multiplier
            side: OrderSide.BUY (LONG) or OrderSide.SELL (SHORT)
            maintenance_margin_rate: Optional custom MMR
            
        Returns:
            Liquidation price
            
        Requirements: 3.3, 3.4
        """
        if leverage <= 0:
            raise ValueError("Leverage must be positive")
        
        mmr = maintenance_margin_rate or FuturesCalculator.MAINTENANCE_MARGIN_RATE
        leverage_factor = Decimal("1") / Decimal(str(leverage))
        
        if side == OrderSide.BUY:
            # LONG position - liquidated when price drops
            liquidation_price = entry_price * (Decimal("1") - leverage_factor + mmr)
        else:
            # SHORT position - liquidated when price rises
            liquidation_price = entry_price * (Decimal("1") + leverage_factor - mmr)
        
        return liquidation_price.quantize(FuturesCalculator.PRECISION, rounding=ROUND_DOWN)
    
    @staticmethod
    def calculate_unrealized_pnl(
        quantity: Decimal,
        entry_price: Decimal,
        current_price: Decimal,
        side: OrderSide
    ) -> Decimal:
        """
        Calculate unrealized PnL for a futures position.
        
        For LONG: PnL = (Current Price - Entry Price) * Quantity
        For SHORT: PnL = (Entry Price - Current Price) * Quantity
        
        Args:
            quantity: Position quantity
            entry_price: Entry price
            current_price: Current market price
            side: Position side
            
        Returns:
            Unrealized PnL in USDT
        """
        if side == OrderSide.BUY:
            pnl = (current_price - entry_price) * quantity
        else:
            pnl = (entry_price - current_price) * quantity
        
        return pnl.quantize(FuturesCalculator.PRECISION, rounding=ROUND_DOWN)
    
    @staticmethod
    def calculate_roe(
        unrealized_pnl: Decimal,
        margin: Decimal
    ) -> Decimal:
        """
        Calculate Return on Equity (ROE) percentage.
        
        ROE = (Unrealized PnL / Margin) * 100
        
        Args:
            unrealized_pnl: Current unrealized PnL
            margin: Initial margin
            
        Returns:
            ROE as percentage
        """
        if margin == Decimal("0"):
            return Decimal("0")
        
        roe = (unrealized_pnl / margin) * Decimal("100")
        return roe.quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    
    @staticmethod
    def is_approaching_liquidation(
        current_price: Decimal,
        liquidation_price: Decimal,
        side: OrderSide,
        threshold_pct: Decimal = Decimal("5")
    ) -> Tuple[bool, Decimal]:
        """
        Check if position is approaching liquidation.
        
        Args:
            current_price: Current market price
            liquidation_price: Position liquidation price
            side: Position side
            threshold_pct: Warning threshold percentage (default 5%)
            
        Returns:
            Tuple of (is_approaching: bool, distance_pct: Decimal)
            
        Requirements: 3.4, 3.6
        """
        if liquidation_price <= Decimal("0"):
            return False, Decimal("100")
        
        if side == OrderSide.BUY:
            # LONG - liquidation is below current price
            distance = current_price - liquidation_price
            distance_pct = (distance / current_price) * Decimal("100")
        else:
            # SHORT - liquidation is above current price
            distance = liquidation_price - current_price
            distance_pct = (distance / current_price) * Decimal("100")
        
        is_approaching = distance_pct <= threshold_pct
        
        return is_approaching, distance_pct.quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    
    @staticmethod
    def should_close_before_liquidation(
        current_price: Decimal,
        liquidation_price: Decimal,
        side: OrderSide,
        safety_margin_pct: Decimal = Decimal("2")
    ) -> bool:
        """
        Determine if position should be closed to avoid liquidation.
        
        Args:
            current_price: Current market price
            liquidation_price: Position liquidation price
            side: Position side
            safety_margin_pct: Safety margin percentage (default 2%)
            
        Returns:
            True if position should be closed
            
        Requirements: 3.4
        """
        is_approaching, distance_pct = FuturesCalculator.is_approaching_liquidation(
            current_price, liquidation_price, side, safety_margin_pct
        )
        
        return is_approaching


class FuturesPositionManager:
    """
    Manages futures positions with liquidation monitoring.
    
    Requirements: 3.4, 3.5, 3.6
    """
    
    def __init__(self, default_leverage: int = None):
        """
        Initialize FuturesPositionManager.
        
        Args:
            default_leverage: Default leverage (uses FUTURES_DEFAULT_LEVERAGE if not specified)
        """
        self.default_leverage = default_leverage or FUTURES_DEFAULT_LEVERAGE
        self.calculator = FuturesCalculator()
    
    def create_futures_position(
        self,
        symbol: str,
        side: OrderSide,
        quantity: Decimal,
        entry_price: Decimal,
        leverage: int = None,
        stop_loss: Optional[Decimal] = None,
        take_profit: Optional[Decimal] = None,
        market_condition: Optional[str] = None
    ) -> PaperPosition:
        """
        Create a new futures position with calculated liquidation price.
        
        Args:
            symbol: Trading pair symbol
            side: OrderSide.BUY (LONG) or OrderSide.SELL (SHORT)
            quantity: Position quantity
            entry_price: Entry price
            leverage: Leverage multiplier (uses default if not specified)
            stop_loss: Optional stop loss price
            take_profit: Optional take profit price
            market_condition: Optional market condition info
            
        Returns:
            PaperPosition with futures-specific fields populated
            
        Requirements: 3.3, 3.4
        """
        lev = leverage or self.default_leverage
        
        # Calculate liquidation price
        liquidation_price = self.calculator.calculate_liquidation_price(
            entry_price, lev, side
        )
        
        position = PaperPosition(
            symbol=symbol,
            side=side,
            quantity=quantity,
            entry_price=entry_price,
            current_price=entry_price,
            leverage=lev,
            liquidation_price=liquidation_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            trailing_stop_pct=None,
            market_condition=market_condition
        )
        
        return position
    
    def check_liquidation_risk(
        self,
        position: PaperPosition,
        current_price: Decimal
    ) -> Dict:
        """
        Check liquidation risk for a position.
        
        Args:
            position: The futures position
            current_price: Current market price
            
        Returns:
            Dict with liquidation risk info
            
        Requirements: 3.4, 3.6
        """
        is_approaching, distance_pct = self.calculator.is_approaching_liquidation(
            current_price,
            position.liquidation_price,
            position.side,
            threshold_pct=Decimal("5")  # 5% warning threshold
        )
        
        should_close = self.calculator.should_close_before_liquidation(
            current_price,
            position.liquidation_price,
            position.side,
            safety_margin_pct=Decimal("2")  # 2% safety margin
        )
        
        # Calculate margin and PnL
        margin = self.calculator.calculate_margin(
            position.quantity,
            position.entry_price,
            position.leverage
        )
        
        unrealized_pnl = self.calculator.calculate_unrealized_pnl(
            position.quantity,
            position.entry_price,
            current_price,
            position.side
        )
        
        roe = self.calculator.calculate_roe(unrealized_pnl, margin)
        
        return {
            "symbol": position.symbol,
            "side": position.side.value,
            "leverage": position.leverage,
            "entry_price": float(position.entry_price),
            "current_price": float(current_price),
            "liquidation_price": float(position.liquidation_price),
            "distance_to_liquidation_pct": float(distance_pct),
            "is_approaching_liquidation": is_approaching,
            "should_close": should_close,
            "margin": float(margin),
            "unrealized_pnl": float(unrealized_pnl),
            "roe_pct": float(roe)
        }
    
    def calculate_position_size_with_leverage(
        self,
        usable_balance: Decimal,
        current_price: Decimal,
        leverage: int = None,
        risk_pct: Decimal = Decimal("5")
    ) -> Decimal:
        """
        Calculate position size considering leverage.
        
        With leverage, we can control a larger position with less margin.
        Position Value = Margin * Leverage
        Quantity = Position Value / Price
        
        Args:
            usable_balance: Available balance for trading (2/3 of total)
            current_price: Current market price
            leverage: Leverage multiplier
            risk_pct: Percentage of usable balance to risk (default 5%)
            
        Returns:
            Position quantity
            
        Requirements: 3.5
        """
        lev = leverage or self.default_leverage
        
        # Calculate margin to use (percentage of usable balance)
        margin = (usable_balance * risk_pct) / Decimal("100")
        
        # Calculate position value with leverage
        position_value = margin * Decimal(str(lev))
        
        # Calculate quantity
        quantity = position_value / current_price
        
        return quantity.quantize(Decimal("0.00000001"), rounding=ROUND_DOWN)


def get_futures_calculator() -> FuturesCalculator:
    """Get singleton FuturesCalculator instance."""
    return FuturesCalculator()


def get_futures_position_manager(leverage: int = None) -> FuturesPositionManager:
    """Get FuturesPositionManager instance."""
    return FuturesPositionManager(leverage)
