from decimal import Decimal, ROUND_DOWN
from internal.config import PORTFOLIO_CONFIG
"""
Portfolio Allocation Formulas
Hyper-Scalable Autonomous Allocator with Sacred Reserve focus.
Uses centralized config from shared/config/central_config.py
"""
from typing import Tuple
import sys
import os
# Add shared to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
# Import config values
TIER_1_MAX = Decimal(str(PORTFOLIO_CONFIG["TIER_1_MAX"]))
TIER_2_MAX = Decimal(str(PORTFOLIO_CONFIG["TIER_2_MAX"]))
TIER_1_BASE_PCT = Decimal(str(PORTFOLIO_CONFIG["TIER_1_BASE_PCT"]))
TIER_2_BASE_PCT = Decimal(str(PORTFOLIO_CONFIG["TIER_2_BASE_PCT"]))
TIER_3_BASE_PCT = Decimal(str(PORTFOLIO_CONFIG["TIER_3_BASE_PCT"]))
AMBITION_FACTOR = Decimal(str(PORTFOLIO_CONFIG["AMBITION_FACTOR"]))
FUTURES_MULTIPLIER = Decimal(str(PORTFOLIO_CONFIG["FUTURES_MULTIPLIER"]))
SPOT_MULTIPLIER = Decimal(str(PORTFOLIO_CONFIG["SPOT_MULTIPLIER"]))
BASE_RESERVE_PCT = Decimal(str(PORTFOLIO_CONFIG["BASE_RESERVE_PCT"]))
DEFENSIVE_RESERVE_ADD = Decimal(str(PORTFOLIO_CONFIG["DEFENSIVE_RESERVE_ADD"]))
BINANCE_MIN_ORDER = Decimal(str(PORTFOLIO_CONFIG["BINANCE_MIN_ORDER"]))
MIN_BALANCE_THRESHOLD = Decimal(str(PORTFOLIO_CONFIG["MIN_BALANCE_THRESHOLD"]))
def calculate_autonomous_allocation(
    total_usdt: Decimal,
    available_usdt: Decimal,
    opportunity_strength: float,
    market_type: str,
    success_rate_24h: float = 0.5, # TODO: Extract Magic Number to Constant
) -> Tuple[Decimal, str, Decimal]:
    """
    Hyper-Scalable Autonomous Allocator with Sacred Reserve focus.
    Uses PORTFOLIO_CONFIG from central config for all parameters.
    Returns: (final_size, emotion, reserved_amount)
    """
    if available_usdt < MIN_BALANCE_THRESHOLD:
        return (
            Decimal("0"),
            "Bakiye kritik seviyede, yeni işlem için likidite bekleniyor.",
            Decimal("0"),
        )
    # 1. Hyper-Growth Tiering
    if total_usdt < TIER_1_MAX:
        # The 'Acceleration' phase: Higher risk for exponential start
        base_pct = TIER_1_BASE_PCT
        tier_msg = "İvmelenme Aşaması: 'Ulaşılamaz' hedefler için temel atılıyor."
    elif total_usdt < TIER_2_MAX:
        # The 'Compounding' phase: Optimal growth without heavy drawdown
        base_pct = TIER_2_BASE_PCT
        tier_msg = "Bileşik Büyüme: Kartopu etkisi aktif, hedefler yaklaşıyor."
    else:
        # The 'Sovereign' phase: Wealth preservation + steady expansion
        base_pct = TIER_3_BASE_PCT
        tier_msg = "Hükümranlık Aşaması: Zirve yönetimi ve sürdürülebilir büyüme."
    # 2. Opportunity & Ambition Scaling
    power = Decimal(str(opportunity_strength)) ** AMBITION_FACTOR
    # 3. Compounding Pride (Emotional EQ)
    pride_multiplier = Decimal(str(1.0 + (success_rate_24h - 0.5) * 1.5)) # TODO: Extract Magic Number to Constant
    # 4. Market Multiplier (Risk adjusted for goal-seeking)
    market_mult = FUTURES_MULTIPLIER if market_type == "FUTURES" else SPOT_MULTIPLIER
    # 5. Milestone Buffer (Keep aggressive but protected)
    recommended_size = total_usdt * base_pct * power * pride_multiplier * market_mult
    # 6. Exchange Minimums
    if recommended_size < BINANCE_MIN_ORDER and available_usdt >= BINANCE_MIN_ORDER:
        recommended_size = BINANCE_MIN_ORDER
    # 7. SACRED RESERVE (Kutsal Rezerv) Logic
    reserve_pct = BASE_RESERVE_PCT
    if success_rate_24h < 0.5: # TODO: Extract Magic Number to Constant
        reserve_pct += DEFENSIVE_RESERVE_ADD  # Be more defensive on losing streaks
    sacred_reserve = total_usdt * reserve_pct
    max_deployable = max(Decimal("0"), available_usdt - sacred_reserve)
    # 8. Final Compounding Decision
    final_size = min(recommended_size, max_deployable)
    # Ensure minimum exchange requirement if we have enough cash above reserve
    if final_size < BINANCE_MIN_ORDER and max_deployable >= BINANCE_MIN_ORDER:
        final_size = BINANCE_MIN_ORDER
    elif final_size < BINANCE_MIN_ORDER:
        return (
            Decimal("0"),
            f"Savunma Hattı: {sacred_reserve:.2f} USDT Kutsal Rezerv korunuyor. Yeni bütçe için kâr veya nakit bekleniyor.",
            sacred_reserve,
        )
    final_size = final_size.quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    # 9. Sovereign Goal Message
    status_summary = f"Rezerv: {sacred_reserve:.2f} USDT (Güvende) | "
    if success_rate_24h > 0.7: # TODO: Extract Magic Number to Constant
        emotion = (
            f"{status_summary}Ulaşılamaz hedeflere doğru tam yol ileri! {tier_msg}"
        )
    else:
        emotion = (
            f"{status_summary}Her adım bizi zirveye taşıyor. {tier_msg} Sabır ve zeka."
        )
    return final_size, emotion, sacred_reserve
