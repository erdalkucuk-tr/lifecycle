"use client";

import { useState, useEffect } from "react";
import {
    Activity, Settings, TrendingUp, Gauge, BarChart2,
    RefreshCw, Save, ChevronDown, ChevronRight, CheckCircle,
    XCircle, Info, Sliders
} from "lucide-react";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { toNumber } from "../utils/decimal";

interface IndicatorParam {
    name: string;
    value: number;
    min: number | null;
    max: number | null;
    step: number | null;
    description: string;
}

interface Indicator {
    id: string;
    name: string;
    category: string;
    enabled: boolean;
    weight: number;
    params: IndicatorParam[];
}

interface SymbolConfig {
    symbol: string;
    enabled_indicators: string[];
    indicator_params: Record<string, Record<string, number>>;
    auto_select: boolean;
}

interface AnalysisResult {
    symbol: string;
    signal: string;
    confidence: number;
    score: number;
    market_condition: string;
    recommended_action: string;
    indicators: {
        id: string;
        signal: string;
        value: number;
        confidence: number;
    }[];
}


const CATEGORY_ICONS: Record<string, React.ReactNode> = {
    TREND: <TrendingUp size={14} className="text-blue-400" />,
    MOMENTUM: <Gauge size={14} className="text-purple-400" />,
    VOLATILITY: <Activity size={14} className="text-orange-400" />,
    VOLUME: <BarChart2 size={14} className="text-green-400" />,
};

const SIGNAL_COLORS: Record<string, string> = {
    STRONG_BUY: "text-trade-green bg-trade-green/20",
    BUY: "text-trade-green/80 bg-trade-green/10",
    NEUTRAL: "text-gray-400 bg-gray-400/10",
    SELL: "text-trade-red/80 bg-trade-red/10",
    STRONG_SELL: "text-trade-red bg-trade-red/20",
};

interface IndicatorConfigWidgetProps {
    symbol?: string;
    className?: string;
}

export default function IndicatorConfigWidget({
    symbol = "BTCUSDT",
    className = ""
}: IndicatorConfigWidgetProps) {
    const { token } = useAuth();
    const { sendCommand } = useBackendWebSocket();
    const [activeSymbol, setActiveSymbol] = useState(symbol);
    const [registry, setRegistry] = useState<Record<string, Indicator>>({});
    const [config, setConfig] = useState<SymbolConfig | null>(null);
    const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
    const [loading, setLoading] = useState(true);
    const [analyzing, setAnalyzing] = useState(false);
    const [saving, setSaving] = useState(false);
    const [expandedCategory, setExpandedCategory] = useState<string | null>(null);
    const [localParams, setLocalParams] = useState<Record<string, Record<string, number>>>({});
    const [enabledIndicators, setEnabledIndicators] = useState<string[]>([]);
    const [autoSelect, setAutoSelect] = useState(true);

    const symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"];

    // Fetch indicator registry
    useEffect(() => {
        const fetchRegistry = async () => {
            try {
                // Refactored to WebSocket
                const data = await sendCommand<{ indicators: Record<string, Indicator> }>("GET_INDICATOR_REGISTRY", {});
                setRegistry(data.indicators);
            } catch (e) {
                // console.error("Failed to fetch registry:", e);

            }
        };
        fetchRegistry();
    }, []);

    // Fetch symbol config
    useEffect(() => {
        const fetchConfig = async () => {
            setLoading(true);
            try {
                // Refactored to WebSocket
                const data = await sendCommand<{ config: SymbolConfig }>("GET_INDICATOR_CONFIG", { symbol: activeSymbol });

                if (data.config) {
                    setConfig(data.config);
                    setEnabledIndicators(data.config.enabled_indicators || []);
                    setLocalParams(data.config.indicator_params || {});
                    setAutoSelect(data.config.auto_select ?? true);
                } else {
                    // No config, use defaults
                    setEnabledIndicators([]);
                    setLocalParams({});
                    setAutoSelect(true);
                }
            } catch (e) {
                // console.error("Failed to fetch config:", e);

            } finally {
                setLoading(false);
            }
        };
        fetchConfig();
    }, [activeSymbol]);

    // Run analysis
    const runAnalysis = async () => {
        setAnalyzing(true);
        try {
            // Refactored to WebSocket
            const data = await sendCommand<{ analysis: AnalysisResult }>("RUN_INDICATOR_ANALYSIS", {
                symbol: activeSymbol,
                timeframe: "1h"
            });
            setAnalysis(data.analysis);
        } catch (e) {
            // console.error("Analysis failed:", e);

        } finally {
            setAnalyzing(false);
        }
    };

    // Save configuration
    const saveConfig = async () => {
        if (!token) return;

        setSaving(true);
        try {
            // Refactored to WebSocket
            await sendCommand("SAVE_INDICATOR_CONFIG", {
                symbol: activeSymbol,
                enabled_indicators: enabledIndicators,
                indicator_params: localParams,
                auto_select: autoSelect
            });
            // Success feedback
//            // console.log("Config saved!");
        } catch (e) {
            // console.error("Save failed:", e);

        } finally {
            setSaving(false);
        }
    };

    // Toggle indicator
    const toggleIndicator = (id: string) => {
        if (enabledIndicators.includes(id)) {
            setEnabledIndicators(prev => prev.filter(i => i !== id));
        } else {
            setEnabledIndicators(prev => [...prev, id]);
        }
    };

    // Update param
    const updateParam = (indicatorId: string, paramName: string, value: number) => {
        setLocalParams(prev => ({
            ...prev,
            [indicatorId]: {
                ...prev[indicatorId],
                [paramName]: value
            }
        }));
    };

    // Group indicators by category
    const groupedIndicators = Object.values(registry).reduce((acc, ind) => {
        if (!acc[ind.category]) acc[ind.category] = [];
        acc[ind.category].push(ind);
        return acc;
    }, {} as Record<string, Indicator[]>);

    return (
        <div className={`bg-binance-gray/50 rounded-xl border border-binance-gray ${className}`}>
            {/* Header */}
            <div className="p-4 border-b border-binance-gray">
                <div className="flex items-center justify-between mb-3">
                    <h2 className="text-sm font-semibold text-white flex items-center">
                        <Sliders size={16} className="mr-2 text-binance-yellow" />
                        İndikatör Konfigürasyonu
                    </h2>
                    <div className="flex items-center space-x-2">
                        <button
                            onClick={runAnalysis}
                            disabled={analyzing}
                            className="px-3 py-1.5 bg-blue-500/20 text-blue-400 text-xs rounded-lg hover:bg-blue-500/30 transition-colors flex items-center space-x-1"
                        >
                            {analyzing ? (
                                <RefreshCw size={12} className="animate-spin" />
                            ) : (
                                <Activity size={12} />
                            )}
                            <span>Analiz</span>
                        </button>
                        <button
                            onClick={saveConfig}
                            disabled={saving}
                            className="px-3 py-1.5 bg-trade-green/20 text-trade-green text-xs rounded-lg hover:bg-trade-green/30 transition-colors flex items-center space-x-1"
                        >
                            {saving ? (
                                <RefreshCw size={12} className="animate-spin" />
                            ) : (
                                <Save size={12} />
                            )}
                            <span>Kaydet</span>
                        </button>
                    </div>
                </div>

                {/* Symbol Selector */}
                <div className="flex space-x-1">
                    {symbols.map((s, idx) => (
                        <button key={s}
                            onClick={() => setActiveSymbol(s)}
                            className={`px-2 py-1 text-[10px] rounded transition-colors ${activeSymbol === s
                                ? "bg-binance-yellow text-black font-medium"
                                : "bg-binance-black/50 text-gray-400 hover:text-white"
                                }`}
                        >
                            {s.replace("USDT", "")}
                        </button>
                    ))}
                </div>
            </div>

            {/* Analysis Result */}
            {analysis && (
                <div className="p-4 border-b border-binance-gray bg-binance-black/30">
                    <div className="flex items-center justify-between mb-2">
                        <span className="text-xs text-gray-400">Analiz Sonucu</span>
                        <span className={`text-xs px-2 py-0.5 rounded ${SIGNAL_COLORS[analysis.signal]}`}>
                            {analysis.signal}
                        </span>
                    </div>
                    <div className="grid grid-cols-3 gap-2 text-center">
                        <div>
                            <p className="text-lg font-bold text-white">{(analysis.confidence * 100).toFixed(1)}%</p>
                            <p className="text-[10px] text-gray-500">Güven</p>
                        </div>
                        <div>
                            <p className="text-lg font-bold text-white">{analysis.score.toFixed(2)}</p>
                            <p className="text-[10px] text-gray-500">Skor</p>
                        </div>
                        <div>
                            <p className="text-xs font-medium text-gray-300">{analysis.market_condition}</p>
                            <p className="text-[10px] text-gray-500">Piyasa</p>
                        </div>
                    </div>
                </div>
            )}

            {/* Auto Select Toggle */}
            <div className="p-4 border-b border-binance-gray">
                <label className="flex items-center justify-between cursor-pointer">
                    <span className="text-xs text-gray-400">
                        Otomatik İndikatör Seçimi (AI)
                    </span>
                    <div className="relative">
                        <input
                            type="checkbox"
                            checked={autoSelect}
                            onChange={(e) => setAutoSelect(e.target.checked)}
                            className="sr-only"
                        />
                        <div className={`w-10 h-5 rounded-full transition-colors ${autoSelect ? "bg-trade-green" : "bg-binance-gray"
                            }`}>
                            <div className={`w-4 h-4 bg-white rounded-full shadow transform transition-transform ${autoSelect ? "translate-x-5" : "translate-x-0.5"
                                } mt-0.5`} />
                        </div>
                    </div>
                </label>
                {autoSelect && (
                    <p className="text-[10px] text-gray-500 mt-1">
                        Sistem piyasa koşullarına göre en uygun indikatörleri seçer
                    </p>
                )}
            </div>

            {/* Indicators List */}
            <div className="max-h-80 overflow-y-auto">
                {loading ? (
                    <div className="p-4 text-center">
                        <RefreshCw size={20} className="animate-spin mx-auto text-gray-500" />
                    </div>
                ) : (
                    Object.entries(groupedIndicators).map(([category, indicators]) => (
                        <div key={category} className="border-b border-binance-gray last:border-0">
                            {/* Category Header */}
                            <button
                                onClick={() => setExpandedCategory(
                                    expandedCategory === category ? null : category
                                )}
                                className="w-full px-4 py-3 flex items-center justify-between hover:bg-binance-black/30 transition-colors"
                            >
                                <div className="flex items-center space-x-2">
                                    {CATEGORY_ICONS[category] || <Settings size={14} />}
                                    <span className="text-xs font-medium text-white">{category}</span>
                                    <span className="text-[10px] text-gray-500">
                                        ({indicators.filter(i => enabledIndicators.includes(i.id)).length}/{indicators.length})
                                    </span>
                                </div>
                                {expandedCategory === category ? (
                                    <ChevronDown size={14} className="text-gray-500" />
                                ) : (
                                    <ChevronRight size={14} className="text-gray-500" />
                                )}
                            </button>

                            {/* Indicators */}
                            {expandedCategory === category && (
                                <div className="px-4 pb-3 space-y-2">
                                    {indicators.map((indicator, idx) => (
                                        <div key={indicator.id}
                                            className="bg-binance-black/50 rounded-lg p-3"
                                        >
                                            <div className="flex items-center justify-between mb-2">
                                                <div className="flex items-center space-x-2">
                                                    <button
                                                        onClick={() => toggleIndicator(indicator.id)}
                                                        disabled={autoSelect}
                                                        className={`w-5 h-5 rounded flex items-center justify-center transition-colors ${enabledIndicators.includes(indicator.id)
                                                            ? "bg-trade-green text-white"
                                                            : "bg-binance-gray text-gray-500"
                                                            } ${autoSelect ? "opacity-50 cursor-not-allowed" : ""}`}
                                                    >
                                                        {enabledIndicators.includes(indicator.id) && (
                                                            <CheckCircle size={12} />
                                                        )}
                                                    </button>
                                                    <span className="text-xs text-white">{indicator.name}</span>
                                                </div>
                                                <span className="text-[10px] text-gray-500 font-mono">
                                                    {indicator.id}
                                                </span>
                                            </div>

                                            {/* Parameters */}
                                            {indicator.params.length > 0 && enabledIndicators.includes(indicator.id) && (
                                                <div className="mt-2 space-y-2 pl-7">
                                                    {indicator.params.map(param => (
                                                        <div key={param.name} className="flex items-center justify-between">
                                                            <span className="text-[10px] text-gray-400">{param.name}</span>
                                                            <input
                                                                type="number"
                                                                value={localParams[indicator.id]?.[param.name] ?? param.value}
                                                                onChange={(e) => updateParam(
                                                                    indicator.id,
                                                                    param.name,
                                                                    toNumber(e.target.value)
                                                                )}
                                                                min={param.min ?? undefined}
                                                                max={param.max ?? undefined}
                                                                step={param.step ?? 1}
                                                                className="w-16 px-2 py-1 bg-binance-gray text-white text-xs rounded border border-binance-gray focus:border-binance-yellow focus:outline-none text-right"
                                                            />
                                                        </div>
                                                    ))}
                                                </div>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>
                    ))
                )}
            </div>

            {/* Footer */}
            <div className="p-3 border-t border-binance-gray text-center">
                <p className="text-[10px] text-gray-600">
                    {enabledIndicators.length} indikatör aktif
                    {autoSelect && " (otomatik)"}
                </p>
            </div>
        </div>
    );
}
