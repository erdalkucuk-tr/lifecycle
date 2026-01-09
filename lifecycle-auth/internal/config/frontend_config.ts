/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                    🏛️ LIFECYCLE CENTRAL CONFIGURATION                        ║
 * ║                    Frontend TypeScript Version                               ║
 * ╠══════════════════════════════════════════════════════════════════════════════╣
 * ║  Bu dosya Python central_config.py ile senkronize tutulmalıdır.              ║
 * ║  Tüm frontend servisleri bu merkezi konfigürasyonu kullanır.                 ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */

// =============================================================================
// SOVEREIGN IDENTITY
// =============================================================================
export const SYSTEM_VERSION = "5.0.0";
export const SYSTEM_NAME = "Lifecycle Sovereign AI";
export const SOVEREIGN_EMAIL = "erdalkucuk.tr@gmail.com";

// =============================================================================
// ENVIRONMENT
// =============================================================================
export const ENVIRONMENT = process.env.NEXT_PUBLIC_ENVIRONMENT || "production";
export const IS_PRODUCTION = ENVIRONMENT === "production";
export const IS_DEVELOPMENT = ENVIRONMENT === "development";

// =============================================================================
// SERVICE REGISTRY
// =============================================================================
export const SERVICE_REGISTRY = {
  core: {
    name: "lifecycle-core",
    internalUrl: "http://lifecycle-core:8000",
    externalUrl: "https://api.lifecycle.tr",
    port: 8000,
    healthEndpoint: "/health",
  },
  analysis: {
    name: "lifecycle-analysis",
    internalUrl: "http://analysis:8001",
    externalUrl: "https://analysis.lifecycle.tr",
    port: 8001,
    healthEndpoint: "/health",
  },
  executor: {
    name: "lifecycle-executor",
    internalUrl: "http://executor:8080",
    externalUrl: "https://executor.lifecycle.tr",
    port: 8080,
    grpcPort: 50051,
    healthEndpoint: "/health",
  },
  web: {
    name: "lifecycle-web",
    internalUrl: "http://web:3000",
    externalUrl: "https://lifecycle.tr",
    port: 3000,
    healthEndpoint: "/api/health",
  },
  testsprite: {
    name: "lifecycle-testsprite",
    internalUrl: "http://testsprite:8003",
    externalUrl: "https://testsprite.lifecycle.tr",
    port: 8003,
    healthEndpoint: "/health",
  },
  notifications: {
    name: "lifecycle-notifications",
    internalUrl: "http://notifications:8002",
    externalUrl: "https://notifications.lifecycle.tr",
    port: 8002,
  },
} as const;

// =============================================================================
// REDIS CHANNELS - Backend ile senkronize
// Python: central_config.py REDIS_CHANNELS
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

  // Executor
  EXECUTOR_HEALTH: "executor:health",

  // TestSprite
  TESTSPRITE_RESULTS: "testsprite:results",
  TESTSPRITE_LOGS: "testsprite:logs",
} as const;

// =============================================================================
// TRADING THRESHOLDS
// Python: central_config.py TRADING_THRESHOLDS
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
// BINANCE CONFIG
// Python: central_config.py BINANCE_CONFIG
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
// FILTER CONFIGURATION
// Python: central_config.py FILTER_CONFIG
// =============================================================================
export const FILTER_CONFIG = {
  MIN_TRADE_CONFIDENCE: TRADING_THRESHOLDS.SPOT_MIN_CONFIDENCE,
  VOL_3H_THRESHOLD: 2.0,
  MIN_TREND_SCORE: 0.2,
  MIN_SIGNAL_SCORE: 0.2,
  MIN_AI_SCORE: TRADING_THRESHOLDS.SPOT_MIN_CONFIDENCE,
  RSI_BUY_MIN: 30,
  RSI_BUY_MAX: 70,
  ENABLE_VOLATILITY_FILTER: true,
  ENABLE_CONFIDENCE_FILTER: true,
  ENABLE_MARKET_CONDITION_FILTER: true,
  ENABLE_RSI_FILTER: true,
  ENABLE_NEWS_FILTER: false,
  ENABLE_CALENDAR_FILTER: false,
  ENABLE_TREND_FILTER: true,
  ENABLE_PREDICTION_FILTER: true,
} as const;

// =============================================================================
// SL/TP CONFIGURATION
// Python: central_config.py SL_TP_CONFIG
// =============================================================================
export const SL_TP_CONFIG = {
  DEFAULT_SL_MULTIPLIER: 30.0,
  DEFAULT_TP_MULTIPLIER: 0.5,
  ELITE_TP_MULTIPLIER: 3.0,
  TREND_SL_MULTIPLIER: 2.0,
  TREND_TP_MULTIPLIER: 2.0,
  VOLATILITY_SL_MULTIPLIER: 2.0,
  VOLATILITY_TP_MULTIPLIER: 0.5,
  RANGING_SL_MULTIPLIER: 1.0,
  RANGING_TP_MULTIPLIER: 0.5,
} as const;

// =============================================================================
// ADMIN CONFIGURATION
// Python: central_config.py ADMIN_CONFIG
// =============================================================================
export const ADMIN_CONFIG = {
  default_email: "erdalkucuk.tr@gmail.com",
  superadmin_email: "erdalkucuk.tr@gmail.com",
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
  // Connection
  AUTH_SUCCESS: "AUTH_SUCCESS",
  AUTH_FAILED: "AUTH_FAILED",
  PONG: "PONG",

  // State
  STATE_SNAPSHOT: "STATE_SNAPSHOT",

  // Trading
  ORDER_UPDATE: "ORDER_UPDATE",
  POSITION_UPDATE: "POSITION_UPDATE",
  POSITION_OPENED: "POSITION_OPENED",
  POSITION_CLOSED: "POSITION_CLOSED",
  TRADE_EXECUTED: "TRADE_EXECUTED",
  BALANCE_UPDATE: "BALANCE_UPDATE",

  // Bot
  BOT_STATUS_UPDATE: "BOT_STATUS_UPDATE",
  BOT_CREATED: "BOT_CREATED",

  // AI
  AI_SIGNAL: "AI_SIGNAL",
  AI_STATS_UPDATE: "AI_STATS_UPDATE",

  // User
  USER_UPDATE: "USER_UPDATE",
  KYC_UPDATE: "KYC_UPDATE",

  // System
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
