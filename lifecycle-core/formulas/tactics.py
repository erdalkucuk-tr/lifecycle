from enum import Enum
"""
Sovereign Tactical Evolution Engine
Automatically switches between trading modes based on Market Regime.
Uses centralized config from shared/config/central_config.py
"""
from typing import Dict, Any
import sys
import os
# Add shared to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import TACTICS_CONFIG
class MarketRegime(Enum):
    CONSOLIDATION = "RANGE"
    EXPANSION = "TREND"
    DISTRIBUTION = "CHAOS"
    REVERSAL = "VOLATILE"
    SOVEREIGN_DECISION = "ULTIMATE_AUTHORITY"  # The bot knows, user doesn't.
def detect_market_regime(
    volatility_atr_pct: float, trend_strength_adx: float, volume_surge_ratio: float
) -> MarketRegime:
    """
    Decides the current state of the market.
    Uses TACTICS_CONFIG from central config for thresholds.
    """
    if (
        trend_strength_adx > TACTICS_CONFIG["EXPANSION_ADX_THRESHOLD"]
        and volume_surge_ratio > TACTICS_CONFIG["EXPANSION_VOLUME_RATIO"]
    ):
        return MarketRegime.EXPANSION
    elif (
        volatility_atr_pct > TACTICS_CONFIG["DISTRIBUTION_ATR_PCT"]
        and trend_strength_adx < TACTICS_CONFIG["DISTRIBUTION_ADX_THRESHOLD"]
    ):
        return MarketRegime.DISTRIBUTION
    elif trend_strength_adx < TACTICS_CONFIG["CONSOLIDATION_ADX_THRESHOLD"]:
        return MarketRegime.CONSOLIDATION
    else:
        return MarketRegime.REVERSAL
def get_optimal_tactic(regime: MarketRegime) -> Dict[str, Any]:
    """
    Tactical Playbook:
    - Expansion: Trend following, trailing stops.
    - Consolidation: Scalping, tight range buy/sell.
    - Distribution: Defensive, small sizes, deep stops.
    Uses TACTICS_CONFIG from central config for multipliers.
    """
    if regime == MarketRegime.EXPANSION:
        return {
            "mode": "SNIPER_TREND",
            "tp_multiplier": TACTICS_CONFIG["EXPANSION_TP_MULTIPLIER"],
            "sl_multiplier": TACTICS_CONFIG["EXPANSION_SL_MULTIPLIER"],
            "entry_sensitivity": "HIGH",
        }
    elif regime == MarketRegime.CONSOLIDATION:
        return {
            "mode": "SCALPER_MOMENTUM",
            "tp_multiplier": TACTICS_CONFIG["CONSOLIDATION_TP_MULTIPLIER"],
            "sl_multiplier": TACTICS_CONFIG["CONSOLIDATION_SL_MULTIPLIER"],
            "entry_sensitivity": "EXTREME",
        }
    else:  # Defensive Mode for Chaos
        return {
            "mode": "DEFENSIVE_SHIELD",
            "tp_multiplier": TACTICS_CONFIG["DEFENSIVE_TP_MULTIPLIER"],
            "sl_multiplier": TACTICS_CONFIG["DEFENSIVE_SL_MULTIPLIER"],
            "entry_sensitivity": "LOW",
        }
