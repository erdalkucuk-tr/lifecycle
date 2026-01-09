from typing import Any # TODO: Clean up frustration markers
from typing import Dict
from typing import Optional
from dataclasses import dataclass # TODO: Clean up frustration markers
from enum import Enum
import logging
logger = logging.getLogger("parameters")
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🏛️ LIFECYCLE CENTRAL PARAMETERS                           ║
║                    Merkezi Parametre Yönetimi v1.0                           ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  TÜM sistem parametreleri bu dosyada tanımlanır.                             ║
║  Veritabanı modeli ile senkronize çalışır.                                   ║
║  Immutable (DNA) vs Mutable parametreler ayrılmıştır.                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import json
class ParameterCategory(str, Enum):
    """Parametre kategorileri"""
    _DNA = "dna"                          # Değiştirilemez - Sistem DNA'sı
    _TRADING = "trading"                  # Trading parametreleri
    _RISK = "risk"                        # Risk yönetimi
    _INDICATOR = "indicator"              # Teknik indikatörler
    _EXECUTION = "execution"              # Order execution
    _PORTFOLIO = "portfolio"              # Portföy yönetimi
    _NOTIFICATION = "notification"        # Bildirim ayarları
    _RATE_LIMIT = "rate_limit"            # Rate limiting
    _BOT = "bot"                          # Bot konfigürasyonları
    _SYSTEM = "system"                    # Sistem parametreleri
    _EXIT_STRATEGY = "exit_strategy"      # Çıkış stratejileri
    _ANALYSIS = "analysis"                # Analiz motoru
class ParameterType(str, Enum):
    """Parametre veri tipleri"""
    _INT = "int"
    _FLOAT = "float"
    _DECIMAL = "decimal"
    _STRING = "string"
    _BOOL = "bool"
    _JSON = "json"
    _LIST = "list"
@dataclass
class ParameterDefinition:
    """Tek bir parametre tanımı"""
    key: str
    value: Any
    category: ParameterCategory
    data_type: ParameterType
    description: str
    is_immutable: bool = False          # DNA parametreleri için True
    min_value: Optional[float] = None   # Validasyon için
    max_value: Optional[float] = None   # Validasyon için
    unit: Optional[str] = None          # %, USDT, seconds, etc.
    requires_restart: bool = False      # Değişiklik restart gerektiriyor mu
# =============================================================================
# 1. DNA PARAMETERS (IMMUTABLE - CANNOT BE CHANGED AT RUNTIME)
# =============================================================================
DNA_PARAMETERS: Dict[str, ParameterDefinition] = {
    # Sacred Reserve - THE IRON LAW
    "SACRED_RESERVE_RATIO": ParameterDefinition(
        key="SACRED_RESERVE_RATIO",
        value=0.3333333333, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.DNA,
        data_type=ParameterType.FLOAT,
        description="Kutsal Rezerv Oranı - Toplam bakiyenin %33.3'ü HER ZAMAN kilitli",
        is_immutable=True,
        min_value=0.1, # TODO: Extract Magic Number to Constant
        max_value=0.5, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    
    # Confidence Gates
    "SPOT_CONFIDENCE_GATE": ParameterDefinition(
        key="SPOT_CONFIDENCE_GATE",
        value=0.75, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.DNA,
        data_type=ParameterType.FLOAT,
        description="Spot işlemler için minimum AI güven skoru",
        is_immutable=True,
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=1.0,
        unit="%"
    ),
    "FUTURES_CONFIDENCE_GATE": ParameterDefinition(
        key="FUTURES_CONFIDENCE_GATE",
        value=0.98, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.DNA,
        data_type=ParameterType.FLOAT,
        description="Futures işlemler için minimum AI güven skoru",
        is_immutable=True,
        min_value=0.9, # TODO: Extract Magic Number to Constant
        max_value=1.0,
        unit="%"
    ),
    
    # Take Profit / Stop Loss - Immutable
    "SPOT_TP_NORMAL": ParameterDefinition(
        key="SPOT_TP_NORMAL",
        value=0.005, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.DNA,
        data_type=ParameterType.FLOAT,
        description="Normal spot TP: %0.5 (70-94% güven)",
        is_immutable=True,
        unit="%"
    ),
    "SPOT_TP_ELITE": ParameterDefinition(
        key="SPOT_TP_ELITE",
        value=0.03, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.DNA,
        data_type=ParameterType.FLOAT,
        description="Elite spot TP: %3.0 (95%+ güven)",
        is_immutable=True,
        unit="%"
    ),
    "SPOT_SL": ParameterDefinition(
        key="SPOT_SL",
        value=0.30, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.DNA,
        data_type=ParameterType.FLOAT,
        description="Spot SL: %30 (sabit)",
        is_immutable=True,
        unit="%"
    ),
    "FUTURES_TP": ParameterDefinition(
        key="FUTURES_TP",
        value=0.008, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.DNA,
        data_type=ParameterType.FLOAT,
        description="Futures TP: %0.8 (125x leverage adjusted)",
        is_immutable=True,
        unit="%"
    ),
    "FUTURES_SL": ParameterDefinition(
        key="FUTURES_SL",
        value=0.004, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.DNA,
        data_type=ParameterType.FLOAT,
        description="Futures SL: %0.4 (125x leverage adjusted)",
        is_immutable=True,
        unit="%"
    ),
    
    # Circuit Breaker
    "MAX_CONSECUTIVE_LOSSES": ParameterDefinition(
        key="MAX_CONSECUTIVE_LOSSES",
        value=10,
        category=ParameterCategory.DNA,
        data_type=ParameterType.INT,
        description="Ardışık kayıp limiti - AI durur",
        is_immutable=True,
        min_value=3, # TODO: Extract Magic Number to Constant
        max_value=20 # TODO: Extract Magic Number to Constant
    ),
    "CIRCUIT_BREAKER_COOLDOWN_SECS": ParameterDefinition(
        key="CIRCUIT_BREAKER_COOLDOWN_SECS",
        value=30, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.DNA,
        data_type=ParameterType.INT,
        description="Circuit breaker sonrası bekleme süresi",
        is_immutable=True,
        unit="seconds"
    ),
    
    # Stale Data Protection
    "STALE_DATA_LIMIT_MS": ParameterDefinition(
        key="STALE_DATA_LIMIT_MS",
        value=500, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.DNA,
        data_type=ParameterType.INT,
        description="Eski veri reddetme eşiği",
        is_immutable=True,
        unit="ms"
    ),
    
    # Admin Bypass - SECURITY
    "ADMIN_BYPASS_ENABLED": ParameterDefinition(
        key="ADMIN_BYPASS_ENABLED",
        value=False,
        category=ParameterCategory.DNA,
        data_type=ParameterType.BOOL,
        description="Admin bypass - GÜVENLİK AÇIĞI, ASLA True yapılmamalı",
        is_immutable=True
    ),
}
# =============================================================================
# 2. TRADING PARAMETERS (MUTABLE - CAN BE CHANGED AT RUNTIME)
# =============================================================================
TRADING_PARAMETERS: Dict[str, ParameterDefinition] = {
    # Position Limits
    "MAX_OPEN_POSITIONS": ParameterDefinition(
        key="MAX_OPEN_POSITIONS",
        value=25, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.INT,
        description="Maksimum açık pozisyon sayısı",
        min_value=1,
        max_value=100
    ),
    "MAX_POSITIONS_PER_SYMBOL": ParameterDefinition(
        key="MAX_POSITIONS_PER_SYMBOL",
        value=5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.INT,
        description="Sembol başına maksimum pozisyon",
        min_value=1,
        max_value=20 # TODO: Extract Magic Number to Constant
    ),
    "MAX_CONCURRENT_POSITIONS": ParameterDefinition(
        key="MAX_CONCURRENT_POSITIONS",
        value=3, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.INT,
        description="Eşzamanlı maksimum pozisyon",
        min_value=1,
        max_value=10
    ),
    
    # Leverage
    "MAX_LEVERAGE": ParameterDefinition(
        key="MAX_LEVERAGE",
        value=125, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.INT,
        description="Maksimum kaldıraç (Binance limiti)",
        min_value=1,
        max_value=125 # TODO: Extract Magic Number to Constant
    ),
    "FUTURES_DEFAULT_LEVERAGE": ParameterDefinition(
        key="FUTURES_DEFAULT_LEVERAGE",
        value=3, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.INT,
        description="Varsayılan futures kaldıracı",
        min_value=1,
        max_value=20 # TODO: Extract Magic Number to Constant
    ),
    
    # Trade Amounts
    "MIN_TRADE_AMOUNT_USDT": ParameterDefinition(
        key="MIN_TRADE_AMOUNT_USDT",
        value=10.0,
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Minimum işlem tutarı",
        min_value=5.0, # TODO: Extract Magic Number to Constant
        max_value=100.0,
        unit="USDT"
    ),
    "WHALE_THRESHOLD_USDT": ParameterDefinition(
        key="WHALE_THRESHOLD_USDT",
        value=10000.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="TWAP tetikleme eşiği",
        min_value=1000.0,
        max_value=100000.0, # TODO: Extract Magic Number to Constant
        unit="USDT"
    ),
    
    # Confidence Thresholds (Mutable versions)
    "NO_TRADE_THRESHOLD": ParameterDefinition(
        key="NO_TRADE_THRESHOLD",
        value=0.75, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="İşlem yapılmayacak güven eşiği",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=1.0,
        unit="%"
    ),
    "DEFAULT_CONFIDENCE": ParameterDefinition(
        key="DEFAULT_CONFIDENCE",
        value=0.6, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Varsayılan güven skoru",
        min_value=0.3, # TODO: Extract Magic Number to Constant
        max_value=0.9, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "HIGH_CONFIDENCE": ParameterDefinition(
        key="HIGH_CONFIDENCE",
        value=0.85, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Yüksek güven skoru eşiği",
        min_value=0.7, # TODO: Extract Magic Number to Constant
        max_value=0.99, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    
    # Fees
    "TRADING_FEE_RATE": ParameterDefinition(
        key="TRADING_FEE_RATE",
        value=0.001, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Trading fee oranı",
        min_value=0.0001, # TODO: Extract Magic Number to Constant
        max_value=0.01, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "TRADING_FEE_PCT": ParameterDefinition(
        key="TRADING_FEE_PCT",
        value=0.1, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Binance fee yüzdesi",
        min_value=0.01, # TODO: Extract Magic Number to Constant
        max_value=0.5, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    
    # Take Profit / Stop Loss (Mutable)
    "DEFAULT_SL_PCT": ParameterDefinition(
        key="DEFAULT_SL_PCT",
        value=30.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Varsayılan stop loss yüzdesi",
        min_value=1.0,
        max_value=50.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "DEFAULT_TP_PCT": ParameterDefinition(
        key="DEFAULT_TP_PCT",
        value=0.5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Varsayılan take profit yüzdesi",
        min_value=0.1, # TODO: Extract Magic Number to Constant
        max_value=10.0,
        unit="%"
    ),
    "ELITE_TP_PCT": ParameterDefinition(
        key="ELITE_TP_PCT",
        value=3.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Elite mode take profit (95%+ güven)",
        min_value=1.0,
        max_value=10.0,
        unit="%"
    ),
    "MIN_TAKE_PROFIT_PERCENT": ParameterDefinition(
        key="MIN_TAKE_PROFIT_PERCENT",
        value=5.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Minimum take profit yüzdesi",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=20.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    
    # Score Thresholds
    "MIN_TREND_SCORE": ParameterDefinition(
        key="MIN_TREND_SCORE",
        value=0.2, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Minimum trend skoru",
        min_value=0.0,
        max_value=1.0
    ),
    "MIN_SIGNAL_SCORE": ParameterDefinition(
        key="MIN_SIGNAL_SCORE",
        value=0.2, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Minimum sinyal skoru",
        min_value=0.0,
        max_value=1.0
    ),
    
    # TWAP
    "TWAP_DURATION_MINUTES": ParameterDefinition(
        key="TWAP_DURATION_MINUTES",
        value=30, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.INT,
        description="TWAP süresi",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=120, # TODO: Extract Magic Number to Constant
        unit="minutes"
    ),
    
    # Trading Formulas
    "MMR": ParameterDefinition(
        key="MMR",
        value=0.004, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Maintenance Margin Rate",
        min_value=0.001, # TODO: Extract Magic Number to Constant
        max_value=0.01, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "FUTURES_FEE_RATE": ParameterDefinition(
        key="FUTURES_FEE_RATE",
        value=0.0004, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.TRADING,
        data_type=ParameterType.FLOAT,
        description="Futures Taker Fee",
        min_value=0.0001, # TODO: Extract Magic Number to Constant
        max_value=0.001, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
}
# =============================================================================
# 3. RISK MANAGEMENT PARAMETERS
# =============================================================================
RISK_PARAMETERS: Dict[str, ParameterDefinition] = {
    # Dynamic Position Sizing
    "TARGET_RISK_PERCENT": ParameterDefinition(
        key="TARGET_RISK_PERCENT",
        value=0.01, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Trade başına risk yüzdesi",
        min_value=0.001, # TODO: Extract Magic Number to Constant
        max_value=0.05, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "ATR_SL_MULTIPLIER": ParameterDefinition(
        key="ATR_SL_MULTIPLIER",
        value=2.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="ATR stop-loss çarpanı",
        min_value=1.0,
        max_value=5.0 # TODO: Extract Magic Number to Constant
    ),
    "REFERENCE_ATR_PERCENT": ParameterDefinition(
        key="REFERENCE_ATR_PERCENT",
        value=0.02, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Referans günlük ATR yüzdesi",
        min_value=0.01, # TODO: Extract Magic Number to Constant
        max_value=0.1, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "MAX_POSITION_FRACTION": ParameterDefinition(
        key="MAX_POSITION_FRACTION",
        value=1.0,
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Maksimum pozisyon oranı",
        min_value=0.1, # TODO: Extract Magic Number to Constant
        max_value=1.0
    ),
    "MIN_POSITION_FRACTION": ParameterDefinition(
        key="MIN_POSITION_FRACTION",
        value=0.1, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Minimum pozisyon oranı",
        min_value=0.01, # TODO: Extract Magic Number to Constant
        max_value=0.5 # TODO: Extract Magic Number to Constant
    ),
    
    # Covariance Shield
    "CORRELATION_THRESHOLD": ParameterDefinition(
        key="CORRELATION_THRESHOLD",
        value=0.80, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Korelasyon eşiği",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=0.99, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "MAX_GROUP_EXPOSURE": ParameterDefinition(
        key="MAX_GROUP_EXPOSURE",
        value=0.50, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Korelasyonlu grup maksimum exposure",
        min_value=0.1, # TODO: Extract Magic Number to Constant
        max_value=1.0,
        unit="%"
    ),
    "DEFAULT_CORRELATION": ParameterDefinition(
        key="DEFAULT_CORRELATION",
        value=0.60, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Bilinmeyen çiftler için varsayılan korelasyon",
        min_value=0.3, # TODO: Extract Magic Number to Constant
        max_value=0.9 # TODO: Extract Magic Number to Constant
    ),
    
    # Futures Risk
    "FUTURES_LIQUIDATION_WARNING": ParameterDefinition(
        key="FUTURES_LIQUIDATION_WARNING",
        value=0.05, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Likidasyona yaklaşma uyarısı",
        min_value=0.02, # TODO: Extract Magic Number to Constant
        max_value=0.15, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "FUTURES_LIQUIDATION_SAFETY": ParameterDefinition(
        key="FUTURES_LIQUIDATION_SAFETY",
        value=0.02, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Likidasyon güvenlik marjı",
        min_value=0.01, # TODO: Extract Magic Number to Constant
        max_value=0.1, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "FUTURES_DEFAULT_RISK": ParameterDefinition(
        key="FUTURES_DEFAULT_RISK",
        value=0.05, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Varsayılan futures risk oranı",
        min_value=0.01, # TODO: Extract Magic Number to Constant
        max_value=0.2, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    
    # Daily Limits
    "MAX_DAILY_LOSS_PCT": ParameterDefinition(
        key="MAX_DAILY_LOSS_PCT",
        value=5.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Günlük maksimum kayıp yüzdesi",
        min_value=1.0,
        max_value=20.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "MAX_DRAWDOWN_PCT": ParameterDefinition(
        key="MAX_DRAWDOWN_PCT",
        value=20.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RISK,
        data_type=ParameterType.FLOAT,
        description="Maksimum drawdown yüzdesi",
        min_value=5.0, # TODO: Extract Magic Number to Constant
        max_value=50.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
}
# =============================================================================
# 4. INDICATOR PARAMETERS
# =============================================================================
INDICATOR_PARAMETERS: Dict[str, ParameterDefinition] = {
    # RSI
    "RSI_PERIOD": ParameterDefinition(
        key="RSI_PERIOD",
        value=14, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="RSI periyodu",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=50 # TODO: Extract Magic Number to Constant
    ),
    "RSI_OVERBOUGHT": ParameterDefinition(
        key="RSI_OVERBOUGHT",
        value=70, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="RSI aşırı alım seviyesi",
        min_value=60,
        max_value=90 # TODO: Extract Magic Number to Constant
    ),
    "RSI_OVERSOLD": ParameterDefinition(
        key="RSI_OVERSOLD",
        value=30, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="RSI aşırı satım seviyesi",
        min_value=10,
        max_value=40 # TODO: Extract Magic Number to Constant
    ),
    "RSI_BUY_MIN": ParameterDefinition(
        key="RSI_BUY_MIN",
        value=15, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Alım için minimum RSI",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=40 # TODO: Extract Magic Number to Constant
    ),
    "RSI_BUY_MAX": ParameterDefinition(
        key="RSI_BUY_MAX",
        value=85, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Alım için maksimum RSI",
        min_value=60,
        max_value=95 # TODO: Extract Magic Number to Constant
    ),
    "RSI_EXTREME_OVERBOUGHT": ParameterDefinition(
        key="RSI_EXTREME_OVERBOUGHT",
        value=90, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Aşırı alım seviyesi",
        min_value=80, # TODO: Extract Magic Number to Constant
        max_value=99 # TODO: Extract Magic Number to Constant
    ),
    "RSI_EXTREME_OVERSOLD": ParameterDefinition(
        key="RSI_EXTREME_OVERSOLD",
        value=10,
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Aşırı satım seviyesi",
        min_value=1,
        max_value=20 # TODO: Extract Magic Number to Constant
    ),
    
    # Moving Averages
    "SMA_FAST_PERIOD": ParameterDefinition(
        key="SMA_FAST_PERIOD",
        value=10,
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Hızlı SMA periyodu",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=30 # TODO: Extract Magic Number to Constant
    ),
    "SMA_SLOW_PERIOD": ParameterDefinition(
        key="SMA_SLOW_PERIOD",
        value=30, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Yavaş SMA periyodu",
        min_value=20, # TODO: Extract Magic Number to Constant
        max_value=100
    ),
    "EMA_FAST_PERIOD": ParameterDefinition(
        key="EMA_FAST_PERIOD",
        value=12, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Hızlı EMA periyodu",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=30 # TODO: Extract Magic Number to Constant
    ),
    "EMA_SLOW_PERIOD": ParameterDefinition(
        key="EMA_SLOW_PERIOD",
        value=26, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Yavaş EMA periyodu",
        min_value=15, # TODO: Extract Magic Number to Constant
        max_value=60
    ),
    
    # MACD
    "MACD_SIGNAL_PERIOD": ParameterDefinition(
        key="MACD_SIGNAL_PERIOD",
        value=9, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="MACD sinyal periyodu",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=20 # TODO: Extract Magic Number to Constant
    ),
    
    # Bollinger Bands
    "BOLLINGER_PERIOD": ParameterDefinition(
        key="BOLLINGER_PERIOD",
        value=20, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Bollinger periyodu",
        min_value=10,
        max_value=50 # TODO: Extract Magic Number to Constant
    ),
    "BOLLINGER_STD": ParameterDefinition(
        key="BOLLINGER_STD",
        value=2.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="Bollinger standart sapma",
        min_value=1.0,
        max_value=4.0 # TODO: Extract Magic Number to Constant
    ),
    
    # ATR
    "ATR_PERIOD": ParameterDefinition(
        key="ATR_PERIOD",
        value=14, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="ATR periyodu",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=30 # TODO: Extract Magic Number to Constant
    ),
    
    # Stochastic
    "STOCHASTIC_K_PERIOD": ParameterDefinition(
        key="STOCHASTIC_K_PERIOD",
        value=14, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Stochastic K periyodu",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=30 # TODO: Extract Magic Number to Constant
    ),
    "STOCHASTIC_D_PERIOD": ParameterDefinition(
        key="STOCHASTIC_D_PERIOD",
        value=3, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Stochastic D periyodu",
        min_value=2, # TODO: Extract Magic Number to Constant
        max_value=10
    ),
    "STOCHASTIC_OVERBOUGHT": ParameterDefinition(
        key="STOCHASTIC_OVERBOUGHT",
        value=80, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Stochastic aşırı alım",
        min_value=70, # TODO: Extract Magic Number to Constant
        max_value=95 # TODO: Extract Magic Number to Constant
    ),
    "STOCHASTIC_OVERSOLD": ParameterDefinition(
        key="STOCHASTIC_OVERSOLD",
        value=20, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Stochastic aşırı satım",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=30 # TODO: Extract Magic Number to Constant
    ),
    
    # CCI
    "CCI_PERIOD": ParameterDefinition(
        key="CCI_PERIOD",
        value=20, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="CCI periyodu",
        min_value=10,
        max_value=50 # TODO: Extract Magic Number to Constant
    ),
    "CCI_OVERBOUGHT": ParameterDefinition(
        key="CCI_OVERBOUGHT",
        value=100,
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="CCI aşırı alım",
        min_value=80, # TODO: Extract Magic Number to Constant
        max_value=200 # TODO: Extract Magic Number to Constant
    ),
    "CCI_OVERSOLD": ParameterDefinition(
        key="CCI_OVERSOLD",
        value=-100,
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="CCI aşırı satım",
        min_value=-200, # TODO: Extract Magic Number to Constant
        max_value=-80 # TODO: Extract Magic Number to Constant
    ),
    
    # Williams %R
    "WILLIAMS_PERIOD": ParameterDefinition(
        key="WILLIAMS_PERIOD",
        value=14, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Williams %R periyodu",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=30 # TODO: Extract Magic Number to Constant
    ),
    "WILLIAMS_OVERBOUGHT": ParameterDefinition(
        key="WILLIAMS_OVERBOUGHT",
        value=-20, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Williams aşırı alım",
        min_value=-30, # TODO: Extract Magic Number to Constant
        max_value=-10
    ),
    "WILLIAMS_OVERSOLD": ParameterDefinition(
        key="WILLIAMS_OVERSOLD",
        value=-80, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Williams aşırı satım",
        min_value=-95, # TODO: Extract Magic Number to Constant
        max_value=-70 # TODO: Extract Magic Number to Constant
    ),
    
    # MFI
    "MFI_PERIOD": ParameterDefinition(
        key="MFI_PERIOD",
        value=14, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="MFI periyodu",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=30 # TODO: Extract Magic Number to Constant
    ),
    "MFI_OVERBOUGHT": ParameterDefinition(
        key="MFI_OVERBOUGHT",
        value=80, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="MFI aşırı alım",
        min_value=70, # TODO: Extract Magic Number to Constant
        max_value=95 # TODO: Extract Magic Number to Constant
    ),
    "MFI_OVERSOLD": ParameterDefinition(
        key="MFI_OVERSOLD",
        value=20, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="MFI aşırı satım",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=30 # TODO: Extract Magic Number to Constant
    ),
    
    # Keltner Channels
    "KELTNER_EMA_PERIOD": ParameterDefinition(
        key="KELTNER_EMA_PERIOD",
        value=20, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Keltner EMA periyodu",
        min_value=10,
        max_value=50 # TODO: Extract Magic Number to Constant
    ),
    "KELTNER_ATR_PERIOD": ParameterDefinition(
        key="KELTNER_ATR_PERIOD",
        value=10,
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="Keltner ATR periyodu",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=30 # TODO: Extract Magic Number to Constant
    ),
    "KELTNER_MULTIPLIER": ParameterDefinition(
        key="KELTNER_MULTIPLIER",
        value=2.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="Keltner çarpanı",
        min_value=1.0,
        max_value=4.0 # TODO: Extract Magic Number to Constant
    ),
    
    # SuperTrend
    "SUPERTREND_PERIOD": ParameterDefinition(
        key="SUPERTREND_PERIOD",
        value=10,
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.INT,
        description="SuperTrend periyodu",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=30 # TODO: Extract Magic Number to Constant
    ),
    "SUPERTREND_MULTIPLIER": ParameterDefinition(
        key="SUPERTREND_MULTIPLIER",
        value=3.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="SuperTrend çarpanı",
        min_value=1.0,
        max_value=5.0 # TODO: Extract Magic Number to Constant
    ),
}
# =============================================================================
# 5. VOLATILITY PARAMETERS
# =============================================================================
VOLATILITY_PARAMETERS: Dict[str, ParameterDefinition] = {
    "MIN_3H_CHANGE_PCT": ParameterDefinition(
        key="MIN_3H_CHANGE_PCT",
        value=0.05, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="3 saatlik minimum değişim",
        min_value=0.01, # TODO: Extract Magic Number to Constant
        max_value=0.2, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "HIGH_VOLATILITY_PCT": ParameterDefinition(
        key="HIGH_VOLATILITY_PCT",
        value=5.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="Yüksek volatilite eşiği",
        min_value=2.0, # TODO: Extract Magic Number to Constant
        max_value=15.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "LOW_VOLATILITY_PCT": ParameterDefinition(
        key="LOW_VOLATILITY_PCT",
        value=1.0,
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="Düşük volatilite eşiği",
        min_value=0.1, # TODO: Extract Magic Number to Constant
        max_value=3.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "VOLATILITY_THRESHOLD_3H": ParameterDefinition(
        key="VOLATILITY_THRESHOLD_3H",
        value=2.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="3 saatlik volatilite filtre eşiği",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=5.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
}
# =============================================================================
# 6. EXECUTION PARAMETERS
# =============================================================================
EXECUTION_PARAMETERS: Dict[str, ParameterDefinition] = {
    # Smart Execution
    "LARGE_ORDER_THRESHOLD": ParameterDefinition(
        key="LARGE_ORDER_THRESHOLD",
        value=10000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.FLOAT,
        description="Büyük emir eşiği (TWAP tetikler)",
        min_value=1000,
        max_value=100000, # TODO: Extract Magic Number to Constant
        unit="USDT"
    ),
    "MAX_VOLUME_IMPACT": ParameterDefinition(
        key="MAX_VOLUME_IMPACT",
        value=0.001, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.FLOAT,
        description="Slice başına maksimum hacim etkisi",
        min_value=0.0001, # TODO: Extract Magic Number to Constant
        max_value=0.01, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "DEFAULT_TWAP_DURATION": ParameterDefinition(
        key="DEFAULT_TWAP_DURATION",
        value=1800, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.INT,
        description="Varsayılan TWAP süresi",
        min_value=300, # TODO: Extract Magic Number to Constant
        max_value=7200, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "MIN_SLICES": ParameterDefinition(
        key="MIN_SLICES",
        value=5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.INT,
        description="Minimum slice sayısı",
        min_value=2, # TODO: Extract Magic Number to Constant
        max_value=20 # TODO: Extract Magic Number to Constant
    ),
    "MAX_SLICES": ParameterDefinition(
        key="MAX_SLICES",
        value=50, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.INT,
        description="Maksimum slice sayısı",
        min_value=10,
        max_value=200 # TODO: Extract Magic Number to Constant
    ),
    "MAX_SLIPPAGE_PCT": ParameterDefinition(
        key="MAX_SLIPPAGE_PCT",
        value=0.5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.FLOAT,
        description="Maksimum slippage yüzdesi",
        min_value=0.1, # TODO: Extract Magic Number to Constant
        max_value=2.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    
    # Algo Orders
    "ALGO_TWAP_DURATION": ParameterDefinition(
        key="ALGO_TWAP_DURATION",
        value=60,
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.INT,
        description="Algo TWAP süresi",
        min_value=10,
        max_value=240, # TODO: Extract Magic Number to Constant
        unit="minutes"
    ),
    "ALGO_SLICE_COUNT": ParameterDefinition(
        key="ALGO_SLICE_COUNT",
        value=10,
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.INT,
        description="Algo slice sayısı",
        min_value=3, # TODO: Extract Magic Number to Constant
        max_value=50 # TODO: Extract Magic Number to Constant
    ),
    "ALGO_RANDOMIZE_PCT": ParameterDefinition(
        key="ALGO_RANDOMIZE_PCT",
        value=5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.INT,
        description="Algo randomize yüzdesi",
        min_value=0,
        max_value=20, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "ALGO_VOLUME_PARTICIPATION": ParameterDefinition(
        key="ALGO_VOLUME_PARTICIPATION",
        value=10,
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.INT,
        description="Hacim katılım yüzdesi",
        min_value=1,
        max_value=30, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "ALGO_POV_PARTICIPATION": ParameterDefinition(
        key="ALGO_POV_PARTICIPATION",
        value=5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.INT,
        description="POV katılım yüzdesi",
        min_value=1,
        max_value=20, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "ALGO_POV_DURATION": ParameterDefinition(
        key="ALGO_POV_DURATION",
        value=120, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXECUTION,
        data_type=ParameterType.INT,
        description="POV süresi",
        min_value=30, # TODO: Extract Magic Number to Constant
        max_value=480, # TODO: Extract Magic Number to Constant
        unit="minutes"
    ),
}
# =============================================================================
# 7. PORTFOLIO PARAMETERS
# =============================================================================
PORTFOLIO_PARAMETERS: Dict[str, ParameterDefinition] = {
    # Tier Thresholds
    "TIER_1_MAX": ParameterDefinition(
        key="TIER_1_MAX",
        value=1000,
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Tier 1 (Acceleration) maksimum bakiye",
        min_value=100,
        max_value=5000, # TODO: Extract Magic Number to Constant
        unit="USDT"
    ),
    "TIER_2_MAX": ParameterDefinition(
        key="TIER_2_MAX",
        value=100000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Tier 2 (Compounding) maksimum bakiye",
        min_value=10000, # TODO: Extract Magic Number to Constant
        max_value=500000, # TODO: Extract Magic Number to Constant
        unit="USDT"
    ),
    
    # Base Position Percentages
    "TIER_1_BASE_PCT": ParameterDefinition(
        key="TIER_1_BASE_PCT",
        value=0.30, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Tier 1 baz pozisyon yüzdesi",
        min_value=0.1, # TODO: Extract Magic Number to Constant
        max_value=0.5, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "TIER_2_BASE_PCT": ParameterDefinition(
        key="TIER_2_BASE_PCT",
        value=0.15, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Tier 2 baz pozisyon yüzdesi",
        min_value=0.05, # TODO: Extract Magic Number to Constant
        max_value=0.3, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "TIER_3_BASE_PCT": ParameterDefinition(
        key="TIER_3_BASE_PCT",
        value=0.05, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Tier 3 (Sovereign) baz pozisyon yüzdesi",
        min_value=0.01, # TODO: Extract Magic Number to Constant
        max_value=0.15, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    
    # Multipliers
    "AMBITION_FACTOR": ParameterDefinition(
        key="AMBITION_FACTOR",
        value=2.8, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Ambition faktörü",
        min_value=1.0,
        max_value=5.0 # TODO: Extract Magic Number to Constant
    ),
    "FUTURES_MULTIPLIER": ParameterDefinition(
        key="FUTURES_MULTIPLIER",
        value=0.6, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Futures risk azaltma çarpanı",
        min_value=0.1, # TODO: Extract Magic Number to Constant
        max_value=1.0
    ),
    "SPOT_MULTIPLIER": ParameterDefinition(
        key="SPOT_MULTIPLIER",
        value=1.0,
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Spot tam alokasyon çarpanı",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=1.5 # TODO: Extract Magic Number to Constant
    ),
    
    # Reserve
    "BASE_RESERVE_PCT": ParameterDefinition(
        key="BASE_RESERVE_PCT",
        value=0.33, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Baz rezerv yüzdesi",
        min_value=0.2, # TODO: Extract Magic Number to Constant
        max_value=0.5, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "DEFENSIVE_RESERVE_ADD": ParameterDefinition(
        key="DEFENSIVE_RESERVE_ADD",
        value=0.10, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Kayıp serisinde ek rezerv",
        min_value=0.05, # TODO: Extract Magic Number to Constant
        max_value=0.2, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    
    # Exchange Minimums
    "BINANCE_MIN_ORDER": ParameterDefinition(
        key="BINANCE_MIN_ORDER",
        value=10.1, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Binance minimum emir tutarı",
        min_value=10.0,
        max_value=15.0, # TODO: Extract Magic Number to Constant
        unit="USDT"
    ),
    "MIN_BALANCE_THRESHOLD": ParameterDefinition(
        key="MIN_BALANCE_THRESHOLD",
        value=5.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Kritik bakiye seviyesi",
        min_value=1.0,
        max_value=20.0, # TODO: Extract Magic Number to Constant
        unit="USDT"
    ),
    
    # Position Config
    "POSITION_COOLDOWN_MINUTES": ParameterDefinition(
        key="POSITION_COOLDOWN_MINUTES",
        value=15, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.INT,
        description="Pozisyon bekleme süresi",
        min_value=1,
        max_value=60,
        unit="minutes"
    ),
    "MIN_POSITION_PERCENT": ParameterDefinition(
        key="MIN_POSITION_PERCENT",
        value=2.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Minimum pozisyon yüzdesi",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=10.0,
        unit="%"
    ),
    "MAX_POSITION_PERCENT": ParameterDefinition(
        key="MAX_POSITION_PERCENT",
        value=20.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Maksimum pozisyon yüzdesi",
        min_value=5.0, # TODO: Extract Magic Number to Constant
        max_value=50.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "BASE_POSITION_PERCENT": ParameterDefinition(
        key="BASE_POSITION_PERCENT",
        value=5.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.PORTFOLIO,
        data_type=ParameterType.FLOAT,
        description="Baz pozisyon yüzdesi",
        min_value=1.0,
        max_value=20.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
}
# =============================================================================
# 8. RATE LIMIT PARAMETERS
# =============================================================================
RATE_LIMIT_PARAMETERS: Dict[str, ParameterDefinition] = {
    # Binance Limits
    "BINANCE_REQUEST_WEIGHT_LIMIT": ParameterDefinition(
        key="BINANCE_REQUEST_WEIGHT_LIMIT",
        value=6000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RATE_LIMIT,
        data_type=ParameterType.INT,
        description="Binance IP başına dakikalık istek limiti",
        min_value=1000,
        max_value=6000 # TODO: Extract Magic Number to Constant
    ),
    "BINANCE_ORDER_LIMIT_10S": ParameterDefinition(
        key="BINANCE_ORDER_LIMIT_10S",
        value=100,
        category=ParameterCategory.RATE_LIMIT,
        data_type=ParameterType.INT,
        description="10 saniyede maksimum emir",
        min_value=10,
        max_value=100
    ),
    "BINANCE_ORDER_LIMIT_24H": ParameterDefinition(
        key="BINANCE_ORDER_LIMIT_24H",
        value=200000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RATE_LIMIT,
        data_type=ParameterType.INT,
        description="24 saatte maksimum emir",
        min_value=10000, # TODO: Extract Magic Number to Constant
        max_value=200000 # TODO: Extract Magic Number to Constant
    ),
    
    # Safety Buffer
    "SAFETY_BUFFER_PCT": ParameterDefinition(
        key="SAFETY_BUFFER_PCT",
        value=0.85, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RATE_LIMIT,
        data_type=ParameterType.FLOAT,
        description="Güvenlik tamponu - %85'te dur",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=0.95, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    
    # System Limits
    "SYSTEM_LIMIT_PER_MINUTE": ParameterDefinition(
        key="SYSTEM_LIMIT_PER_MINUTE",
        value=1800, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RATE_LIMIT,
        data_type=ParameterType.INT,
        description="Dakikalık sistem limiti",
        min_value=100,
        max_value=5000 # TODO: Extract Magic Number to Constant
    ),
    "SYSTEM_LIMIT_PER_HOUR": ParameterDefinition(
        key="SYSTEM_LIMIT_PER_HOUR",
        value=108000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RATE_LIMIT,
        data_type=ParameterType.INT,
        description="Saatlik sistem limiti",
        min_value=1000,
        max_value=300000 # TODO: Extract Magic Number to Constant
    ),
    "SYSTEM_LIMIT_PER_DAY": ParameterDefinition(
        key="SYSTEM_LIMIT_PER_DAY",
        value=2592000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.RATE_LIMIT,
        data_type=ParameterType.INT,
        description="Günlük sistem limiti",
        min_value=10000, # TODO: Extract Magic Number to Constant
        max_value=5000000 # TODO: Extract Magic Number to Constant
    ),
}
# =============================================================================
# 9. BOT PARAMETERS
# =============================================================================
BOT_PARAMETERS: Dict[str, ParameterDefinition] = {
    # Grid Bot
    "GRID_DEFAULT_GRIDS": ParameterDefinition(
        key="GRID_DEFAULT_GRIDS",
        value=10,
        category=ParameterCategory.BOT,
        data_type=ParameterType.INT,
        description="Varsayılan grid sayısı",
        min_value=2, # TODO: Extract Magic Number to Constant
        max_value=200 # TODO: Extract Magic Number to Constant
    ),
    "GRID_MIN_GRIDS": ParameterDefinition(
        key="GRID_MIN_GRIDS",
        value=2, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.INT,
        description="Minimum grid sayısı",
        min_value=2, # TODO: Extract Magic Number to Constant
        max_value=10
    ),
    "GRID_MAX_GRIDS": ParameterDefinition(
        key="GRID_MAX_GRIDS",
        value=200, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.INT,
        description="Maksimum grid sayısı",
        min_value=50, # TODO: Extract Magic Number to Constant
        max_value=500 # TODO: Extract Magic Number to Constant
    ),
    "GRID_DEFAULT_INVESTMENT": ParameterDefinition(
        key="GRID_DEFAULT_INVESTMENT",
        value=100,
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Varsayılan grid yatırımı",
        min_value=10,
        max_value=10000, # TODO: Extract Magic Number to Constant
        unit="USDT"
    ),
    "GRID_TRAILING_TRIGGER": ParameterDefinition(
        key="GRID_TRAILING_TRIGGER",
        value=2.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Grid trailing tetikleme yüzdesi",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=10.0,
        unit="%"
    ),
    
    # DCA Bot
    "DCA_SAFETY_ORDERS": ParameterDefinition(
        key="DCA_SAFETY_ORDERS",
        value=5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.INT,
        description="DCA güvenlik emir sayısı",
        min_value=1,
        max_value=20 # TODO: Extract Magic Number to Constant
    ),
    "DCA_SAFETY_ORDER_STEP": ParameterDefinition(
        key="DCA_SAFETY_ORDER_STEP",
        value=2.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="DCA güvenlik emir adımı",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=10.0,
        unit="%"
    ),
    "DCA_VOLUME_SCALE": ParameterDefinition(
        key="DCA_VOLUME_SCALE",
        value=1.5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="DCA hacim ölçeği",
        min_value=1.0,
        max_value=3.0 # TODO: Extract Magic Number to Constant
    ),
    "DCA_STEP_SCALE": ParameterDefinition(
        key="DCA_STEP_SCALE",
        value=1.2, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="DCA adım ölçeği",
        min_value=1.0,
        max_value=2.0 # TODO: Extract Magic Number to Constant
    ),
    "DCA_TAKE_PROFIT": ParameterDefinition(
        key="DCA_TAKE_PROFIT",
        value=3.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="DCA take profit yüzdesi",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=10.0,
        unit="%"
    ),
    "DCA_TRAILING_TP_DEVIATION": ParameterDefinition(
        key="DCA_TRAILING_TP_DEVIATION",
        value=0.5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="DCA trailing TP sapması",
        min_value=0.1, # TODO: Extract Magic Number to Constant
        max_value=2.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    
    # Auto Invest
    "AUTO_INVEST_DIP_THRESHOLD": ParameterDefinition(
        key="AUTO_INVEST_DIP_THRESHOLD",
        value=5.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Auto invest dip eşiği",
        min_value=1.0,
        max_value=20.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "AUTO_INVEST_DIP_MULTIPLIER": ParameterDefinition(
        key="AUTO_INVEST_DIP_MULTIPLIER",
        value=2.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Auto invest dip çarpanı",
        min_value=1.0,
        max_value=5.0 # TODO: Extract Magic Number to Constant
    ),
    
    # Rebalance
    "REBALANCE_THRESHOLD": ParameterDefinition(
        key="REBALANCE_THRESHOLD",
        value=5.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Rebalance eşiği",
        min_value=1.0,
        max_value=20.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "REBALANCE_MIN_TRADE_VALUE": ParameterDefinition(
        key="REBALANCE_MIN_TRADE_VALUE",
        value=10.0,
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Rebalance minimum işlem değeri",
        min_value=5.0, # TODO: Extract Magic Number to Constant
        max_value=100.0,
        unit="USDT"
    ),
    "REBALANCE_SMART_MODE_DEVIATION": ParameterDefinition(
        key="REBALANCE_SMART_MODE_DEVIATION",
        value=3.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Smart mode sapma yüzdesi",
        min_value=1.0,
        max_value=10.0,
        unit="%"
    ),
    
    # Copy Trading
    "COPY_MAX_POSITION": ParameterDefinition(
        key="COPY_MAX_POSITION",
        value=20.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Copy trading maksimum pozisyon",
        min_value=5.0, # TODO: Extract Magic Number to Constant
        max_value=50.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "COPY_SIZE_MULTIPLIER": ParameterDefinition(
        key="COPY_SIZE_MULTIPLIER",
        value=1.0,
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Copy trading boyut çarpanı",
        min_value=0.1, # TODO: Extract Magic Number to Constant
        max_value=5.0 # TODO: Extract Magic Number to Constant
    ),
    "COPY_MAX_DAILY_TRADES": ParameterDefinition(
        key="COPY_MAX_DAILY_TRADES",
        value=20, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.INT,
        description="Günlük maksimum copy trade",
        min_value=1,
        max_value=100
    ),
    "COPY_MAX_DRAWDOWN": ParameterDefinition(
        key="COPY_MAX_DRAWDOWN",
        value=10.0,
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Copy trading maksimum drawdown",
        min_value=2.0, # TODO: Extract Magic Number to Constant
        max_value=30.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    
    # Scalping
    "SCALPING_TP_PCT": ParameterDefinition(
        key="SCALPING_TP_PCT",
        value=0.005, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Scalping take profit",
        min_value=0.001, # TODO: Extract Magic Number to Constant
        max_value=0.02, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "SCALPING_SL_PCT": ParameterDefinition(
        key="SCALPING_SL_PCT",
        value=0.003, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Scalping stop loss",
        min_value=0.001, # TODO: Extract Magic Number to Constant
        max_value=0.01, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "SCALPING_TRIGGER_THRESHOLD": ParameterDefinition(
        key="SCALPING_TRIGGER_THRESHOLD",
        value=0.1, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.BOT,
        data_type=ParameterType.FLOAT,
        description="Scalping tetikleme eşiği",
        min_value=0.01, # TODO: Extract Magic Number to Constant
        max_value=0.5, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
}
# =============================================================================
# 10. NOTIFICATION PARAMETERS
# =============================================================================
NOTIFICATION_PARAMETERS: Dict[str, ParameterDefinition] = {
    "MIN_PROFIT_FOR_EMAIL_PCT": ParameterDefinition(
        key="MIN_PROFIT_FOR_EMAIL_PCT",
        value=2.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.NOTIFICATION,
        data_type=ParameterType.FLOAT,
        description="Email için minimum kâr yüzdesi",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=10.0,
        unit="%"
    ),
    "MIN_LOSS_FOR_ALERT_PCT": ParameterDefinition(
        key="MIN_LOSS_FOR_ALERT_PCT",
        value=5.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.NOTIFICATION,
        data_type=ParameterType.FLOAT,
        description="Uyarı için minimum kayıp yüzdesi",
        min_value=1.0,
        max_value=20.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "PRICE_ALERT_CHANGE_PCT": ParameterDefinition(
        key="PRICE_ALERT_CHANGE_PCT",
        value=3.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.NOTIFICATION,
        data_type=ParameterType.FLOAT,
        description="Fiyat uyarısı için değişim yüzdesi",
        min_value=1.0,
        max_value=10.0,
        unit="%"
    ),
    "VOLUME_SPIKE_MULTIPLIER": ParameterDefinition(
        key="VOLUME_SPIKE_MULTIPLIER",
        value=3.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.NOTIFICATION,
        data_type=ParameterType.FLOAT,
        description="Hacim spike çarpanı",
        min_value=1.5, # TODO: Extract Magic Number to Constant
        max_value=10.0
    ),
}
# =============================================================================
# 11. SYSTEM PARAMETERS
# =============================================================================
SYSTEM_PARAMETERS: Dict[str, ParameterDefinition] = {
    # Maintenance Intervals
    "LOG_ROTATION_INTERVAL": ParameterDefinition(
        key="LOG_ROTATION_INTERVAL",
        value=86400,
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Log rotasyon aralığı",
        min_value=3600,
        max_value=604800, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "DATA_RETENTION_INTERVAL": ParameterDefinition(
        key="DATA_RETENTION_INTERVAL",
        value=604800, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Veri saklama aralığı",
        min_value=86400,
        max_value=2592000, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "TEMP_CLEANUP_INTERVAL": ParameterDefinition(
        key="TEMP_CLEANUP_INTERVAL",
        value=86400,
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Geçici dosya temizleme aralığı",
        min_value=3600,
        max_value=604800, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    
    # Watchdog
    "WATCHDOG_CHECK_INTERVAL": ParameterDefinition(
        key="WATCHDOG_CHECK_INTERVAL",
        value=30, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Watchdog kontrol aralığı",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=120, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "MAX_ORDER_AGE": ParameterDefinition(
        key="MAX_ORDER_AGE",
        value=300, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Maksimum emir yaşı",
        min_value=60,
        max_value=3600,
        unit="seconds"
    ),
    "STALE_POSITION_HOURS": ParameterDefinition(
        key="STALE_POSITION_HOURS",
        value=24,
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Eski pozisyon eşiği",
        min_value=1,
        max_value=168, # TODO: Extract Magic Number to Constant
        unit="hours"
    ),
    "MAX_LATENCY_MS": ParameterDefinition(
        key="MAX_LATENCY_MS",
        value=250, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Maksimum gecikme",
        min_value=50, # TODO: Extract Magic Number to Constant
        max_value=1000,
        unit="ms"
    ),
    
    # User Data Stream
    "KEEPALIVE_INTERVAL": ParameterDefinition(
        key="KEEPALIVE_INTERVAL",
        value=1800, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Keepalive aralığı",
        min_value=300, # TODO: Extract Magic Number to Constant
        max_value=3600,
        unit="seconds"
    ),
    "API_TIMEOUT": ParameterDefinition(
        key="API_TIMEOUT",
        value=10,
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="API timeout",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=60,
        unit="seconds"
    ),
    "WS_PING_INTERVAL": ParameterDefinition(
        key="WS_PING_INTERVAL",
        value=20, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="WebSocket ping aralığı",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=60,
        unit="seconds"
    ),
    "WS_RECV_TIMEOUT": ParameterDefinition(
        key="WS_RECV_TIMEOUT",
        value=60,
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="WebSocket receive timeout",
        min_value=10,
        max_value=120, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "RETRY_DELAY": ParameterDefinition(
        key="RETRY_DELAY",
        value=5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Yeniden deneme gecikmesi",
        min_value=1,
        max_value=30, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "MAX_RETRY_DELAY": ParameterDefinition(
        key="MAX_RETRY_DELAY",
        value=45, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Maksimum yeniden deneme gecikmesi",
        min_value=10,
        max_value=120, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    
    # Scheduler
    "WALLET_SCAN_INTERVAL": ParameterDefinition(
        key="WALLET_SCAN_INTERVAL",
        value=120, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Cüzdan tarama aralığı",
        min_value=30, # TODO: Extract Magic Number to Constant
        max_value=600, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "STATE_BROADCAST_INTERVAL": ParameterDefinition(
        key="STATE_BROADCAST_INTERVAL",
        value=10,
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Durum yayın aralığı",
        min_value=1,
        max_value=60,
        unit="seconds"
    ),
    "HEALTH_CHECK_INTERVAL": ParameterDefinition(
        key="HEALTH_CHECK_INTERVAL",
        value=30, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Sağlık kontrolü aralığı",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=120, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "HEARTBEAT_INTERVAL": ParameterDefinition(
        key="HEARTBEAT_INTERVAL",
        value=300, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Heartbeat aralığı",
        min_value=60,
        max_value=600, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "FLEET_SYNC_INTERVAL": ParameterDefinition(
        key="FLEET_SYNC_INTERVAL",
        value=60,
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.INT,
        description="Fleet senkronizasyon aralığı",
        min_value=10,
        max_value=300, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    
    # Safe Mode
    "SAFE_MODE_ENABLED": ParameterDefinition(
        key="SAFE_MODE_ENABLED",
        value=True,
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.BOOL,
        description="Güvenli mod aktif"
    ),
    "SAFE_MODE_MAX_ORDER_USDT": ParameterDefinition(
        key="SAFE_MODE_MAX_ORDER_USDT",
        value=12.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.FLOAT,
        description="Güvenli mod maksimum emir",
        min_value=5.0, # TODO: Extract Magic Number to Constant
        max_value=100.0,
        unit="USDT"
    ),
    "GLOBAL_PANIC_SWITCH": ParameterDefinition(
        key="GLOBAL_PANIC_SWITCH",
        value=False,
        category=ParameterCategory.SYSTEM,
        data_type=ParameterType.BOOL,
        description="Global panik anahtarı"
    ),
}
# =============================================================================
# 12. EXIT STRATEGY PARAMETERS
# =============================================================================
EXIT_STRATEGY_PARAMETERS: Dict[str, ParameterDefinition] = {
    "EXIT_TRADING_FEE": ParameterDefinition(
        key="EXIT_TRADING_FEE",
        value=0.1, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.FLOAT,
        description="Çıkış trading fee",
        min_value=0.01, # TODO: Extract Magic Number to Constant
        max_value=0.5, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "EXIT_MIN_PROFIT": ParameterDefinition(
        key="EXIT_MIN_PROFIT",
        value=2.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.FLOAT,
        description="Çıkış minimum kâr",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=10.0,
        unit="%"
    ),
    "EXIT_TRAILING_DROP": ParameterDefinition(
        key="EXIT_TRAILING_DROP",
        value=3.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.FLOAT,
        description="Trailing drop yüzdesi",
        min_value=1.0,
        max_value=10.0,
        unit="%"
    ),
    "EXIT_RSI_OVERBOUGHT": ParameterDefinition(
        key="EXIT_RSI_OVERBOUGHT",
        value=70, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.INT,
        description="Çıkış RSI aşırı alım",
        min_value=60,
        max_value=90 # TODO: Extract Magic Number to Constant
    ),
    "EXIT_VOLUME_SPIKE": ParameterDefinition(
        key="EXIT_VOLUME_SPIKE",
        value=2.5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.FLOAT,
        description="Çıkış hacim spike çarpanı",
        min_value=1.5, # TODO: Extract Magic Number to Constant
        max_value=5.0 # TODO: Extract Magic Number to Constant
    ),
    "EXIT_MOMENTUM_REVERSAL": ParameterDefinition(
        key="EXIT_MOMENTUM_REVERSAL",
        value=-5.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.FLOAT,
        description="Momentum tersine dönüş eşiği",
        min_value=-15.0, # TODO: Extract Magic Number to Constant
        max_value=-1.0,
        unit="%"
    ),
    "EXIT_SUPPORT_BREAK": ParameterDefinition(
        key="EXIT_SUPPORT_BREAK",
        value=2.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.FLOAT,
        description="Destek kırılma yüzdesi",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=5.0, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "EXIT_TIME_HOURS": ParameterDefinition(
        key="EXIT_TIME_HOURS",
        value=48, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.INT,
        description="Zaman bazlı çıkış süresi",
        min_value=1,
        max_value=168, # TODO: Extract Magic Number to Constant
        unit="hours"
    ),
    "EXIT_BOLLINGER_UPPER_TOUCH": ParameterDefinition(
        key="EXIT_BOLLINGER_UPPER_TOUCH",
        value=98.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.FLOAT,
        description="Bollinger üst band dokunuş yüzdesi",
        min_value=90.0, # TODO: Extract Magic Number to Constant
        max_value=100.0,
        unit="%"
    ),
    "EXIT_MACD_BEARISH": ParameterDefinition(
        key="EXIT_MACD_BEARISH",
        value=-0.5, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.FLOAT,
        description="MACD bearish eşiği",
        min_value=-2.0, # TODO: Extract Magic Number to Constant
        max_value=-0.1 # TODO: Extract Magic Number to Constant
    ),
    "EXIT_WHALE_DUMP_RATIO": ParameterDefinition(
        key="EXIT_WHALE_DUMP_RATIO",
        value=3.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.FLOAT,
        description="Whale dump oranı",
        min_value=1.5, # TODO: Extract Magic Number to Constant
        max_value=10.0
    ),
    "EXIT_FUNDING_RATE_EXTREME": ParameterDefinition(
        key="EXIT_FUNDING_RATE_EXTREME",
        value=0.1, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.FLOAT,
        description="Aşırı funding rate",
        min_value=0.01, # TODO: Extract Magic Number to Constant
        max_value=0.5, # TODO: Extract Magic Number to Constant
        unit="%"
    ),
    "EXIT_LIQUIDATION_CASCADE": ParameterDefinition(
        key="EXIT_LIQUIDATION_CASCADE",
        value=5000000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.FLOAT,
        description="Likidasyon cascade eşiği",
        min_value=100000, # TODO: Extract Magic Number to Constant
        max_value=50000000, # TODO: Extract Magic Number to Constant
        unit="USDT"
    ),
    "EXIT_RSI_DIVERGENCE": ParameterDefinition(
        key="EXIT_RSI_DIVERGENCE",
        value=10,
        category=ParameterCategory.EXIT_STRATEGY,
        data_type=ParameterType.INT,
        description="RSI divergence puanı",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=30 # TODO: Extract Magic Number to Constant
    ),
}
# =============================================================================
# 13. ANALYSIS ENGINE PARAMETERS
# =============================================================================
ANALYSIS_PARAMETERS: Dict[str, ParameterDefinition] = {
    "TOP_PAIRS_LIMIT": ParameterDefinition(
        key="TOP_PAIRS_LIMIT",
        value=200, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Analiz edilecek maksimum çift sayısı",
        min_value=10,
        max_value=500 # TODO: Extract Magic Number to Constant
    ),
    "BATCH_SIZE": ParameterDefinition(
        key="BATCH_SIZE",
        value=20, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Batch boyutu",
        min_value=5, # TODO: Extract Magic Number to Constant
        max_value=50 # TODO: Extract Magic Number to Constant
    ),
    "BATCH_DELAY": ParameterDefinition(
        key="BATCH_DELAY",
        value=1.0,
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.FLOAT,
        description="Batch arası gecikme",
        min_value=0.1, # TODO: Extract Magic Number to Constant
        max_value=5.0, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "ANALYSIS_INTERVAL": ParameterDefinition(
        key="ANALYSIS_INTERVAL",
        value=300, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Analiz aralığı",
        min_value=60,
        max_value=900, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "MIN_24H_VOLUME": ParameterDefinition(
        key="MIN_24H_VOLUME",
        value=50000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.FLOAT,
        description="Minimum 24 saatlik hacim",
        min_value=10000, # TODO: Extract Magic Number to Constant
        max_value=500000, # TODO: Extract Magic Number to Constant
        unit="USDT"
    ),
    "ANALYSIS_CONCURRENCY": ParameterDefinition(
        key="ANALYSIS_CONCURRENCY",
        value=3, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Eşzamanlı analiz sayısı",
        min_value=1,
        max_value=10
    ),
    "ANALYSIS_TIMEOUT": ParameterDefinition(
        key="ANALYSIS_TIMEOUT",
        value=60,
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Analiz timeout",
        min_value=10,
        max_value=180, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    
    # Blacklist Config
    "BLACKLIST_CONFIDENCE_THRESHOLD": ParameterDefinition(
        key="BLACKLIST_CONFIDENCE_THRESHOLD",
        value=0.6, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.FLOAT,
        description="Blacklist güven eşiği",
        min_value=0.3, # TODO: Extract Magic Number to Constant
        max_value=0.9 # TODO: Extract Magic Number to Constant
    ),
    "BLACKLIST_COOLDOWN_MINUTES": ParameterDefinition(
        key="BLACKLIST_COOLDOWN_MINUTES",
        value=1440, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Blacklist bekleme süresi",
        min_value=60,
        max_value=10080, # TODO: Extract Magic Number to Constant
        unit="minutes"
    ),
    "MAX_CONSECUTIVE_FAILS": ParameterDefinition(
        key="MAX_CONSECUTIVE_FAILS",
        value=3, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Maksimum ardışık başarısızlık",
        min_value=1,
        max_value=10
    ),
    "EXTENDED_COOLDOWN_MINUTES": ParameterDefinition(
        key="EXTENDED_COOLDOWN_MINUTES",
        value=2880, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Uzatılmış bekleme süresi",
        min_value=120, # TODO: Extract Magic Number to Constant
        max_value=20160, # TODO: Extract Magic Number to Constant
        unit="minutes"
    ),
    
    # Final Oracle (Probabilistic)
    "MONTE_CARLO_SIMULATIONS": ParameterDefinition(
        key="MONTE_CARLO_SIMULATIONS",
        value=5000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Monte Carlo simülasyon sayısı",
        min_value=1000,
        max_value=20000 # TODO: Extract Magic Number to Constant
    ),
    "MIN_PROFIT_PROBABILITY": ParameterDefinition(
        key="MIN_PROFIT_PROBABILITY",
        value=0.65, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.FLOAT,
        description="Minimum kâr olasılığı",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=0.9 # TODO: Extract Magic Number to Constant
    ),
    "VOLUME_ANOMALY_MULTIPLIER": ParameterDefinition(
        key="VOLUME_ANOMALY_MULTIPLIER",
        value=3.0, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.FLOAT,
        description="Hacim anomali çarpanı",
        min_value=1.5, # TODO: Extract Magic Number to Constant
        max_value=10.0
    ),
    "LARGE_TRADE_THRESHOLD": ParameterDefinition(
        key="LARGE_TRADE_THRESHOLD",
        value=50000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.FLOAT,
        description="Büyük işlem eşiği",
        min_value=10000, # TODO: Extract Magic Number to Constant
        max_value=500000, # TODO: Extract Magic Number to Constant
        unit="USDT"
    ),
    "CLUSTER_WINDOW_SECONDS": ParameterDefinition(
        key="CLUSTER_WINDOW_SECONDS",
        value=300, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Cluster pencere süresi",
        min_value=60,
        max_value=900, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
    "EXTREME_SENTIMENT_THRESHOLD": ParameterDefinition(
        key="EXTREME_SENTIMENT_THRESHOLD",
        value=0.8, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.FLOAT,
        description="Aşırı sentiment eşiği",
        min_value=0.6, # TODO: Extract Magic Number to Constant
        max_value=0.95 # TODO: Extract Magic Number to Constant
    ),
    "DEFAULT_VOLATILITY": ParameterDefinition(
        key="DEFAULT_VOLATILITY",
        value=0.8, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.FLOAT,
        description="Varsayılan volatilite",
        min_value=0.3, # TODO: Extract Magic Number to Constant
        max_value=1.5 # TODO: Extract Magic Number to Constant
    ),
    
    # Digital Twin
    "DIGITAL_TWIN_SCENARIOS": ParameterDefinition(
        key="DIGITAL_TWIN_SCENARIOS",
        value=1000,
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Digital twin senaryo sayısı",
        min_value=100,
        max_value=5000 # TODO: Extract Magic Number to Constant
    ),
    "DIGITAL_TWIN_MIN_SUCCESS_RATE": ParameterDefinition(
        key="DIGITAL_TWIN_MIN_SUCCESS_RATE",
        value=0.95, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.FLOAT,
        description="Digital twin minimum başarı oranı",
        min_value=0.8, # TODO: Extract Magic Number to Constant
        max_value=0.99 # TODO: Extract Magic Number to Constant
    ),
    
    # Antifragile System
    "DEFAULT_RATE_LIMIT": ParameterDefinition(
        key="DEFAULT_RATE_LIMIT",
        value=10,
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Varsayılan rate limit",
        min_value=1,
        max_value=50, # TODO: Extract Magic Number to Constant
        unit="req/sec"
    ),
    "DEFAULT_TIMEOUT_MS": ParameterDefinition(
        key="DEFAULT_TIMEOUT_MS",
        value=5000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Varsayılan timeout",
        min_value=1000,
        max_value=30000, # TODO: Extract Magic Number to Constant
        unit="ms"
    ),
    "MAX_TIMEOUT_MS": ParameterDefinition(
        key="MAX_TIMEOUT_MS",
        value=30000, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Maksimum timeout",
        min_value=5000, # TODO: Extract Magic Number to Constant
        max_value=60000, # TODO: Extract Magic Number to Constant
        unit="ms"
    ),
    "CONFIDENCE_INCREASE_STEP": ParameterDefinition(
        key="CONFIDENCE_INCREASE_STEP",
        value=0.05, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.FLOAT,
        description="Güven artış adımı",
        min_value=0.01, # TODO: Extract Magic Number to Constant
        max_value=0.2 # TODO: Extract Magic Number to Constant
    ),
    "RELAXATION_INTERVAL": ParameterDefinition(
        key="RELAXATION_INTERVAL",
        value=60,
        category=ParameterCategory.ANALYSIS,
        data_type=ParameterType.INT,
        description="Gevşeme aralığı",
        min_value=10,
        max_value=300, # TODO: Extract Magic Number to Constant
        unit="seconds"
    ),
}
# =============================================================================
# 14. INDICATOR CONFIDENCE SCORES
# =============================================================================
INDICATOR_CONFIDENCE_PARAMETERS: Dict[str, ParameterDefinition] = {
    # Strong Signals
    "CONF_STRONG_BUY_SELL": ParameterDefinition(
        key="CONF_STRONG_BUY_SELL",
        value=0.85, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="Güçlü alım/satım güven skoru",
        min_value=0.7, # TODO: Extract Magic Number to Constant
        max_value=0.99 # TODO: Extract Magic Number to Constant
    ),
    "CONF_MACD_CROSSOVER": ParameterDefinition(
        key="CONF_MACD_CROSSOVER",
        value=0.80, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="MACD crossover güven skoru",
        min_value=0.6, # TODO: Extract Magic Number to Constant
        max_value=0.95 # TODO: Extract Magic Number to Constant
    ),
    "CONF_SUPERTREND_FLIP": ParameterDefinition(
        key="CONF_SUPERTREND_FLIP",
        value=0.85, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="SuperTrend flip güven skoru",
        min_value=0.7, # TODO: Extract Magic Number to Constant
        max_value=0.99 # TODO: Extract Magic Number to Constant
    ),
    "CONF_BOLLINGER_EXTREME": ParameterDefinition(
        key="CONF_BOLLINGER_EXTREME",
        value=0.75, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="Bollinger extreme güven skoru",
        min_value=0.6, # TODO: Extract Magic Number to Constant
        max_value=0.9 # TODO: Extract Magic Number to Constant
    ),
    "CONF_STOCHASTIC_CROSS": ParameterDefinition(
        key="CONF_STOCHASTIC_CROSS",
        value=0.80, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="Stochastic cross güven skoru",
        min_value=0.6, # TODO: Extract Magic Number to Constant
        max_value=0.95 # TODO: Extract Magic Number to Constant
    ),
    "CONF_MFI_EXTREME": ParameterDefinition(
        key="CONF_MFI_EXTREME",
        value=0.85, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="MFI extreme güven skoru",
        min_value=0.7, # TODO: Extract Magic Number to Constant
        max_value=0.99 # TODO: Extract Magic Number to Constant
    ),
    "CONF_OBV_DIVERGENCE": ParameterDefinition(
        key="CONF_OBV_DIVERGENCE",
        value=0.70, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="OBV divergence güven skoru",
        min_value=0.5, # TODO: Extract Magic Number to Constant
        max_value=0.9 # TODO: Extract Magic Number to Constant
    ),
    
    # Medium Signals
    "CONF_MACD_MOMENTUM": ParameterDefinition(
        key="CONF_MACD_MOMENTUM",
        value=0.65, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="MACD momentum güven skoru",
        min_value=0.4, # TODO: Extract Magic Number to Constant
        max_value=0.8 # TODO: Extract Magic Number to Constant
    ),
    "CONF_RSI_TREND": ParameterDefinition(
        key="CONF_RSI_TREND",
        value=0.60, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="RSI trend güven skoru",
        min_value=0.4, # TODO: Extract Magic Number to Constant
        max_value=0.8 # TODO: Extract Magic Number to Constant
    ),
    "CONF_RSI_ZONE": ParameterDefinition(
        key="CONF_RSI_ZONE",
        value=0.55, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="RSI zone güven skoru",
        min_value=0.3, # TODO: Extract Magic Number to Constant
        max_value=0.7 # TODO: Extract Magic Number to Constant
    ),
    "CONF_VWAP_POSITION": ParameterDefinition(
        key="CONF_VWAP_POSITION",
        value=0.60, # TODO: Extract Magic Number to Constant
        category=ParameterCategory.INDICATOR,
        data_type=ParameterType.FLOAT,
        description="VWAP position güven skoru",
        min_value=0.4, # TODO: Extract Magic Number to Constant
        max_value=0.8 # TODO: Extract Magic Number to Constant
    ),
}
# =============================================================================
# MASTER PARAMETER REGISTRY - TÜM PARAMETRELER
# =============================================================================
ALL_PARAMETERS: Dict[str, ParameterDefinition] = {
    **DNA_PARAMETERS,
    **TRADING_PARAMETERS,
    **RISK_PARAMETERS,
    **INDICATOR_PARAMETERS,
    **VOLATILITY_PARAMETERS,
    **EXECUTION_PARAMETERS,
    **PORTFOLIO_PARAMETERS,
    **RATE_LIMIT_PARAMETERS,
    **BOT_PARAMETERS,
    **NOTIFICATION_PARAMETERS,
    **SYSTEM_PARAMETERS,
    **EXIT_STRATEGY_PARAMETERS,
    **ANALYSIS_PARAMETERS,
    **INDICATOR_CONFIDENCE_PARAMETERS,
}
def get_parameter(key: str) -> Optional[ParameterDefinition]:
    """Parametre tanımını getir"""
    return ALL_PARAMETERS.get(key)
def get_parameters_by_category(category: ParameterCategory) -> Dict[str, ParameterDefinition]:
    """Kategoriye göre parametreleri getir"""
    return {k: v for k, v in ALL_PARAMETERS.items() if v.category == category}
def get_immutable_parameters() -> Dict[str, ParameterDefinition]:
    """Değiştirilemez (DNA) parametreleri getir"""
    return {k: v for k, v in ALL_PARAMETERS.items() if v.is_immutable}
def get_mutable_parameters() -> Dict[str, ParameterDefinition]:
    """Değiştirilebilir parametreleri getir"""
    return {k: v for k, v in ALL_PARAMETERS.items() if not v.is_immutable}
def validate_parameter_value(key: str, value: Any) -> tuple[bool, str]:
    """Parametre değerini doğrula"""
    param = get_parameter(key)
    if not param:
        return False, f"Unknown parameter: {key}"
    
    if param.is_immutable:
        return False, f"Parameter {key} is immutable (DNA)"
    
    # Type check
    if param.data_type == ParameterType.INT and not isinstance(value, int):
        return False, f"Parameter {key} must be int"
    if param.data_type == ParameterType.FLOAT and not isinstance(value, (int, float)):
        return False, f"Parameter {key} must be float"
    if param.data_type == ParameterType.BOOL and not isinstance(value, bool):
        return False, f"Parameter {key} must be bool"
    if param.data_type == ParameterType.STRING and not isinstance(value, str):
        return False, f"Parameter {key} must be string"
    
    # Range check
    if param.min_value is not None and value < param.min_value:
        return False, f"Parameter {key} must be >= {param.min_value}"
    if param.max_value is not None and value > param.max_value:
        return False, f"Parameter {key} must be <= {param.max_value}"
    
    return True, "OK"
def export_parameters_to_dict() -> Dict[str, Any]:
    """Tüm parametreleri dict olarak export et"""
    return {k: v.value for k, v in ALL_PARAMETERS.items()}
def export_parameters_to_json() -> str:
    """Tüm parametreleri JSON olarak export et"""
    return json.dumps(export_parameters_to_dict(), indent=2) # TODO: Extract Magic Number to Constant
# =============================================================================
# PARAMETER COUNT SUMMARY
# =============================================================================
PARAMETER_SUMMARY = {
    "total": len(ALL_PARAMETERS),
    "dna_immutable": len(DNA_PARAMETERS),
    "trading": len(TRADING_PARAMETERS),
    "risk": len(RISK_PARAMETERS),
    "indicator": len(INDICATOR_PARAMETERS) + len(VOLATILITY_PARAMETERS) + len(INDICATOR_CONFIDENCE_PARAMETERS),
    "execution": len(EXECUTION_PARAMETERS),
    "portfolio": len(PORTFOLIO_PARAMETERS),
    "rate_limit": len(RATE_LIMIT_PARAMETERS),
    "bot": len(BOT_PARAMETERS),
    "notification": len(NOTIFICATION_PARAMETERS),
    "system": len(SYSTEM_PARAMETERS),
    "exit_strategy": len(EXIT_STRATEGY_PARAMETERS),
    "analysis": len(ANALYSIS_PARAMETERS),
}
logger.info(f"📊 Total Parameters Defined: {PARAMETER_SUMMARY['total']}")