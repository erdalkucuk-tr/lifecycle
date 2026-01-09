/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                    🏛️ LIFECYCLE CENTRAL CONFIGURATION                        ║
 * ║                    Frontend TypeScript - Merkezi Sistem                      ║
 * ╠══════════════════════════════════════════════════════════════════════════════╣
 * ║  shared/config/frontend_config.ts ile %100 senkronize.                       ║
 * ║  Değişiklikler merkezi config'den yapılmalıdır.                              ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */

// =============================================================================
// SOVEREIGN IDENTITY - Merkezi config ile senkronize
// =============================================================================
export const SYSTEM_VERSION = "5.3.0";
export const SYSTEM_NAME = "Lifecycle Sovereign AI";
export const SOVEREIGN_EMAIL = "erdalkucuk.tr@gmail.com";

// =============================================================================
// ENVIRONMENT
// =============================================================================
export const ENVIRONMENT = process.env.NEXT_PUBLIC_ENVIRONMENT || "production";
export const IS_PRODUCTION = ENVIRONMENT === "production";
export const IS_DEVELOPMENT = ENVIRONMENT === "development";

// =============================================================================
// SERVICE REGISTRY - Merkezi config ile senkronize
// Python: shared/config/central_config.py SERVICE_REGISTRY
// =============================================================================
export const SERVICE_REGISTRY = {
  core: {
    name: "lifecycle-core",
    internalUrl: "http://lifecycle-core:8000",
    externalUrl: "https://api.lifecycle.tr",
    port: 8000,
    healthEndpoint: "/health",
    description: "Ana API servisi - Auth, Trading, Wallet",
  },
  analysis: {
    name: "lifecycle-analysis",
    internalUrl: "http://lifecycle-analysis:8005",
    externalUrl: "https://analysis.lifecycle.tr",
    port: 8005,
    healthEndpoint: "/health",
    description: "AI Analiz servisi - Teknik göstergeler, sinyaller",
  },
  executor: {
    name: "lifecycle-executor",
    internalUrl: "http://lifecycle-executor:8006",
    externalUrl: "https://executor.lifecycle.tr",
    port: 8006,
    grpcPort: 50051,
    healthEndpoint: "/health",
    description: "Rust HFT Executor - Order execution",
  },
  web: {
    name: "lifecycle-web",
    internalUrl: "http://lifecycle-web:3000",
    externalUrl: "https://lifecycle.tr",
    port: 3000,
    healthEndpoint: "/api/health",
    description: "Next.js Frontend",
  },
  testsprite: {
    name: "lifecycle-testsprite",
    internalUrl: "http://testsprite:8003",
    externalUrl: "https://testsprite.lifecycle.tr",
    port: 8003,
    healthEndpoint: "/health",
    description: "Merkezi Test Sistemi - TestSprite",
  },
  notifications: {
    name: "lifecycle-notifications",
    internalUrl: "http://notifications:8002",
    externalUrl: "https://notifications.lifecycle.tr",
    port: 8002,
    description: "Email, Telegram bildirimleri",
  },
} as const;

// =============================================================================
// REDIS CHANNELS - Backend ile senkronize
// Python: shared/config/central_config.py REDIS_CHANNELS
// =============================================================================
export const REDIS_CHANNELS = {
  // Market Data
  MARKET_TICKS: "MARKET_TICKS",
  MARKET_TICKER: "market:ticker",
  KLINES: "market:klines",

  // Trading Events
  EXECUTIONS: "EXECUTIONS",
  SIGNALS: "SIGNALS",
  GLOBAL_EVENTS: "GLOBAL_EVENTS",

  // Analysis Service
  ANALYSIS_SIGNALS: "analysis:signals",
  ANALYSIS_LOGS: "analysis:logs",
  ANALYSIS_REQUEST: "analysis:request",
  ANALYSIS_RESPONSE: "analysis:response",

  // Notifications
  NOTIFICATION_EVENTS: "notification_events",

  // System
  SYSTEM_LOGS: "SYSTEM_LOGS",
  AUDIT_LOGS: "AUDIT_LOGS",
  USER_UPDATES: "USER_UPDATES",
  KYC_UPDATES: "KYC_UPDATES",

  // Copy Trading
  COPY_TRADE_SIGNALS: "copy_trade:signals",

  // Executor Health
  EXECUTOR_HEALTH: "executor:health",

  // TestSprite
  TESTSPRITE_RESULTS: "testsprite:results",
  TESTSPRITE_LOGS: "testsprite:logs",
} as const;

// =============================================================================
// TRADING THRESHOLDS - Merkezi config ile senkronize
// Python: shared/config/central_config.py TRADING_THRESHOLDS
// =============================================================================
export const TRADING_THRESHOLDS = {
  // Confidence Gates
  FUTURES_MIN_CONFIDENCE: 0.98,  // ≥98% → FUTURES
  SPOT_MIN_CONFIDENCE: 0.75,     // ≥75% → SPOT
  NO_TRADE_THRESHOLD: 0.75,      // <75% → No trade

  // Blacklist
  BLACKLIST_CONFIDENCE: 0.60,
  BLACKLIST_COOLDOWN_MINUTES: 1440,

  // Position Limits
  MAX_OPEN_POSITIONS: 25,
  MAX_POSITIONS_PER_SYMBOL: 5,
  MIN_TRADE_AMOUNT_USDT: 10.0,

  // Reserve
  RESERVE_RATIO: 0.3333,  // 1/3 reserve

  // Take Profit
  MIN_TAKE_PROFIT_PERCENT: 5.0,
  DEFAULT_TAKE_PROFIT_PERCENT: 5.0,

  // Leverage
  FUTURES_DEFAULT_LEVERAGE: 3,
  FUTURES_MAX_LEVERAGE: 125,

  // Additional Trading Settings
  MIN_TREND_SCORE: 0.2,
  MIN_SIGNAL_SCORE: 0.2,
  TRADING_FEE_RATE: 0.001,  // 0.1% per trade
} as const;

// =============================================================================
// SL/TP CONFIG - Stop Loss / Take Profit Multipliers
// Python: shared/config/central_config.py SL_TP_CONFIG
// =============================================================================
export const SL_TP_CONFIG = {
  DEFAULT_SL_PCT: 30.0,      // Default stop loss: %30
  DEFAULT_TP_PCT: 0.5,       // Default take profit: %0.5
  ELITE_TP_PCT: 3.0,         // Elite mode (95%+ confidence): %3.0
  TREND_SL_PCT: 2.0,         // Trending market SL
  TREND_TP_PCT: 2.0,         // Trending market TP
  VOLATILITY_SL_PCT: 2.0,    // High volatility SL
  VOLATILITY_TP_PCT: 0.5,    // High volatility TP
  RANGING_SL_PCT: 1.0,       // Ranging market SL
  RANGING_TP_PCT: 0.5,       // Ranging market TP
  MIN_PROFIT_FOR_CLOSE_PCT: 5.0,  // Manuel kapatma için min kâr (koruma)
  MIN_PROFIT_FOR_EMAIL_PCT: 2.0,  // Email bildirimi için min kâr
} as const;

// =============================================================================
// RSI CONFIG - RSI Indicator Thresholds
// Python: shared/config/central_config.py RSI_CONFIG
// =============================================================================
export const RSI_CONFIG = {
  PERIOD: 14,
  OVERBOUGHT: 70,
  OVERSOLD: 30,
  BUY_MIN: 15,       // Alım için min RSI
  BUY_MAX: 85,       // Alım için max RSI
  SELL_MIN: 15,      // Satım için min RSI
  SELL_MAX: 85,      // Satım için max RSI
  EXTREME_OVERBOUGHT: 90,  // Aşırı alım
  EXTREME_OVERSOLD: 10,    // Aşırı satım
} as const;

// =============================================================================
// VOLATILITY CONFIG - Volatility Thresholds
// Python: shared/config/central_config.py VOLATILITY_CONFIG
// =============================================================================
export const VOLATILITY_CONFIG = {
  MIN_3H_CHANGE_PCT: 0.05,   // 3 saatlik min değişim: %5
  HIGH_VOLATILITY_PCT: 5.0,  // Yüksek volatilite eşiği
  LOW_VOLATILITY_PCT: 1.0,   // Düşük volatilite eşiği
  THRESHOLD_3H: 2.0,         // 3h volatilite filtre eşiği
} as const;

// =============================================================================
// INDICATOR CONFIG - Technical Indicator Settings
// Python: shared/config/central_config.py INDICATOR_CONFIG
// =============================================================================
export const INDICATOR_CONFIG = {
  SMA_FAST_PERIOD: 10,
  SMA_SLOW_PERIOD: 30,
  EMA_FAST_PERIOD: 12,
  EMA_SLOW_PERIOD: 26,
  MACD_SIGNAL_PERIOD: 9,
  BOLLINGER_PERIOD: 20,
  BOLLINGER_STD: 2,
  ATR_PERIOD: 14,
  DEFAULT_CONFIDENCE: 0.6,   // Varsayılan güven skoru
  HIGH_CONFIDENCE: 0.85,     // Yüksek güven skoru
} as const;

// =============================================================================
// NOTIFICATION CONFIG - Notification Thresholds
// Python: shared/config/central_config.py NOTIFICATION_CONFIG
// =============================================================================
export const NOTIFICATION_CONFIG = {
  MIN_PROFIT_FOR_EMAIL_PCT: 2.0,    // Email için min kâr %
  MIN_LOSS_FOR_ALERT_PCT: 5.0,      // Uyarı için min kayıp %
  PRICE_ALERT_CHANGE_PCT: 3.0,      // Fiyat uyarısı için değişim %
  VOLUME_SPIKE_MULTIPLIER: 3.0,     // Hacim spike çarpanı
} as const;

// =============================================================================
// DEFAULT SETTINGS - Tüm ayarlar için varsayılan değerler
// "Varsayılana Dön" butonları bu değerleri kullanır
// Python: shared/config/central_config.py DEFAULT_SETTINGS
// TEK KAYNAK: TRADING_THRESHOLDS - tüm değerler buradan türetilir
// =============================================================================

// Merkezi boolean ayarlar - tek noktadan yönetim
const FILTER_DEFAULTS = {
  RSI_ENABLED: false,
  VOLATILITY_ENABLED: false,
  MARKET_CONDITION_ENABLED: false,
  ALLOW_LOW_VOLATILITY: true,
  SHOW_BUY_SIGNALS: true,
  SHOW_SELL_SIGNALS: true,
  SHOW_NEUTRAL_SIGNALS: true,
} as const;

export const DEFAULT_SETTINGS = {
  // Analysis Filter Defaults - Python config ile %100 senkronize
  ANALYSIS_FILTERS: {
    minConfidence: Math.round(TRADING_THRESHOLDS.SPOT_MIN_CONFIDENCE * 100),  // 75 (%75)
    maxConfidence: 100,
    rsiEnabled: FILTER_DEFAULTS.RSI_ENABLED,
    rsiBuyMin: 15,
    rsiBuyMax: 85,
    volatilityEnabled: FILTER_DEFAULTS.VOLATILITY_ENABLED,
    minVolatility3h: 0.15,
    marketConditionEnabled: FILTER_DEFAULTS.MARKET_CONDITION_ENABLED,
    allowLowVolatility: FILTER_DEFAULTS.ALLOW_LOW_VOLATILITY,
    showBuySignals: FILTER_DEFAULTS.SHOW_BUY_SIGNALS,
    showSellSignals: FILTER_DEFAULTS.SHOW_SELL_SIGNALS,
    showNeutralSignals: FILTER_DEFAULTS.SHOW_NEUTRAL_SIGNALS,
  },

  // Bot Settings Defaults
  BOT_SETTINGS: {
    defaultLeverage: TRADING_THRESHOLDS.FUTURES_DEFAULT_LEVERAGE, // 3
    maxLeverage: TRADING_THRESHOLDS.FUTURES_MAX_LEVERAGE, // 125
    minTradeConfidence: TRADING_THRESHOLDS.SPOT_MIN_CONFIDENCE, // 0.75
    defaultSlMultiplier: 2.0,
    defaultTpMultiplier: 1.5,
    positionSizePct: 5.0,
    maxOpenPositions: TRADING_THRESHOLDS.MAX_OPEN_POSITIONS, // 25
  },

  // Risk Settings Defaults
  RISK_SETTINGS: {
    reserveRatio: TRADING_THRESHOLDS.RESERVE_RATIO, // 0.3333
    maxDailyLossPct: 5.0,
    maxDrawdownPct: 20.0,
    stopLossPct: 30.0,
    takeProfitPct: 0.5,
  },

  // UI Settings Defaults
  UI_SETTINGS: {
    theme: "dark" as const,
    language: "tr" as const,
    timezone: "Europe/Istanbul",
    refreshRateMs: 5000,
    showNotifications: true,
    soundEnabled: false,
  },

  // Notification Settings Defaults
  NOTIFICATION_SETTINGS: {
    emailEnabled: true,
    telegramEnabled: false,
    discordEnabled: false,
    tradeAlerts: true,
    signalAlerts: true,
    systemAlerts: true,
  },
} as const;

// =============================================================================
// BINANCE CONFIG - Merkezi config ile senkronize
// Python: shared/config/central_config.py BINANCE_CONFIG
// =============================================================================
export const BINANCE_CONFIG = {
  // REST APIs
  API_BASE: "https://api.binance.com",
  FUTURES_API_BASE: "https://fapi.binance.com",
  DATA_API_BASE: "https://data-api.binance.vision",

  // WebSocket
  WS_BASE: "wss://stream.binance.com:9443/ws",
  WS_COMBINED: "wss://stream.binance.com:9443/stream",
  FUTURES_WS_BASE: "wss://fstream.binance.com/ws",

  // Rate Limits
  API_TIMEOUT: 10000,
  MAX_REQUESTS_PER_MINUTE: 1200,

  // Batch Processing
  BATCH_SIZE: 20,
  BATCH_DELAY_SECONDS: 3,
} as const;

// =============================================================================
// UI THEME - Binance Edition
// =============================================================================
export const UI_THEME = {
  colors: {
    primary: "#F3BA2F",      // Binance Yellow
    background: "#0B0E11",   // Deep Black
    surface: "#181A20",
    surfaceHover: "#1E2329",
    success: "#02C076",
    error: "#F6465D",
    warning: "#F0B90B",
    text: "#EAECEF",
    textSecondary: "#848E9C",
    border: "#2B3139",
  },
  typography: {
    primary: "Inter, sans-serif",
    mono: "JetBrains Mono, monospace",
  },
  spacing: {
    xs: "4px",
    sm: "8px",
    md: "16px",
    lg: "24px",
    xl: "32px",
  },
  borderRadius: {
    sm: "4px",
    md: "8px",
    lg: "12px",
    full: "9999px",
  },
} as const;

// =============================================================================
// WEBSOCKET MESSAGE TYPES
// =============================================================================
export const WS_MESSAGE_TYPES = {
  AUTH_SUCCESS: "AUTH_SUCCESS",
  AUTH_FAILED: "AUTH_FAILED",
  PONG: "PONG",
  STATE_SNAPSHOT: "STATE_SNAPSHOT",
  ORDER_UPDATE: "ORDER_UPDATE",
  POSITION_UPDATE: "POSITION_UPDATE",
  POSITION_OPENED: "POSITION_OPENED",
  POSITION_CLOSED: "POSITION_CLOSED",
  TRADE_EXECUTED: "TRADE_EXECUTED",
  BALANCE_UPDATE: "BALANCE_UPDATE",
  BOT_STATUS_UPDATE: "BOT_STATUS_UPDATE",
  BOT_CREATED: "BOT_CREATED",
  AI_SIGNAL: "AI_SIGNAL",
  AI_STATS_UPDATE: "AI_STATS_UPDATE",
  USER_UPDATE: "USER_UPDATE",
  KYC_UPDATE: "KYC_UPDATE",
  LOG: "LOG",
  AUDIT_LOG: "AUDIT_LOG",
  LIQUIDATION_WARNING: "LIQUIDATION_WARNING",
} as const;

// =============================================================================
// API ENDPOINTS
// =============================================================================
export const API_ENDPOINTS = {
  AUTH: {
    LOGIN: "/api/v1/auth/login",
    REGISTER: "/api/v1/auth/register",
    ME: "/api/v1/auth/me",
    LOGOUT: "/api/v1/auth/logout",
  },
  LIVE: {
    BALANCE: "/api/v1/live/balance",
    POSITIONS: "/api/v1/live/positions",
    ORDERS: "/api/v1/live/orders",
    ORDER: "/api/v1/live/order",
    TEST: "/api/v1/live/test",
    DUST_SWEEP: "/api/v1/live/dust-sweep",
  },
  WALLET: {
    HISTORY: "/api/v1/wallet/history",
    DEPOSIT: "/api/v1/wallet/deposit",
    WITHDRAW: "/api/v1/wallet/withdraw",
  },
  AI: {
    LOGS: "/api/v1/ai/logs",
    STATS: "/api/v1/ai/stats",
    SIGNALS: "/api/v1/ai/signals",
  },
  BOTS: {
    LIST: "/api/v1/bots",
    CREATE: "/api/v1/bots",
    START: "/api/v1/bots/start",
    STOP: "/api/v1/bots/stop",
  },
  PORTFOLIO: {
    SUMMARY: "/api/v1/portfolio/summary",
    HISTORY: "/api/v1/portfolio/history",
  },
  SETTINGS: {
    GET: "/api/v1/settings",
    UPDATE: "/api/v1/settings",
    KEYS: "/api/v1/settings/keys",
  },
  ADMIN: {
    USERS: "/api/v1/admin/users",
    KYC: "/api/v1/admin/kyc",
    STATS: "/api/v1/admin/stats",
  },
} as const;

// =============================================================================
// VALIDATION
// =============================================================================
export const VALIDATION = {
  EMAIL_REGEX: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
  PASSWORD_MIN_LENGTH: 8,
  PASSWORD_REGEX: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$/,
  API_KEY_REGEX: /^[A-Za-z0-9]{64}$/,
} as const;

// =============================================================================
// HELPER FUNCTIONS
// =============================================================================
export function getServiceUrl(service: keyof typeof SERVICE_REGISTRY, internal = false): string {
  const svc = SERVICE_REGISTRY[service];
  if (!svc) return "";
  return internal ? svc.internalUrl : (svc as any).externalUrl || svc.internalUrl;
}

export function formatCurrency(value: number, decimals = 2): string {
  return new Intl.NumberFormat("en-US", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);
}

export function formatPercent(value: number, decimals = 2): string {
  return `${value >= 0 ? "+" : ""}${value.toFixed(decimals)}%`;
}

// Environment-specific overrides
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || getServiceUrl('core', false);
export const WS_BASE_URL = process.env.NEXT_PUBLIC_WS_URL || API_BASE_URL.replace('http', 'ws');

// WebSocket configuration
export const WS_CONFIG = {
  reconnectInterval: 3000,
  maxReconnectAttempts: 10,
  heartbeatInterval: 30000,
  messageQueueSize: 1000,
};

// Chart configuration
export const CHART_CONFIG = {
  defaultInterval: '1h',
  availableIntervals: ['1m', '5m', '15m', '1h', '4h', '1d'],
  defaultSymbol: 'BTCUSDT',
  maxDataPoints: 1000,
};

// Trading configuration
export const TRADING_CONFIG = {
  minOrderSize: TRADING_THRESHOLDS.MIN_TRADE_AMOUNT_USDT,
  maxLeverage: TRADING_THRESHOLDS.FUTURES_MAX_LEVERAGE,
  defaultLeverage: TRADING_THRESHOLDS.FUTURES_DEFAULT_LEVERAGE,
  slippageTolerance: 0.1,
};

// UI configuration
export const UI_CONFIG = {
  theme: UI_THEME,
  animations: {
    duration: 200,
    easing: 'ease-in-out',
  },
  breakpoints: {
    sm: 640,
    md: 768,
    lg: 1024,
    xl: 1280,
    '2xl': 1536,
  },
};

// Feature flags
export const FEATURES = {
  futures: true,
  copyTrading: true,
  aiBot: true,
  notifications: true,
  darkMode: true,
  testMode: process.env.NODE_ENV === 'development',
};

// Error messages
export const ERROR_MESSAGES = {
  NETWORK_ERROR: 'Ağ bağlantısı hatası',
  AUTH_FAILED: 'Kimlik doğrulama başarısız',
  INSUFFICIENT_BALANCE: 'Yetersiz bakiye',
  INVALID_ORDER: 'Geçersiz emir',
  API_ERROR: 'API hatası',
  WEBSOCKET_ERROR: 'WebSocket bağlantı hatası',
};

// Success messages
export const SUCCESS_MESSAGES = {
  ORDER_PLACED: 'Emir başarıyla verildi',
  ORDER_CANCELLED: 'Emir iptal edildi',
  SETTINGS_SAVED: 'Ayarlar kaydedildi',
  PROFILE_UPDATED: 'Profil güncellendi',
};