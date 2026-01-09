from decimal import Decimal
"""
Scalping Engine Formulas
Optimized for high-frequency, low-margin trades.
"Damlaya damlaya göl olur" principle.
Uses centralized config from shared/config/central_config.py
"""
from typing import Dict
import sys
import os
# Add shared to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
# Import config values
from decimal import Decimal, ROUND_DOWN
from internal.config import SCALPING_CONFIG
# Import config values
SCALP_TP_PCT = Decimal(str(SCALPING_CONFIG["TP_PCT"]))  # 0.5% base target
SCALP_SL_PCT = Decimal(str(SCALPING_CONFIG["SL_PCT"]))  # 0.3% stop (tight risk)
SCALP_TRIGGER_THRESHOLD = SCALPING_CONFIG["TRIGGER_THRESHOLD"]  # 0.1
def calculate_scalp_targets(
    entry_price: Decimal, side: str, volatility_atr: float, leverage: int = 1
) -> Dict[str, Decimal]:
    """
    Calculates ultra-tight TP/SL for scalp trades.
    Target: 0.3% - 0.7% return per move.
    Uses SCALPING_CONFIG from central config:
    - TP_PCT: Take profit percentage (default 0.5%)
    - SL_PCT: Stop loss percentage (default 0.3%)
    """
    tp_pct = SCALP_TP_PCT
    sl_pct = SCALP_SL_PCT
    if side.upper() == "BUY":
        tp = entry_price * (Decimal("1") + tp_pct)
        sl = entry_price * (Decimal("1") - sl_pct)
    else:
        tp = entry_price * (Decimal("1") - tp_pct)
        sl = entry_price * (Decimal("1") + sl_pct)
    return {
        "take_profit": tp.quantize(entry_price, rounding=ROUND_DOWN),
        "stop_loss": sl.quantize(entry_price, rounding=ROUND_DOWN),
        "expected_roi": tp_pct * leverage * 100,
    }
def should_trigger_scalp(
    indicator_move: float, threshold: float = None, current_trend: float = 0
) -> bool:
    """
    Very sensitive trigger for scalping.
    Even small momentum shifts trigger a trade.
    Uses SCALPING_CONFIG["TRIGGER_THRESHOLD"] from central config if threshold not provided.
    """
    if threshold is None:
        threshold = SCALP_TRIGGER_THRESHOLD
    return abs(indicator_move) >= threshold
