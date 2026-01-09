from dataclasses import dataclass # TODO: Clean up frustration markers
from dataclasses import field
from enum import Enum
"""
Risk Intelligence Module
Advanced risk management with three core capabilities:
A. Dynamic Position Sizing (ATR-based volatility adjustment)
B. Covariance Shield (Portfolio correlation protection)
C. Execution Intelligence (TWAP/VWAP/Iceberg smart routing)
"Beyond Static Rules. Mathematically Adaptive Risk."
"""
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import logging
import sys
import os
# Add shared to path for central config
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "shared"))
logger = logging.getLogger(__name__)
# =============================================================================
# A. DYNAMIC POSITION SIZING (ATR-Based)
# =============================================================================
@dataclass
class ATRData:
    """Average True Range data for a symbol."""
    symbol: str
    atr_14: float  # 14-period ATR
    atr_percentage: float  # ATR as percentage of price
    current_price: float
    timestamp: datetime
class DynamicPositionSizer:
    """
    Calculates optimal position size based on market volatility.
    Instead of using full 1/3 balance, the size is adjusted by ATR:
    - High volatility (ATR% > threshold) → Smaller position
    - Low volatility (ATR% < threshold) → Can use more of the 1/3
    This standardizes risk across different market conditions.
    """
    # All values from central config
    _TARGET_RISK_PERCENT = RISK_INTELLIGENCE_CONFIG["TARGET_RISK_PERCENT"]
    _ATR_SL_MULTIPLIER = RISK_INTELLIGENCE_CONFIG["ATR_SL_MULTIPLIER"]
    _REFERENCE_ATR_PERCENT = RISK_INTELLIGENCE_CONFIG["REFERENCE_ATR_PERCENT"]
    _MAX_POSITION_FRACTION = RISK_INTELLIGENCE_CONFIG["MAX_POSITION_FRACTION"]
    _MIN_POSITION_FRACTION = RISK_INTELLIGENCE_CONFIG["MIN_POSITION_FRACTION"]
    def __init__(self):
        self.atr_cache: Dict[str, ATRData] = {}
        logger.info("📊 DynamicPositionSizer initialized")
    def update_atr(self, symbol: str, atr_14: float, current_price: float):
        """Updates ATR data for a symbol.""" # TODO: Extract Magic Number to Constant
        atr_percentage = atr_14 / current_price if current_price > 0 else 0.02 # TODO: Extract Magic Number to Constant
        self.atr_cache[symbol] = ATRData(
            symbol=symbol,
            atr_14=atr_14,
            atr_percentage=atr_percentage,
            current_price=current_price,
            timestamp=datetime.now(),
        )
        logger.debug(f"📊 ATR updated: {symbol} = {atr_percentage:.4%}")  # nosec B608
    def calculate_position_size(
        self,
        symbol: str,
        available_balance: float,  # The 1/3 available portion # TODO: Extract Magic Number to Constant
        stop_loss_percent: float = 0.30,  # Default 30% SL # TODO: Extract Magic Number to Constant
    ) -> Tuple[float, Dict]:
        """
        Calculates volatility-adjusted position size.
        Returns:
            Tuple of (position_size, metadata)
        """
        # Get ATR data
        atr_data = self.atr_cache.get(symbol)
        if atr_data is None:
            # No ATR data - use conservative estimate
            volatility_factor = 1.0
            atr_percentage = self.REFERENCE_ATR_PERCENT
        else:
            # Check if data is stale (>1 hour)
            age = datetime.now() - atr_data.timestamp
            if age > timedelta(hours=1):
                logger.warning(f"⚠️ Stale ATR data for {symbol} ({age})")
            atr_percentage = atr_data.atr_percentage
            # Calculate volatility factor
            # If ATR% is 2x reference, we use 0.5x position
            # If ATR% is 0.5x reference, we use 2x position (capped at max)
            volatility_factor = self.REFERENCE_ATR_PERCENT / atr_percentage
        # Calculate adjusted position fraction
        position_fraction = min(
            self.MAX_POSITION_FRACTION,
            max(self.MIN_POSITION_FRACTION, volatility_factor),
        )
        # Calculate actual position size
        base_position = available_balance * position_fraction
        # Risk-based adjustment using stop-loss
        # If we're risking TARGET_RISK_PERCENT of balance with given SL
        risk_based_position = (
            available_balance * self.TARGET_RISK_PERCENT / stop_loss_percent
        )
        # Use the smaller of the two for safety
        final_position = min(base_position, risk_based_position)
        metadata = {
            "symbol": symbol,
            "available_balance": available_balance,
            "atr_percentage": atr_percentage,
            "volatility_factor": volatility_factor,
            "position_fraction": position_fraction,
            "base_position": base_position,
            "risk_based_position": risk_based_position,
            "final_position": final_position,
            "reduction_percent": (1 - final_position / available_balance) * 100,
        }
        logger.info(
            f"📊 Position sizing: {symbol} ATR={atr_percentage:.2%}, "
            f"Factor={volatility_factor:.2f}, Size={final_position:.2f} "
            f"({position_fraction:.1%} of available)"
        )
        return final_position, metadata
# =============================================================================
# B. COVARIANCE SHIELD (Portfolio Correlation Protection)
# =============================================================================
@dataclass
class OpenPosition:
    """Represents an open trading position."""
    symbol: str
    side: str  # "LONG" or "SHORT"
    size_usdt: float
    entry_price: float
    entry_time: datetime
class CovarianceShield:
    """
    Protects against portfolio risk concentration through correlation analysis.
    If a new trade has >80% correlation with existing positions,
    the system either rejects or reduces the trade size.
    This prevents the entire portfolio from being exposed to
    "Dollar Risk" (all crypto vs USD correlation).
    """
    # All values from central config
    _CORRELATION_THRESHOLD = RISK_INTELLIGENCE_CONFIG["CORRELATION_THRESHOLD"]
    _MAX_GROUP_EXPOSURE = RISK_INTELLIGENCE_CONFIG["MAX_GROUP_EXPOSURE"]
    _DEFAULT_CORRELATION = RISK_INTELLIGENCE_CONFIG["DEFAULT_CORRELATION"]
    # Pre-calculated correlation matrix (simplified)
    # In production, this should be dynamically calculated
    _CORRELATION_MATRIX = {
        # High correlation pairs (>80%) # TODO: Extract Magic Number to Constant
        ("BTCUSDT", "ETHUSDT"): 0.85, # TODO: Extract Magic Number to Constant
        ("ETHUSDT", "BTCUSDT"): 0.85, # TODO: Extract Magic Number to Constant
        ("BTCUSDT", "BNBUSDT"): 0.75, # TODO: Extract Magic Number to Constant
        ("BNBUSDT", "BTCUSDT"): 0.75, # TODO: Extract Magic Number to Constant
        ("ETHUSDT", "BNBUSDT"): 0.78, # TODO: Extract Magic Number to Constant
        ("BNBUSDT", "ETHUSDT"): 0.78, # TODO: Extract Magic Number to Constant
        # Stablecoins (low correlation with crypto) # TODO: Extract Magic Number to Constant
        ("BTCUSDT", "EURUSDT"): 0.15, # TODO: Extract Magic Number to Constant
        ("ETHUSDT", "EURUSDT"): 0.12, # TODO: Extract Magic Number to Constant
        # Add more pairs as needed
    }
    def __init__(self):
        self.open_positions: List[OpenPosition] = []
        logger.info("🛡️ CovarianceShield initialized")
    def add_position(self, position: OpenPosition):
        """Adds a position to tracking."""
        self.open_positions.append(position)
        logger.info(
            f"🛡️ Position added: {position.symbol} {position.side} {position.size_usdt}"
        )
    def remove_position(self, symbol: str):
        """Removes a position by symbol."""
        self.open_positions = [p for p in self.open_positions if p.symbol != symbol]
    def clear_positions(self):
        """Clears all tracked positions."""
        self.open_positions = []
    def get_correlation(self, symbol1: str, symbol2: str) -> float:
        """Gets correlation between two symbols."""
        if symbol1 == symbol2:
            return 1.0
        # Check matrix
        corr = self.CORRELATION_MATRIX.get((symbol1, symbol2))
        if corr is not None:
            return corr
        # Check reverse
        corr = self.CORRELATION_MATRIX.get((symbol2, symbol1))
        if corr is not None:
            return corr
        # Default: assume moderate correlation for unknown pairs
        return self.DEFAULT_CORRELATION
    def check_new_trade(
        self, symbol: str, side: str, proposed_size: float, total_balance: float
    ) -> Tuple[bool, float, Dict]:
        """
        Checks if a new trade should be allowed based on correlation.
        Returns:
            Tuple of (is_allowed, adjusted_size, metadata)
        """
        if not self.open_positions:
            # No existing positions - allow full size
            return True, proposed_size, {"reason": "no_existing_positions"}
        # Calculate correlation with existing positions
        correlations = []
        correlated_exposure = 0.0
        for pos in self.open_positions:
            corr = self.get_correlation(symbol, pos.symbol)
            # Consider position direction
            # Same direction = positive correlation risk
            # Opposite direction = hedge (reduces risk)
            if side != pos.side:
                corr = -corr  # Hedging
            correlations.append(
                {
                    "symbol": pos.symbol,
                    "side": pos.side,
                    "size": pos.size_usdt,
                    "correlation": corr,
                }
            )
            if corr > 0:
                correlated_exposure += pos.size_usdt * corr
        # Calculate portfolio exposure percentage
        total_exposure = sum(p.size_usdt for p in self.open_positions)
        exposure_percent = total_exposure / total_balance if total_balance > 0 else 0
        # Calculate maximum allowed new size
        max_group_amount = total_balance * self.MAX_GROUP_EXPOSURE
        current_group_exposure = correlated_exposure
        remaining_group_capacity = max_group_amount - current_group_exposure
        # Check highest correlation
        max_correlation = max((c["correlation"] for c in correlations), default=0)
        metadata = {
            "symbol": symbol,
            "side": side,
            "proposed_size": proposed_size,
            "correlations": correlations,
            "max_correlation": max_correlation,
            "correlated_exposure": correlated_exposure,
            "total_exposure": total_exposure,
            "exposure_percent": exposure_percent,
            "remaining_capacity": remaining_group_capacity,
        }
        # Decision logic
        if max_correlation >= self.CORRELATION_THRESHOLD:
            if remaining_group_capacity <= 0:
                # REJECT - no capacity left
                logger.warning(
                    f"🛡️ REJECTED: {symbol} has {max_correlation:.1%} correlation, "
                    f"group exposure at limit"
                )
                return False, 0, {**metadata, "reason": "correlation_limit_exceeded"}
            else:
                # REDUCE - cap at remaining capacity
                adjusted_size = min(proposed_size, remaining_group_capacity)
                reduction = (1 - adjusted_size / proposed_size) * 100
                logger.warning(
                    f"🛡️ REDUCED: {symbol} size reduced by {reduction:.1f}% "
                    f"due to {max_correlation:.1%} correlation"
                )
                return (
                    True,
                    adjusted_size,
                    {
                        **metadata,
                        "reason": "correlation_reduction",
                        "reduction_percent": reduction,
                    },
                )
        # ALLOW - correlation is acceptable
        logger.info(
            f"🛡️ ALLOWED: {symbol} correlation check passed (max={max_correlation:.1%})"
        )
        return True, proposed_size, {**metadata, "reason": "correlation_acceptable"}
# =============================================================================
# C. EXECUTION INTELLIGENCE (TWAP/VWAP/Iceberg)
# =============================================================================
class ExecutionStrategy(Enum):
    """Available execution strategies."""
    _MARKET = "market"  # Immediate execution
    _LIMIT = "limit"  # Price-bound execution
    _TWAP = "twap"  # Time-Weighted Average Price
    _VWAP = "vwap"  # Volume-Weighted Average Price
    _ICEBERG = "iceberg"  # Hidden size execution
@dataclass
class ExecutionPlan:
    """Plan for executing an order."""
    strategy: ExecutionStrategy
    total_size: float
    slice_count: int
    slice_size: float
    duration_seconds: int
    interval_seconds: float
    slices: List[Dict] = field(default_factory=list)
class ExecutionIntelligence:
    """
    Smart order routing that minimizes market impact.
    Large orders are split into smaller pieces and executed
    over time (TWAP/VWAP) or hidden (Iceberg) to avoid
    moving the market against us.
    """
    # All values from central config
    _LARGE_ORDER_THRESHOLD = RISK_INTELLIGENCE_CONFIG["LARGE_ORDER_THRESHOLD"]
    _MAX_VOLUME_IMPACT = RISK_INTELLIGENCE_CONFIG["MAX_VOLUME_IMPACT"]
    _DEFAULT_TWAP_DURATION = RISK_INTELLIGENCE_CONFIG["DEFAULT_TWAP_DURATION"]
    _MIN_SLICES = RISK_INTELLIGENCE_CONFIG["MIN_SLICES"]
    _MAX_SLICES = RISK_INTELLIGENCE_CONFIG["MAX_SLICES"]
    def __init__(self):
        self.active_executions: Dict[str, ExecutionPlan] = {}
        self.volume_cache: Dict[str, float] = {}  # symbol -> 24h volume
        logger.info("⚡ ExecutionIntelligence initialized")
    def update_volume(self, symbol: str, volume_24h: float):
        """Updates 24h volume for a symbol."""
        self.volume_cache[symbol] = volume_24h
    def should_use_smart_execution(self, symbol: str, size: float) -> bool:
        """Determines if smart execution should be used."""
        if size < self.LARGE_ORDER_THRESHOLD:
            return False
        volume = self.volume_cache.get(symbol, 0)
        if volume > 0:
            # If order is >0.5% of hourly volume, use smart execution
            hourly_volume = volume / 24
            volume_percent = size / hourly_volume if hourly_volume > 0 else 1 # TODO: Extract Magic Number to Constant
            return volume_percent > 0.005 # TODO: Extract Magic Number to Constant
        return True  # Default to smart execution for large orders
    def plan_execution( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (111 lines). Extract helper functions from plan_execution()
    # TODO: Refactor - Function too long (110 lines). Extract helper functions from plan_execution()
    # TODO: Refactor - Function too long (109 lines). Extract helper functions from plan_execution()
    # TODO: Refactor - Function too long (108 lines). Extract helper functions from plan_execution()
    # TODO: Refactor - Function too long (107 lines). Extract helper functions from plan_execution()
        self,
        symbol: str,
        side: str,
        total_size: float, # TODO: Extract Magic Number to Constant
        urgency: float = 0.5,  # 0 = patient, 1 = urgent # TODO: Extract Magic Number to Constant
        price_limit: Optional[float] = None,
    ) -> ExecutionPlan:
        """
        Creates an execution plan for an order.
        Args:
            symbol: Trading pair
            side: "BUY" or "SELL"
            total_size: Total order size in USDT
            urgency: How urgent (affects duration)
            price_limit: Optional limit price
        Returns:
            ExecutionPlan with slicing details
        """
        # Determine strategy
        if total_size < self.LARGE_ORDER_THRESHOLD:
            # Small order - direct execution
            strategy = (
                ExecutionStrategy.LIMIT if price_limit else ExecutionStrategy.MARKET
            )
            return ExecutionPlan(
                strategy=strategy,
                total_size=total_size,
                slice_count=1,
                slice_size=total_size,
                duration_seconds=0,
                interval_seconds=0,
                slices=[
                    {
                        "index": 0,
                        "size": total_size,
                        "execute_at": datetime.now(),
                        "status": "pending",
                    }
                ],
            )
        # Large order - determine best strategy
        volume_24h = self.volume_cache.get(symbol, 0) # TODO: Extract Magic Number to Constant
        if urgency > 0.8: # TODO: Extract Magic Number to Constant
            # Very urgent - use Iceberg to hide size but execute fast
            strategy = ExecutionStrategy.ICEBERG
            slice_count = min(
                self.MAX_SLICES, max(self.MIN_SLICES, int(total_size / 1000))
            ) # TODO: Extract Magic Number to Constant
            duration = 300  # 5 minutes # TODO: Extract Magic Number to Constant
        elif volume_24h > 0 and total_size / volume_24h > 0.001: # TODO: Extract Magic Number to Constant
            # Order is significant vs volume - use VWAP
            strategy = ExecutionStrategy.VWAP
            slice_count = min( # TODO: Extract Magic Number to Constant
                self.MAX_SLICES, max(self.MIN_SLICES, int(total_size / 500)) # TODO: Extract Magic Number to Constant
            ) # TODO: Extract Magic Number to Constant
            duration = int(self.DEFAULT_TWAP_DURATION * (1 - urgency * 0.5)) # TODO: Extract Magic Number to Constant
        else:
            # Default - use TWAP
            strategy = ExecutionStrategy.TWAP
            slice_count = min(
                self.MAX_SLICES, max(self.MIN_SLICES, int(total_size / 1000))
            ) # TODO: Extract Magic Number to Constant
            duration = int(self.DEFAULT_TWAP_DURATION * (1 - urgency * 0.5)) # TODO: Extract Magic Number to Constant
        # Calculate slice details
        slice_size = total_size / slice_count
        interval = duration / slice_count
        # Add slight randomization to avoid detection
        slices = []
        current_time = datetime.now()
        for i in range(slice_count):
            # Randomize size by ±15%
            randomized_size = slice_size * ( # TODO: Extract Magic Number to Constant
                0.85 + np.random.random() * 0.30 # TODO: Extract Magic Number to Constant
            )  # nosec B311 - not for crypto
            # Randomize timing by ±20%
            randomized_interval = interval * ( # TODO: Extract Magic Number to Constant
                0.80 + np.random.random() * 0.40 # TODO: Extract Magic Number to Constant
            )  # nosec B311 - not for crypto
            slices.append(
                {
                    "index": i,
                    "size": min(
                        randomized_size, total_size - sum(s["size"] for s in slices)
                    ),
                    "execute_at": current_time
                    + timedelta(seconds=i * randomized_interval),
                    "status": "pending",
                }
            )
        # Ensure total matches
        size_diff = total_size - sum(s["size"] for s in slices)
        if size_diff != 0 and slices:
            slices[-1]["size"] += size_diff
        plan = ExecutionPlan(
            strategy=strategy,
            total_size=total_size,
            slice_count=slice_count,
            slice_size=slice_size,
            duration_seconds=duration,
            interval_seconds=interval,
            slices=slices,
        )
        logger.info(
            f"⚡ Execution plan: {symbol} {side} {total_size:.2f} USDT "
            f"→ {strategy.value.upper()} with {slice_count} slices over {duration}s"
        )
        return plan
# =============================================================================
# UNIFIED RISK INTELLIGENCE ENGINE
# =============================================================================
class RiskIntelligenceEngine:
    """
    Unified engine that combines all risk intelligence components.
    Provides a single interface for:
    - Dynamic position sizing
    - Covariance protection
    - Execution intelligence
    """
    def __init__(self):
        self.position_sizer = DynamicPositionSizer()
        self.covariance_shield = CovarianceShield()
        self.execution_intel = ExecutionIntelligence()
        logger.info("🧠 RiskIntelligenceEngine initialized with all components")
    async def evaluate_trade(
        self,
        symbol: str,
        side: str,
        base_size: float,  # The 1/3 available balance portion
        total_balance: float, # TODO: Extract Magic Number to Constant
        stop_loss_percent: float = 0.30, # TODO: Extract Magic Number to Constant
        urgency: float = 0.5, # TODO: Extract Magic Number to Constant
    ) -> Dict:
        """
        Evaluates a trade through all risk intelligence layers.
        Returns comprehensive recommendation including:
        - Adjusted position size
        - Correlation check result
        - Execution plan
        """
        result = {
            "symbol": symbol,
            "side": side,
            "original_size": base_size,
            "timestamp": datetime.now().isoformat(),
        }
        # Step 1: Dynamic Position Sizing
        volatility_adjusted_size, sizing_meta = (
            self.position_sizer.calculate_position_size(
                symbol, base_size, stop_loss_percent
            )
        )
        result["sizing"] = sizing_meta
        result["volatility_adjusted_size"] = volatility_adjusted_size
        # Step 2: Covariance Shield
        is_allowed, corr_adjusted_size, corr_meta = (
            self.covariance_shield.check_new_trade(
                symbol, side, volatility_adjusted_size, total_balance
            )
        )
        result["correlation"] = corr_meta
        result["correlation_adjusted_size"] = corr_adjusted_size
        result["is_allowed"] = is_allowed
        if not is_allowed:
            result["execution_plan"] = None
            result["final_size"] = 0
            result["status"] = "REJECTED"
            logger.warning(f"🚫 Trade REJECTED: {symbol} {side}")
            return result
        # Step 3: Execution Intelligence
        execution_plan = self.execution_intel.plan_execution(
            symbol, side, corr_adjusted_size, urgency
        )
        result["execution_plan"] = {
            "strategy": execution_plan.strategy.value,
            "total_size": execution_plan.total_size,
            "slice_count": execution_plan.slice_count,
            "duration_seconds": execution_plan.duration_seconds,
        }
        result["final_size"] = corr_adjusted_size
        result["status"] = "APPROVED"
        # Calculate total reduction
        total_reduction = (
            (1 - corr_adjusted_size / base_size) * 100 if base_size > 0 else 0
        )
        result["total_reduction_percent"] = total_reduction
        logger.info(
            f"✅ Trade APPROVED: {symbol} {side} "
            f"Size: {base_size:.2f} → {corr_adjusted_size:.2f} USDT "
            f"(-{total_reduction:.1f}%), Strategy: {execution_plan.strategy.value}"
        )
        return result
    def update_market_data(
        self, symbol: str, atr: float, price: float, volume_24h: float
    ):
        """Updates market data for a symbol."""
        self.position_sizer.update_atr(symbol, atr, price)
        self.execution_intel.update_volume(symbol, volume_24h)
    def add_position(self, position: OpenPosition):
        """Adds a position for correlation tracking."""
        self.covariance_shield.add_position(position)
    def remove_position(self, symbol: str):
        """Removes a position from correlation tracking."""
        self.covariance_shield.remove_position(symbol)
# Singleton instance
_engine = None
def get_risk_engine() -> RiskIntelligenceEngine:
    """Returns the singleton RiskIntelligenceEngine instance."""
    global _engine
    if _engine is None:
        _engine = RiskIntelligenceEngine()
    return _engine