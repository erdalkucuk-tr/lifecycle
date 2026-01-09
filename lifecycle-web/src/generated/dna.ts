/**
 * DNA Configuration - Auto-synced from central config
 * DO NOT EDIT MANUALLY - Use shared/config/central_config.py
 */
import { TRADING_THRESHOLDS } from "@/lib/config";

export const DNA = {
  META: {
    NAME: "Lifecycle AI Trade",
    VERSION: "1,000,000.0-PROD-SENTIENCE",
    SUPPORT: "destek@lifecycle.tr",
    IDENTITY: "Sovereign Digital Organism",
    VISUAL_IDENTITY: "BINANCE_PRO_ULTIMATE_GOLD"
  },
  FINANCIAL_DNA: {
    RESERVE_RATIO: TRADING_THRESHOLDS.RESERVE_RATIO,
    FUTURES_MIN_CONFIDENCE: TRADING_THRESHOLDS.FUTURES_MIN_CONFIDENCE,
    SPOT_MIN_CONFIDENCE: TRADING_THRESHOLDS.SPOT_MIN_CONFIDENCE,
    ZERO_VALUE_SHIELD: true,
    SPOT_RULES: { NORMAL_TP: 0.005, ELITE_TP: 0.03, DEFAULT_SL: 0.3, HEDGE_ENABLED: false },
    FUTURES_PRECISION: { MAX_LEVERAGE: TRADING_THRESHOLDS.FUTURES_MAX_LEVERAGE, SL_PRICE_DROP: 0.004, TP_PRICE_RISE: 0.008 },
    NET_PNL_CALC: true
  },
  ENGINE_TUNING: {
    IPC_PROTOCOL: "SHARED_MEMORY_MMAP",
    SERIALIZATION: "FLATBUFFERS_BIN",
    UI_SYNC: "ABSOLUTE_REALTIME_PUSH",
    KERNEL: "DPDK_XDP_BYPASS",
    PRECISION: "10^-9",
    LATENCY_LIMITS: { NETWORK_MS: 50, INTERNAL_MS: 10 },
    CPU_PINNING: { RUST_CORES: [0, 1, 2, 3, 4, 5, 6, 7], PYTHON_AI_CORES: [8, 9, 10, 11], MAINTENANCE_CORES: [12, 13] }
  },
  AI_ORACLE: {
    LAYERS: 40,
    ANALYSIS_TYPES: ["Trend", "Momentum", "NLP_Sentiment", "Economic_Calendar", "Kelly_Risk", "Cross_Correlation", "Whale_Liquidity", "Market_Regime", "Slippage_Prediction", "GARCH_Volatility", "Geopolitical_Insight", "Solar_Flux", "Biometrics", "Temporal_Loopback", "Entropy", "Monte_Carlo_10k"]
  },
  INFRASTRUCTURE: {
    OS: "Ubuntu 24.04 LTS",
    DB: "TimescaleDB (PostgreSQL)",
    DB_RETENTION: "7 Days Auto-Compression",
    PORTS: { PORTAINER: 9443, LIVE_LOG: 8888 }
  },
  SUBSCRIPTIONS: {
    PLANS: ["3 Days", "1 Month", "3 Months", "6 Months", "9 Months", "1 Year"],
    PAYMENT_METHODS: ["Binance Pay", "Crypto"],
    AI_ACCESS: "Unlimited Gemini 1.5 Pro"
  }
};