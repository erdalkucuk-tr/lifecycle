"use client";

import { useState, useEffect, useCallback } from 'react';
import { API_BASE_URL } from '@/utils/endpoints';

/**
 * Backend Configuration Types
 * These mirror the structure returned by /api/v1/public/config
 */
export interface BackendConfig {
    labels: {
        min_trade_confidence: string;
        default_sl: string;
        default_tp: string;
        reserve_balance: string;
        max_positions: string;
    };
    default_trading_pairs: string[];
    risk: {
        default_sl_pct: number;
        default_tp_pct: number;
        trend_sl_pct: number;
        trend_tp_pct: number;
        volatility_sl_pct: number;
        volatility_tp_pct: number;
        ranging_sl_pct: number;
        ranging_tp_pct: number;
    };
    position: {
        min_percent: number;
        max_percent: number;
        base_percent: number;
    };
    limits: {
        max_open_positions: number;
        min_trade_amount: number;
        max_positions_per_symbol: number;
        reserve_balance_pct: number;
        usable_balance_pct: number;
        trading_fee_rate: number;
    };
    futures: {
        default_leverage: number;
    };
    filters: {
        min_trade_confidence: number;
        min_trade_confidence_pct: number;
        min_trend_score: number;
        min_signal_score: number;
        min_ai_score: number;
        vol_3h_threshold: number;
        rsi_buy_min: number;
        rsi_buy_max: number;
        enabled: {
            volatility: boolean;
            confidence: boolean;
            market_condition: boolean;
            rsi: boolean;
            news: boolean;
            calendar: boolean;
            trend: boolean;
            prediction: boolean;
        };
    };
    timing: {
        scheduler_interval: number;
        analysis_concurrency: number;
        position_cooldown_minutes: number;
    };
    blacklist: {
        confidence_threshold: number;
        cooldown_minutes: number;
    };
    arbitrage: {
        min_spread_pct: number;
        supported_pairs: string[];
    };
    safety: {
        live_trading_safe_mode: boolean;
        max_order_usdt: number;
    };
    trading_bots: {
        types: TradingBotType[];
        filter_tabs: { id: string; label: string }[];
    };
    timestamp: string;
}

// Trading Bot Type (from constants.py)
export interface TradingBotType {
    id: string;
    name: string;
    description: string;
    category: string[];
    icon: string;
    color: string;
    enabled: boolean;
    is_primary?: boolean;
}

/**
 * Default fallback config (used if backend is unavailable)
 * These should match backend constants.py defaults
 */
export const DEFAULT_CONFIG: BackendConfig = {
    labels: {
        min_trade_confidence: "Min. Güven Skoru",
        default_sl: "Stop Loss (%)",
        default_tp: "Take Profit (%)",
        reserve_balance: "Rezerv Bakiye (%)",
        max_positions: "Max. Pozisyon Sayısı",
    },
    default_trading_pairs: ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"],
    risk: {
        default_sl_pct: 30.0,
        default_tp_pct: 0.5,
        trend_sl_pct: 30.0,
        trend_tp_pct: 0.5,
        volatility_sl_pct: 30.0,
        volatility_tp_pct: 0.5,
        ranging_sl_pct: 30.0,
        ranging_tp_pct: 0.5,
    },
    position: {
        min_percent: 2.0,
        max_percent: 20.0,
        base_percent: 5.0,
    },
    limits: {
        max_open_positions: 25,
        min_trade_amount: 1.0,
        max_positions_per_symbol: 5,
        reserve_balance_pct: 33.33,
        usable_balance_pct: 66.67,
        trading_fee_rate: 0.001, // 0.1% per trade (Binance standard)
    },
    futures: {
        default_leverage: 1, // Matches constants.py
    },
    filters: {
        min_trade_confidence: 0.20, // Matches constants.py MIN_TRADE_CONFIDENCE
        min_trade_confidence_pct: 20,
        min_trend_score: 0.20,
        min_signal_score: 0.20,
        min_ai_score: 0.20,
        vol_3h_threshold: 0.15,
        rsi_buy_min: 15,
        rsi_buy_max: 85,
        enabled: {
            volatility: true,
            confidence: true,
            market_condition: true,
            rsi: true,
            news: true,
            calendar: true,
            trend: true,
            prediction: true,
        },
    },
    timing: {
        scheduler_interval: 5, // Matches constants.py SCHEDULER_HEDGE_FUND_INTERVAL
        analysis_concurrency: 10,
        position_cooldown_minutes: 15, // Matches constants.py POSITION_COOLDOWN_MINUTES
    },
    blacklist: {
        confidence_threshold: 0.19, // Matches constants.py BLACKLIST_CONFIDENCE_THRESHOLD
        cooldown_minutes: 60,       // Matches constants.py BLACKLIST_COOLDOWN_MINUTES
    },
    arbitrage: {
        min_spread_pct: 0.5,
        supported_pairs: ["BTC/USDT", "ETH/USDT", "SOL/USDT", "XRP/USDT", "BNB/USDT"],
    },
    safety: {
        live_trading_safe_mode: true,
        max_order_usdt: 50.0,
    },
    trading_bots: {
        types: [
            { id: "spot-grid", name: "Spot Grid", description: "Düşükten al yüksekten sat, 7/24 kullanılabilirlik", category: ["all", "sideways"], icon: "grid", color: "yellow", enabled: true },
            { id: "spot-dca", name: "Spot DCA", description: "Ortalama giriş maliyetini düşür, geri dönüşlerden kâr et", category: ["all", "bearish"], icon: "arrow-down-up", color: "emerald", enabled: true },
            { id: "lifecycle-ai", name: "Lifecycle AI Bot", description: "Yapay zeka destekli otomatik işlem", category: ["all"], icon: "bot", color: "purple-gradient", enabled: true, is_primary: true },
        ],
        filter_tabs: [
            { id: "all", label: "Tümü" },
            { id: "algos", label: "Algoritmalar" },
            { id: "sideways", label: "Yatay" },
            { id: "bullish", label: "Yükseliş" },
            { id: "bearish", label: "Düşüş" },
        ],
    },
    timestamp: new Date().toISOString(),
};

// Global cache
let cachedConfig: BackendConfig | null = null;
let lastFetchTime: number = 0;
const CACHE_DURATION_MS = 5 * 60 * 1000; // 5 minutes

/**
 * Hook to fetch and cache backend configuration
 */
export function useConfig() {
    const [config, setConfig] = useState<BackendConfig>(cachedConfig || DEFAULT_CONFIG);
    const [loading, setLoading] = useState(!cachedConfig);
    const [error, setError] = useState<string | null>(null);

    const fetchConfig = useCallback(async (force = false) => {
        // Use cache if still valid
        if (!force && cachedConfig && Date.now() - lastFetchTime < CACHE_DURATION_MS) {
            setConfig(cachedConfig);
            setLoading(false);
            return cachedConfig;
        }

        setLoading(true);
        setError(null);

        try {
            const response = await fetch(`${API_BASE_URL}/api/v1/public/config`, {
                method: 'GET',
                headers: { 'Content-Type': 'application/json' },
            });

            if (!response.ok) {
                throw new Error(`Config fetch failed: ${response.status}`);
            }

            const data: BackendConfig = await response.json();

            // Deep merge with default config to ensure all fields exist
            // This prevents crashes if backend returns partial config
            const mergedConfig: BackendConfig = {
                ...DEFAULT_CONFIG,
                ...data,
                // Merge nested objects that are critical
                labels: { ...DEFAULT_CONFIG.labels, ...(data.labels || {}) },
                risk: { ...DEFAULT_CONFIG.risk, ...(data.risk || {}) },
                position: { ...DEFAULT_CONFIG.position, ...(data.position || {}) },
                limits: { ...DEFAULT_CONFIG.limits, ...(data.limits || {}) },
                futures: { ...DEFAULT_CONFIG.futures, ...(data.futures || {}) },
                filters: {
                    ...DEFAULT_CONFIG.filters,
                    ...(data.filters || {}),
                    enabled: { ...DEFAULT_CONFIG.filters.enabled, ...(data.filters?.enabled || {}) }
                },
                timing: { ...DEFAULT_CONFIG.timing, ...(data.timing || {}) },
                blacklist: { ...DEFAULT_CONFIG.blacklist, ...(data.blacklist || {}) },
                arbitrage: { ...DEFAULT_CONFIG.arbitrage, ...(data.arbitrage || {}) },
                safety: { ...DEFAULT_CONFIG.safety, ...(data.safety || {}) },
                trading_bots: {
                    ...DEFAULT_CONFIG.trading_bots,
                    ...(data.trading_bots || {}),
                    // For arrays like types/filter_tabs we usually want to replace, not merge by index
                    // But if data.trading_bots.types is missing, keep default
                }
            };

            cachedConfig = mergedConfig;
            lastFetchTime = Date.now();
            setConfig(mergedConfig);
            return mergedConfig;
        } catch (err) {
            // console.error('[useConfig] Failed to fetch config:', err);

            setError(err instanceof Error ? err.message : 'Unknown error');
            // Return default config on error
            return DEFAULT_CONFIG;
        } finally {
            setLoading(false);
        }
    }, []);

    // Fetch on mount
    useEffect(() => {
        fetchConfig();
    }, [fetchConfig]);

    const updateConfig = useCallback(async (updates: Partial<BackendConfig> | Record<string, any>) => {
        try {
            // Optimistic update (optional, skipping for safety)
            const response = await fetch(`${API_BASE_URL}/api/v1/config`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    // Add auth header if token is available in context/storage, usually handled by interceptors or here manually if needed
                    // For now assuming existing auth mechanism or cookie
                },
                body: JSON.stringify(updates)
            });

            if (!response.ok) throw new Error("Config update failed");

            // Refresh to get canonical state
            await fetchConfig(true);
            return true;
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Update failed');
            return false;
        }
    }, [fetchConfig]);

    return {
        config,
        loading,
        error,
        refresh: () => fetchConfig(true),
        refreshConfig: () => fetchConfig(true), // Alias for compatibility
        updateConfig,
        // Convenience getters
        minTradeConfidencePct: config.filters.min_trade_confidence_pct,
        defaultSlPct: config.risk.default_sl_pct,
        defaultTpPct: config.risk.default_tp_pct,
        reserveBalancePct: config.limits.reserve_balance_pct,
        maxOpenPositions: config.limits.max_open_positions,
        defaultLeverage: config.futures.default_leverage,
    };
}

/**
 * Get cached config synchronously (for non-hook contexts)
 * Returns default if not yet loaded
 */
export function getConfig(): BackendConfig {
    return cachedConfig || DEFAULT_CONFIG;
}

/**
 * Pre-fetch config (call during app initialization)
 */
export async function prefetchConfig(): Promise<BackendConfig> {
    if (cachedConfig && Date.now() - lastFetchTime < CACHE_DURATION_MS) {
        return cachedConfig;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/v1/public/config`);
        if (response.ok) {
            cachedConfig = await response.json();
            lastFetchTime = Date.now();
            return cachedConfig!;
        }
    } catch (err) {
        // console.error('[prefetchConfig] Failed:', err);

    }

    return DEFAULT_CONFIG;
}
