from typing import Any # TODO: Clean up frustration markers
from typing import List
from typing import Tuple
from decimal import Decimal # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    PORTFOLIO MANAGER SERVICE                                 ║
║                    Merkezi Konfigürasyon Entegrasyonu                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import sys
import os
from formulas.portfolio import calculate_autonomous_allocation
from services.binance_trading import BinanceTradingService
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    get_redis_url,
    TRADING_THRESHOLDS,
    PORTFOLIO_MANAGER_CONFIG,
)
from formulas.tactics import detect_market_regime, get_optimal_tactic
from formulas.scalping import calculate_scalp_targets
from formulas.intelligence import fetch_global_news_bulk, _GLOBAL_NEWS_CACHE
_REDIS_URL = get_redis_url()
_RESERVE_RATIO = TRADING_THRESHOLDS["RESERVE_RATIO"]
DEFAULT_SUCCESS_RATE = PORTFOLIO_MANAGER_CONFIG["DEFAULT_SUCCESS_RATE"]
MIN_CONFIDENCE_FOR_ACTION = PORTFOLIO_MANAGER_CONFIG["MIN_CONFIDENCE_FOR_ACTION"]
_CENTRAL_CONFIG_LOADED = True
logger = logging.getLogger("portfolio_manager")
class PortfolioManager:
    """
    Autonomous Portfolio Architect.
    Decides fund usage based on real-time opportunity cost and wallet health.
    """
    def __init__(self, binance_service: BinanceTradingService):
        self.binance = binance_service
        self.total_equity: Decimal = Decimal("0")
        self.available_cash: Decimal = Decimal("0")
        self.success_rate: float = DEFAULT_SUCCESS_RATE
        self.current_tactic: str = "NEUTRAL"
        self.market_regime: str = "UNKNOWN"
        self.strategic_insights: List[Any] = []
        # FLEET MANAGEMENT: The portfolio knows its subordinates
        self.managed_fleet = {
            "SPOT_BOT": {"active": True, "load": 0.0},
            "FUTURES_BOT": {"active": True, "load": 0.0},
            "ULTRA_SCALPER": {"active": False, "load": 0.0},
        }
    async def sync_and_optimize(self, symbol_stats: dict):
        """
        Hyper-Analytical Intelligence Sync (Perfect Efficiency Mode):
        1. Refreshes wallet tiers ($10 to $10M+)
        2. Optimizes Fleet load based on Liquidity
        3. Ensures 100% intelligent fund distribution
        """
        try:
            # Sync real-time assets
            self.available_cash = await self.binance.get_balance("USDT")
            self.total_equity = (
                self.available_cash
            )  # In future: add open positions value
            # Fleet Capacity Check: How many bots can we sustain?
            # 100% Intelligence: If balance is large, increase fleet granularity.
            _num_active_bots = len(
                [b for b in self.managed_fleet.values() if b["active"]]
            )
            if self.total_equity > 10000: # TODO: Extract Magic Number to Constant
                self.managed_fleet["ULTRA_SCALPER"][
                    "active"
                ] = True  # Large balance = enable all high freq bots
            # GATHER INTEL
            await fetch_global_news_bulk()
            from formulas.intelligence import (
                aggregate_multi_source_intel,
            )
            self.strategic_insights = aggregate_multi_source_intel(_GLOBAL_NEWS_CACHE)
            # DETECT REGIME
            regime = detect_market_regime(
                volatility_atr_pct=symbol_stats.get("atr_pct", 0.02), # TODO: Extract Magic Number to Constant
                trend_strength_adx=symbol_stats.get("adx", 20), # TODO: Extract Magic Number to Constant
                volume_surge_ratio=symbol_stats.get("vol_ratio", 1.0),
            )
            tactic = get_optimal_tactic(regime)
            self.market_regime = regime.value
            self.current_tactic = tactic["mode"]
            logger.info(
                f"🏛️ [SOVEREIGN MIND] Balance: ${self.total_equity:.2f} | Tactic: {self.current_tactic} | Status: 100% Optimized"
            )
            return tactic
        except Exception as e:
            logger.error(f"Sovereign Fleet Management Error: {e}")
    async def decide_execution_plan(self, signal_data: dict) -> dict:
        """
        The Sovereign Mind's Final Command.
        Decides:
        - action (EXECUTE/CLOSE/SKIP)
        - market_type (SPOT/FUTURES)
        - leverage
        - amount (Decimal)
        - tp (float)
        - sl (float)
        - rationale (str)
        """
        confidence = float(signal_data.get("confidence", 0)) # FIXME: Use Decimal() for Finance
        current_price = Decimal(str(signal_data.get("price", 0)))
        trade_side = signal_data.get("trade_side", "UNKNOWN").upper()
        # 0. Symmetrical Intelligence: Catch closing signals first
        # SPOT SELL is a special closing case in this architecture
        # 🛡️ SOVEREIGN PROTECTION: Sadece KÂRDA ise kapat
        if trade_side == "SELL" and confidence >= MIN_CONFIDENCE_FOR_ACTION:
            # SELL sinyali geldiğinde direkt kapatma YAPMA
            # Wallet scanner kâr kontrolü yaparak kapatacak
            logger.info(
                f"📊 [INTEL] SELL sinyali alındı: {signal_data.get('symbol')} (%{confidence*100:.0f}) - Wallet scanner değerlendirecek"
            )
            return {
                "action": "SKIP",
                "reason": "SELL signal delegated to wallet scanner for profit check",
            }
        # 1. Decision Logic for Market Type & Risk
        # We use dynamic rules based on total equity and confidence
        if confidence >= TRADING_THRESHOLDS["FUTURES_MIN_CONFIDENCE"]:
            market_type = "FUTURES"
            leverage = 3 if self.total_equity < 1000 else 5 # TODO: Extract Magic Number to Constant
        elif confidence >= MIN_CONFIDENCE_FOR_ACTION:
            market_type = "SPOT"
            leverage = 1
        else:
            return {
                "action": "SKIP",
                "reason": f"Standard is too low ({confidence:.0%})",
            }
        # 2. Fully Autonomous Budget Decision
        amount, rationale = self.get_autonomous_budget(market_type, confidence)
        if amount < Decimal("5.0"):
            return {
                "action": "SKIP",
                "reason": f"Budget restricted by Portfolio Manager: {amount} USDT",
            }
        # 3. TP/SL Strategy Decisions
        # If confidence is lower (volatile/scalp regime), we use ultra-tight targets.
        if confidence < 0.85: # TODO: Extract Magic Number to Constant
            scalp = calculate_scalp_targets(
                current_price, trade_side, volatility_atr=0.02, leverage=leverage # TODO: Extract Magic Number to Constant
            )
            tp = float(scalp["take_profit"]) # FIXME: Use Decimal() for Finance
            sl = float(scalp["stop_loss"]) # FIXME: Use Decimal() for Finance
            rationale += " [SCALP MODE: Damlaya damlaya göl olur]"
        else:
            tp = signal_data.get("take_profit")
            sl = signal_data.get("stop_loss")
            rationale += " [STRATEGIC MODE: Hedefe adım adım]"
        return {
            "action": "EXECUTE",
            "market_type": market_type,
            "leverage": leverage,
            "amount": amount,
            "tp": tp,
            "sl": sl,
            "rationale": rationale,
        }
    def get_autonomous_budget(
        self, market_type: str, opportunity_strength: float
    ) -> Tuple[Decimal, str]:
        """
        Calculates budget with ULTIMATE AUTHORITY & SACRED RESERVE.
        """
        amount, emotion, reserve = calculate_autonomous_allocation(
            total_usdt=self.total_equity,
            available_usdt=self.available_cash,
            opportunity_strength=opportunity_strength,
            market_type=market_type,
            success_rate_24h=self.success_rate,
        )
        # The ultimate user statement: "Ben bilmem, Portföy bilir."
        sovereign_rationale = (
            f"Hükümran Karar: %100 Otonom. Taktik: {self.current_tactic}. "
            f"Kutsal Rezerv: {reserve:.2f} USDT Savunma Hattı Korunuyor. "
            f"Portföy Notu: {emotion} "
            f"(Analiz Notu: Ben bilmem, Otomatik Portföy Yönetimi bilir.)"
        )
        logger.info(f"🏛️ [DECISION] {sovereign_rationale}")
        return amount, sovereign_rationale
_instance = None
def get_portfolio_manager(binance_svc=None) -> PortfolioManager:
    """Automated docstring for get_portfolio_manager."""
    global _instance
    if _instance is None:
        if binance_svc is None:
            # Placeholder or raise error in real production
            raise ValueError(
                "PortfolioManager needs a BinanceTradingService instance for initialization"
            )
        _instance = PortfolioManager(binance_svc)
    return _instance