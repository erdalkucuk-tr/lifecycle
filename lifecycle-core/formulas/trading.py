from decimal import Decimal
"""
Trading Mathematics Formula Page
Comprehensive formulas for Liquidation, PnL, and ROI calculations conformant to Binance tiered maintenance standards.
Uses centralized config from shared/config/central_config.py
"""
from typing import Tuple
import sys
import os
# Add shared to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
# Import config values
DEFAULT_MMR = Decimal(
    str(TRADING_FORMULAS_CONFIG["MMR"])
)  # 0.4% Maintenance Margin Rate
DEFAULT_FEE_RATE = Decimal(
    str(TRADING_FORMULAS_CONFIG["FEE_RATE"])
)  # 0.04% Futures Taker Fee
PRECISION = TRADING_FORMULAS_CONFIG["PRECISION"]  # Decimal precision
def calculate_futures_margin(
    quantity: Decimal, entry_price: Decimal, leverage: int
) -> Decimal:
    """Margin = (Quantity * Entry Price) / Leverage"""
    if leverage <= 0:
        return Decimal("0")
    return (quantity * entry_price / Decimal(str(leverage))).quantize(
        Decimal(PRECISION), rounding=ROUND_DOWN
    )
def calculate_liquidation_price(
    entry_price: Decimal,
    leverage: int,
    side: str,  # "BUY" or "SELL"
    mmr: Decimal = None,  # Maintenance Margin Rate
) -> Decimal:
    """
    Standard Liquidation Formula:
    LONG: LP = EP * (1 - 1/Lev + MMR)
    SHORT: LP = EP * (1 + 1/Lev - MMR)
    Uses TRADING_FORMULAS_CONFIG["MMR"] from central config if mmr not provided.
    """
    if mmr is None:
        mmr = DEFAULT_MMR
    if leverage <= 0:
        return Decimal("0")
    lev_factor = Decimal("1") / Decimal(str(leverage))
    if side.upper() == "BUY":
        lp = entry_price * (Decimal("1") - lev_factor + mmr)
    else:
        lp = entry_price * (Decimal("1") + lev_factor - mmr)
    return lp.quantize(Decimal(PRECISION), rounding=ROUND_DOWN)
def calculate_net_pnl(
    quantity: Decimal,
    entry_price: Decimal,
    exit_price: Decimal,
    side: str,
    fee_rate: Decimal = None,  # Trading fee rate
) -> Tuple[Decimal, Decimal]:
    """
    Calculates Unrealized/Realized PnL including Fees.
    Uses TRADING_FORMULAS_CONFIG["FEE_RATE"] from central config if fee_rate not provided.
    Returns:
        Tuple of (Net PnL in USDT, Fees in USDT)
    """
    if fee_rate is None:
        fee_rate = DEFAULT_FEE_RATE
    entry_value = quantity * entry_price
    exit_value = quantity * exit_price
    # Gross PnL
    if side.upper() == "BUY":
        gross_pnl = exit_value - entry_value
    else:
        gross_pnl = entry_value - exit_value
    # Fees (Entry fee + Exit fee)
    fees = (entry_value * fee_rate) + (exit_value * fee_rate)
    net_pnl = gross_pnl - fees
    return net_pnl, fees
def calculate_roi(net_pnl: Decimal, margin: Decimal) -> Decimal:
    """ROI/ROE Percentage including fees impact."""
    if margin == 0:
        return Decimal("0")
    return (net_pnl / margin * 100).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
