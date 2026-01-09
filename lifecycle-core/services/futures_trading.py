from decimal import Decimal
"""
Futures Trading Service
Implements futures-specific trading logic with leverage and liquidation management.
Requirements: 3.1, 3.3, 3.4, 3.5, 3.6
"""
import logging
import sys
from typing import Dict, Optional, Tuple
from typing import NamedTuple
from formulas.trading import (
    calculate_futures_margin,
    calculate_liquidation_price as calc_liq_price,
    calculate_net_pnl,
    calculate_roi,
)
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.models import OrderSide
from internal.config import (
    TRADING_THRESHOLDS,
    FUTURES_CONFIG,
)
# Merkezi config'den trading sabitleri
FUTURES_DEFAULT_LEVERAGE = TRADING_THRESHOLDS["FUTURES_DEFAULT_LEVERAGE"]
_MAX_OPEN_POSITIONS = TRADING_THRESHOLDS["MAX_OPEN_POSITIONS"]
# Futures config values
MAINTENANCE_MARGIN_RATE = Decimal(str(FUTURES_CONFIG["MAINTENANCE_MARGIN_RATE"]))
LIQUIDATION_WARNING_PCT = Decimal(str(FUTURES_CONFIG["LIQUIDATION_WARNING_PCT"]))
LIQUIDATION_SAFETY_PCT = Decimal(str(FUTURES_CONFIG["LIQUIDATION_SAFETY_PCT"]))
DEFAULT_RISK_PCT = Decimal(str(FUTURES_CONFIG["DEFAULT_RISK_PCT"]))
class FuturesPosition(NamedTuple):
    """Live futures position data structure."""
    symbol: str
    side: OrderSide
    quantity: Decimal
    entry_price: Decimal
    current_price: Decimal
    leverage: int
    liquidation_price: Decimal
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    trailing_stop_pct: Optional[Decimal] = None
    market_condition: Optional[str] = None
_logger = logging.getLogger("futures-trading")
class FuturesCalculator:
    """
    Calculates futures-specific values like liquidation price, margin, and PnL.
    All calculations use Decimal with 18 precision for financial safety.
    Requirements: 3.3, 3.4 - Apply leverage and calculate liquidation prices
    """
    _PRECISION = Decimal("0.000000000000000001")  # 18 decimal places
    # Maintenance margin rate from central config
    # This is simplified - real exchanges have tiered rates
    _DEFAULT_MMR = MAINTENANCE_MARGIN_RATE  # 0.4%
    @staticmethod
    def calculate_margin(
        quantity: Decimal, entry_price: Decimal, leverage: int
    ) -> Decimal:
        """Calculate required margin for a futures position using modular formula."""
        return calculate_futures_margin(quantity, entry_price, leverage)
    @staticmethod
    def calculate_liquidation_price(
        entry_price: Decimal,
        leverage: int,
        side: OrderSide,
        maintenance_margin_rate: Decimal = None,
    ) -> Decimal:
        """Calculate liquidation price using modular formula."""
        side_str = "BUY" if side == OrderSide.BUY else "SELL"
        return calc_liq_price(
            entry_price,
            leverage,
            side_str,
            mmr=maintenance_margin_rate or MAINTENANCE_MARGIN_RATE,
        )
    @staticmethod
    def calculate_unrealized_pnl(
        quantity: Decimal, entry_price: Decimal, current_price: Decimal, side: OrderSide
    ) -> Decimal:
        """Calculate unrealized PnL using modular formula (includes fee estimation)."""
        side_str = "BUY" if side == OrderSide.BUY else "SELL"
        net_pnl, _ = calculate_net_pnl(quantity, entry_price, current_price, side_str)
        return net_pnl
    @staticmethod
    def calculate_roe(unrealized_pnl: Decimal, margin: Decimal) -> Decimal:
        """Calculate ROE using modular formula."""
        return calculate_roi(unrealized_pnl, margin)
    @staticmethod
    def is_approaching_liquidation(
        current_price: Decimal,
        liquidation_price: Decimal,
        side: OrderSide,
        threshold_pct: Decimal = LIQUIDATION_WARNING_PCT,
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
        return is_approaching, distance_pct.quantize(
            Decimal("0.01"), rounding=ROUND_DOWN
        )
    @staticmethod
    def should_close_before_liquidation(
        current_price: Decimal,
        liquidation_price: Decimal,
        side: OrderSide,
        safety_margin_pct: Decimal = LIQUIDATION_SAFETY_PCT,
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
    def create_futures_position( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (many lines). Extract helper functions from create_futures_position()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from create_futures_position()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from create_futures_position()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from create_futures_position()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from create_futures_position()
        self,
        symbol: str,
        side: OrderSide,
        quantity: Decimal,
        entry_price: Decimal,
        leverage: int = None,
        stop_loss: Optional[Decimal] = None,
        take_profit: Optional[Decimal] = None,
        market_condition: Optional[str] = None,
    ) -> FuturesPosition:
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
            FuturesPosition with futures-specific fields populated
        Requirements: 3.3, 3.4
        """
        lev = leverage or self.default_leverage
        # Calculate liquidation price
        liquidation_price = self.calculator.calculate_liquidation_price(
            entry_price, lev, side
        )
        position = FuturesPosition(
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
            market_condition=market_condition,
        )
        return position
    def check_liquidation_risk(
        self, position: FuturesPosition, current_price: Decimal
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
            threshold_pct=LIQUIDATION_WARNING_PCT,  # 5% warning threshold
        )
        should_close = self.calculator.should_close_before_liquidation(
            current_price,
            position.liquidation_price,
            position.side,
            safety_margin_pct=LIQUIDATION_SAFETY_PCT,  # 2% safety margin
        )
        # Calculate margin and PnL
        margin = self.calculator.calculate_margin(
            position.quantity, position.entry_price, position.leverage
        )
        unrealized_pnl = self.calculator.calculate_unrealized_pnl(
            position.quantity, position.entry_price, current_price, position.side
        )
        roe = self.calculator.calculate_roe(unrealized_pnl, margin)
        return {
            "symbol": position.symbol,
            "side": position.side.value,
            "leverage": position.leverage,
            "entry_price": Decimal(str(position.entry_price)),
            "current_price": Decimal(str(current_price)),
            "liquidation_price": Decimal(str(position.liquidation_price)),
            "distance_to_liquidation_pct": Decimal(str(distance_pct)),
            "is_approaching_liquidation": is_approaching,
            "should_close": should_close,
            "margin": Decimal(str(margin)),
            "unrealized_pnl": Decimal(str(unrealized_pnl)),
            "roe_pct": Decimal(str(roe)),
        }
    def calculate_position_size_with_leverage(
        self,
        usable_balance: Decimal,
        current_price: Decimal,
        leverage: int = None,
        risk_pct: Decimal = DEFAULT_RISK_PCT,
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