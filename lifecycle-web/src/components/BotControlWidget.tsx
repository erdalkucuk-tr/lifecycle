"use client";

import { useState, useEffect } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { useConfig } from "@/hooks/useConfig";
import {
    Cpu, Activity, Plus, Play, Square, StopCircle,
    TrendingUp, RefreshCw, BarChart2, Zap, Settings, Sliders,
    ChevronDown, ChevronUp, AlertTriangle, ShieldCheck, Calculator, Bot,
    Shield, DollarSign, ToggleLeft, ToggleRight, AlertOctagon,
    Wallet, Edit2, Check, X, RotateCcw
} from "lucide-react";
import { toNumber } from "../utils/decimal";

// Types
interface BotStats {
    total_profit_usdt: number;
    active_bots: number;
    win_rate: number;
}

interface MarketData {
    price: number;
    trend: "BULL" | "BEAR" | "NEUTRAL";
    volatility: "LOW" | "MEDIUM" | "HIGH";
}


const PROFILES = {
    CONSERVATIVE: {
        label: "Muhafazakar",
        grid: { grids: "10", spread: 0.15 }, // Wider spread, fewer grids
        dca: { safeties: "3", scale: "1.2" }
    },
    MODERATE: {
        label: "Dengeli",
        grid: { grids: "30", spread: 0.05 },
        dca: { safeties: "5", scale: "1.5" }
    },
    AGGRESSIVE: {
        label: "Agresif",
        grid: { grids: "60", spread: 0.02 }, // Tight spread, many grids
        dca: { safeties: "8", scale: "2.0" }
    }
};

interface BotControlWidgetProps {
    mode?: "standalone" | "embedded_manual" | "embedded_auto";
    defaultTab?: "GRID" | "DCA" | "AUTO";
    onTabChange?: (tab: "GRID" | "DCA" | "AUTO") => void;
}

export function BotControlWidget({
    mode = "standalone",
    defaultTab = "GRID",
    onTabChange
}: BotControlWidgetProps) {
    const { token, isAdmin } = useAuth();
    // ✅ Use botRunning, aiStats, botSettings, balance, marketType directly from store
    const {
        dataVersion, tickerInfo, prices, botRunning, setBotRunning,
        aiStats, botSettings, balance, setBalance,
        marketType, setMarketType
    } = useStore();
    const { sendCommand, connected } = useBackendWebSocket();
    const { config } = useConfig();
    const [activeTab, setActiveTab] = useState<"GRID" | "DCA" | "AUTO">(defaultTab);

    useEffect(() => {
        if (defaultTab) setActiveTab(defaultTab);
    }, [defaultTab]);

    const handleTabChange = (tab: "GRID" | "DCA" | "AUTO") => {
        setActiveTab(tab);
        if (onTabChange) onTabChange(tab);
    };

    // Filter tabs based on mode
    const availableTabs = mode === "embedded_auto"
        ? [] // No tabs needed if only auto
        : mode === "embedded_manual"
            ? ["GRID", "DCA"]
            : ["GRID", "DCA", "AUTO"];

    const [selectedProfile, setSelectedProfile] = useState<keyof typeof PROFILES>("MODERATE"); // Default Profile
    const [advancedMode, setAdvancedMode] = useState(false);
    const [isLoading, setIsLoading] = useState(false);
    const [aiResult, setAiResult] = useState<any>(null); // To store AI response
    const [marketData, setMarketData] = useState<MarketData>({ price: 0, trend: "NEUTRAL", volatility: "MEDIUM" });

    // Track AUTO bot state - sync with backend
    const isBotRunning = botRunning; // Mapped to store



    // Balance States
    const realBalance = balance || 0; // Store balance is always the active mode's balance




    // Form State
    const [symbol, setSymbol] = useState("BTCUSDT");
    const [investment, setInvestment] = useState("1000");
    const [leverage, setLeverage] = useState(1);

    // GRID Params
    const [gridParams, setGridParams] = useState({
        lower: "90000",
        upper: "100000",
        grids: "20",
        mode: "ARITHMETIC",
        tp_grid: config.risk.default_tp_pct
    });

    // DCA Params
    const [dcaParams, setDcaParams] = useState({
        base_order: "100",
        safety_order: "200",
        max_safety_orders: "5",
        price_deviation: "2.0",
        volume_scale: "1.5",
        step_scale: "1.2",
        tp_target: config.risk.default_tp_pct.toString()
    });

    // AUTO INVEST Params
    const [autoParams, setAutoParams] = useState({
        interval: "DAILY",
        amount: "50",
        strategy: "SMART_DIP" // or FIXED
    });

    // Real-time Market Data from Store
    useEffect(() => {
        const sym = symbol.toUpperCase();
        const currentPrice = prices[sym];
        const info = tickerInfo[sym];

        if (currentPrice && info) {
            // Use Real-time Data
            const priceChange = info.change;
            let trend: "BULL" | "BEAR" | "NEUTRAL" = "NEUTRAL";
            if (priceChange > 2) trend = "BULL";
            else if (priceChange < -2) trend = "BEAR";

            let volatility: "LOW" | "MEDIUM" | "HIGH" = "MEDIUM";
            if (Math.abs(priceChange) > 5) volatility = "HIGH";
            else if (Math.abs(priceChange) < 1) volatility = "LOW";

            setMarketData({
                price: currentPrice,
                trend,
                volatility
            });
        } else {
            // Fallback: Use last known or wait for stream
            // REST call removed to enforce WebSocket-only architecture
        }
    }, [symbol, prices, tickerInfo]);

    const calculateGridProfit = () => {
        const range = toNumber(gridParams.upper) - toNumber(gridParams.lower);
        const gridStep = range / parseInt(gridParams.grids);
        const profitPct = (gridStep / toNumber(gridParams.lower)) * 100;
        return profitPct.toFixed(2);
    };

    const handleProfileSelect = (profileKey: keyof typeof PROFILES) => {
        setSelectedProfile(profileKey);
        const p = PROFILES[profileKey];

        // Auto-fill Grid Params based on Profile using REAL market price
        const currentPrice = marketData.price > 0 ? marketData.price : 50000; // Fallback
        const spreadMultiplier = p.grid.spread;

        setGridParams(prev => ({
            ...prev,
            grids: p.grid.grids,
            lower: (currentPrice * (1 - spreadMultiplier)).toFixed(0),
            upper: (currentPrice * (1 + spreadMultiplier)).toFixed(0)
        }));

        // Auto-fill DCA
        setDcaParams(prev => ({
            ...prev,
            max_safety_orders: p.dca.safeties,
            volume_scale: p.dca.scale
        }));
    };

    const handleAISuggest = () => {
        // Dynamic AI Logic based on real market price
        if (activeTab === "GRID") {
            const current = marketData.price > 0 ? marketData.price : 50000;
            setGridParams({
                lower: (current * 0.9).toFixed(0),
                upper: (current * 1.1).toFixed(0),
                grids: "35",
                mode: "ARITHMETIC",
                tp_grid: 0.6
            });
        }
    };

    const handleCreate = async () => {
        if (!token) return;
        if (!connected) {
            alert("WebSocket bağlantısı yok. Lütfen bekleyin...");
            return;
        }

        setIsLoading(true);
        setAiResult(null);

        try {
            let commandType = "";
            let body: any = {};

            if (activeTab === "GRID") {
                commandType = "CREATE_GRID_BOT";
                body = {
                    symbol: symbol.toUpperCase(),
                    upper_price: toNumber(gridParams.upper),
                    lower_price: toNumber(gridParams.lower),
                    grid_count: parseInt(gridParams.grids),
                    total_investment: toNumber(investment),
                    mode: gridParams.mode,
                    direction: "NEUTRAL",
                    trailing_enabled: false,
                    ai_guardrail: true
                };
            } else if (activeTab === "DCA") {
                commandType = "CREATE_DCA_BOT";
                body = {
                    symbol: symbol.toUpperCase(),
                    base_order_size: toNumber(dcaParams.base_order),
                    safety_order_size: toNumber(dcaParams.safety_order),
                    max_safety_orders: parseInt(dcaParams.max_safety_orders),
                    price_deviation_pct: toNumber(dcaParams.price_deviation),
                    safety_order_volume_scale: toNumber(dcaParams.volume_scale),
                    safety_order_step_scale: toNumber(dcaParams.step_scale),
                    take_profit_pct: toNumber(dcaParams.tp_target),
                    side: "LONG"
                };
            } else if (activeTab === "AUTO") {
                commandType = "CREATE_AUTO_INVEST_BOT";
                body = {
                    name: `${symbol} Auto-Invest`,
                    symbol: symbol.toUpperCase(),
                    amount_per_interval: toNumber(autoParams.amount),
                    interval: autoParams.interval,
                    strategy: autoParams.strategy,
                    total_budget: toNumber(investment),
                    stake_after_buy: false
                };
            }

            const data = await sendCommand(commandType, body);

            if (data.ai_analysis) {
                setAiResult(data.ai_analysis);
            }

            if (data.success !== false) {
                // Success - bot created
                //                // console.log("Bot created successfully:", data);
            } else {
                // Rejection handled by rendering aiResult
            }

        } catch (e: any) {
            // console.error("Bot creation error:", e);

            alert("Bot oluşturma hatası: " + e.message);
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="h-full bg-binance-gray/30 border border-binance-gray rounded-xl flex flex-col overflow-hidden shadow-2xl">
            {/* Header */}


            {/* Navigation Tabs */}
            {mode === "standalone" && (
                <div className="flex bg-binance-black p-1 border-b border-binance-gray">
                    {availableTabs.map((tab: any) => (
                        <button
                            key={tab}
                            onClick={() => handleTabChange(tab)}
                            className={`flex-1 py-3 text-xs font-bold relative transition-all ${activeTab === tab
                                ? 'text-binance-yellow'
                                : 'text-gray-500 hover:text-gray-300'
                                }`}
                        >
                            {tab} BOT
                            {activeTab === tab && (
                                <div className="absolute bottom-0 left-0 w-full h-0.5 bg-binance-yellow shadow-[0_0_10px_rgba(250,204,21,0.5)]"></div>
                            )}
                        </button>
                    ))}
                </div>
            )}

            {/* Main Content - Only show when NOT in AUTO mode */}
            {(activeTab as string) !== "AUTO" && (
                <div className="flex-1 overflow-y-auto custom-scrollbar bg-binance-black/40">
                    <div className="p-5 space-y-6">

                        {/* NEW LOCATION: Strategy Profile Selector (ONLY FOR MANUAL MODES) */}
                        {(activeTab as string) !== "AUTO" && (
                            <div className="bg-gradient-to-r from-blue-900/40 to-purple-900/40 border border-blue-500/50 p-4 rounded-xl mb-6 shadow-lg">
                                <div className="flex justify-between items-center mb-3">
                                    <label className="text-sm text-white font-bold flex items-center gap-2">
                                        <Activity size={16} className="text-blue-400" />
                                        STRATEJİ SEÇİMİ
                                    </label>
                                    <span className="text-[10px] uppercase font-bold text-blue-300 bg-blue-500/20 px-2 py-1 rounded border border-blue-500/30">
                                        {activeTab} MODU AKTİF
                                    </span>
                                </div>
                                <div className="grid grid-cols-3 gap-3">
                                    {(Object.keys(PROFILES) as Array<keyof typeof PROFILES>).map((key, idx) => (
                                        <button
                                            key={key}
                                            onClick={() => {
                                                handleProfileSelect(key);
                                            }}
                                            className={`py-3 px-2 text-xs font-bold rounded-lg border transition-all flex flex-col items-center justify-center gap-1.5
                                            ${selectedProfile === key
                                                    ? 'bg-blue-600 border-blue-400 text-white shadow-[0_0_15px_rgba(37,99,235,0.5)] scale-105 z-10'
                                                    : 'bg-black/40 border-gray-700 text-gray-400 hover:bg-gray-800 hover:border-gray-500 hover:text-gray-200'}
                                        `}
                                        >
                                            <span>{PROFILES[key].label}</span>
                                            {selectedProfile === key && <div className="w-1.5 h-1.5 rounded-full bg-white animate-pulse shadow-[0_0_5px_white]"></div>}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Symbol & Investment Section (ONLY FOR MANUAL MODES) */}
                        {(activeTab as string) !== "AUTO" && (
                            <div className="grid grid-cols-2 gap-4">
                                <div className="col-span-1">
                                    <label className="text-[10px] text-gray-500 font-bold uppercase mb-1.5 block">İşlem Çifti</label>
                                    <div className="relative">
                                        <input
                                            type="text"
                                            value={symbol}
                                            onChange={(e) => setSymbol(e.target.value)}
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg py-2.5 px-3 text-sm font-bold text-white focus:border-binance-yellow focus:ring-1 focus:ring-binance-yellow outline-none transition-all uppercase"
                                        />
                                        <div className={`absolute right-3 top-2.5 text-xs font-bold flex items-center ${marketData.trend === 'BULL' ? 'text-trade-green' : marketData.trend === 'BEAR' ? 'text-trade-red' : 'text-gray-400'}`}>
                                            <TrendingUp size={12} className={`mr-1 ${marketData.trend === 'BEAR' ? 'rotate-180' : ''}`} />
                                            {marketData.trend === 'BULL' ? 'BULLISH' : marketData.trend === 'BEAR' ? 'BEARISH' : 'NEUTRAL'}
                                        </div>
                                    </div>
                                </div>
                                <div className="col-span-1">
                                    <label className="text-[10px] text-gray-500 font-bold uppercase mb-1.5 block">Yatırım (USDT)</label>
                                    <input
                                        type="number"
                                        value={investment}
                                        onChange={(e) => setInvestment(e.target.value)}
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg py-2.5 px-3 text-sm font-bold text-white focus:border-binance-yellow focus:ring-1 focus:ring-binance-yellow outline-none transition-all"
                                    />
                                </div>
                            </div>
                        )}

                        {/* Market Regime Indicator - DYNAMIC (ONLY FOR MANUAL MODES) */}
                        {(activeTab as string) !== "AUTO" && (
                            <div className={`bg-gradient-to-br from-binance-gray/80 to-binance-black border p-4 rounded-xl flex justify-between items-center mb-4 ${marketData.trend === 'BULL' ? 'border-trade-green/30' : marketData.trend === 'BEAR' ? 'border-trade-red/30' : 'border-binance-yellow/20'}`}>
                                <div>
                                    <h3 className="text-xs font-bold text-gray-400 uppercase mb-1">PİYASA REJİMİ (AI)</h3>
                                    <p className="text-xl font-bold text-white">
                                        {marketData.trend === 'BULL' ? 'YÜKSELİŞ TRENDİ' : marketData.trend === 'BEAR' ? 'DÜŞÜŞ TRENDİ' : 'YATAY PİYASA'}
                                    </p>
                                    {marketData.price > 0 && (
                                        <p className="text-xs text-gray-500 mt-1">${marketData.price.toLocaleString()}</p>
                                    )}
                                </div>
                                <span className={`px-3 py-1 rounded text-sm font-bold border ${marketData.trend === 'BULL' ? 'bg-trade-green/20 text-trade-green border-trade-green/30' : marketData.trend === 'BEAR' ? 'bg-trade-red/20 text-trade-red border-trade-red/30' : 'bg-gray-500/20 text-gray-400 border-gray-500/30'}`}>
                                    {marketData.trend === 'BULL' ? 'ALIM YÖNLÜ' : marketData.trend === 'BEAR' ? 'SATIM YÖNLÜ' : 'BEKLEMEDE'}
                                </span>
                            </div>
                        )}



                        {/* STRATEGY SPECIFIC SETTINGS */}

                        {/* ========= GRID BOT SETTINGS ========= */}
                        {activeTab === "GRID" && (
                            <div className="space-y-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
                                <div className="grid grid-cols-2 gap-4">
                                    <div className="bg-binance-gray/20 p-3 rounded-lg border border-gray-800">
                                        <label className="text-[10px] text-gray-500 uppercase block mb-1">Alt Fiyat Limit</label>
                                        <input
                                            type="number"
                                            value={gridParams.lower}
                                            onChange={(e) => setGridParams({ ...gridParams, lower: e.target.value })}
                                            className="w-full bg-transparent text-white font-mono font-bold outline-none"
                                        />
                                    </div>
                                    <div className="bg-binance-gray/20 p-3 rounded-lg border border-gray-800">
                                        <label className="text-[10px] text-gray-500 uppercase block mb-1">Üst Fiyat Limit</label>
                                        <input
                                            type="number"
                                            value={gridParams.upper}
                                            onChange={(e) => setGridParams({ ...gridParams, upper: e.target.value })}
                                            className="w-full bg-transparent text-white font-mono font-bold outline-none"
                                        />
                                    </div>
                                </div>

                                <div className="bg-binance-gray/20 p-4 rounded-lg border border-gray-800">
                                    <div className="flex justify-between mb-2">
                                        <label className="text-xs text-gray-400 font-bold">Grid Sayısı</label>
                                        <span className="text-xs text-binance-yellow font-mono">{gridParams.grids} Grids</span>
                                    </div>
                                    <input
                                        type="range"
                                        min="2" max="100"
                                        value={gridParams.grids}
                                        onChange={(e) => setGridParams({ ...gridParams, grids: e.target.value })}
                                        className="w-full h-1.5 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-binance-yellow"
                                    />
                                    <div className="flex justify-between mt-3 pt-3 border-t border-gray-700/50">
                                        <span className="text-[10px] text-gray-500">Tahmini Kazanç/Grid</span>
                                        <span className="text-xs font-bold text-trade-green">~{calculateGridProfit()}%</span>
                                    </div>
                                </div>

                                {advancedMode && (
                                    <div className="space-y-3 pt-2">
                                        <div className="flex items-center justify-between p-3 bg-binance-black border border-gray-800 rounded-lg">
                                            <div className="flex items-center gap-2">
                                                <AlertTriangle size={14} className="text-orange-500" />
                                                <span className="text-xs font-bold text-gray-300">Trailing Up</span>
                                            </div>
                                            <div className="w-10 h-5 bg-gray-700 rounded-full relative cursor-pointer">
                                                <div className="absolute right-0.5 top-0.5 w-4 h-4 bg-white rounded-full"></div>
                                            </div>
                                        </div>
                                        <div className="flex items-center justify-between p-3 bg-binance-black border border-gray-800 rounded-lg">
                                            <div className="flex items-center gap-2">
                                                <ShieldCheck size={14} className="text-trade-green" />
                                                <span className="text-xs font-bold text-gray-300">Stop Loss</span>
                                            </div>
                                            <input type="text" placeholder="İsteğe bağlı" className="w-20 bg-gray-900 border border-gray-700 rounded px-2 py-1 text-xs text-right text-white" />
                                        </div>
                                    </div>
                                )}
                            </div>
                        )}

                        {/* ========= DCA BOT SETTINGS ========= */}
                        {activeTab === "DCA" && (
                            <div className="space-y-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
                                <div className="grid grid-cols-2 gap-4">
                                    <div className="bg-binance-gray/20 p-3 rounded-lg border border-gray-800">
                                        <label className="text-[10px] text-gray-500 uppercase block mb-1">Başlangıç Emri (BO)</label>
                                        <div className="text-xs font-mono text-white flex items-center">
                                            <span className="text-gray-500 mr-1">$</span>
                                            <input
                                                type="number"
                                                value={dcaParams.base_order}
                                                onChange={(e) => setDcaParams({ ...dcaParams, base_order: e.target.value })}
                                                className="bg-transparent outline-none w-full"
                                            />
                                        </div>
                                    </div>
                                    <div className="bg-binance-gray/20 p-3 rounded-lg border border-gray-800">
                                        <label className="text-[10px] text-gray-500 uppercase block mb-1">Güvenlik Emri (SO)</label>
                                        <div className="text-xs font-mono text-white flex items-center">
                                            <span className="text-gray-500 mr-1">$</span>
                                            <input
                                                type="number"
                                                value={dcaParams.safety_order}
                                                onChange={(e) => setDcaParams({ ...dcaParams, safety_order: e.target.value })}
                                                className="bg-transparent outline-none w-full"
                                            />
                                        </div>
                                    </div>
                                </div>

                                <div className="space-y-2">
                                    <label className="text-xs text-gray-400 font-bold block">Fiyat Sapması (% Deviation)</label>
                                    <div className="flex flex-wrap gap-2">
                                        {["1.0", "1.5", "2.0", "3.0", "5.0"].map((val, idx) => (
                                            <button
                                                key={val}
                                                onClick={() => setDcaParams({ ...dcaParams, price_deviation: val })}
                                                className={`px-3 py-1.5 rounded-md text-xs font-bold border transition-all ${dcaParams.price_deviation === val ? 'bg-blue-500 border-blue-600 text-white' : 'bg-gray-800 border-gray-700 text-gray-400 hover:border-gray-500'}`}
                                            >
                                                %{val}
                                            </button>
                                        ))}
                                    </div>
                                </div>

                                <div className="bg-blue-500/10 border border-blue-500/30 p-3 rounded-lg flex gap-3 text-xs text-blue-200">
                                    <Calculator size={16} className="shrink-0" />
                                    <div>
                                        <span className="font-bold block mb-1">Max Risk Hesabı</span>
                                        {parseInt(dcaParams.max_safety_orders) * toNumber(dcaParams.safety_order) + toNumber(dcaParams.base_order)} USDT toplam fon gerekli.
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* Footer / Create Button */}
            <div className="p-4 bg-binance-black border-t border-binance-gray">
                <button
                    onClick={async () => {
                        if (activeTab === "AUTO") {
                            if (!connected) {
                                alert("WebSocket bağlantısı yok. Lütfen bekleyin...");
                                return;
                            }

                            setIsLoading(true);
                            try {
                                const commandType = isBotRunning ? "STOP_BOT" : "START_BOT";
                                // Requirements: 8.4 - Show loading indicator during start/stop
                                // Send market_type for SPOT/FUTURES support
                                const result = await sendCommand(commandType, {
                                    market_type: marketType || "SPOT"
                                }, 10000); // 10s timeout for safety (User reported timeout)

                                // Update bot running state from response
                                setBotRunning(result.is_running);

                                // Log performance metrics if available
                                if (result.startup_time_ms) {
                                    //                                    // console.log(`✅ Bot started in ${result.startup_time_ms}ms`);
                                }
                                if (result.shutdown_time_ms) {
                                    //                                    // console.log(`🛑 Bot stopped in ${result.shutdown_time_ms}ms`);
                                }

                                if (result.is_running) {
                                    // Bot started, trigger create if needed
                                    handleCreate();
                                }
                            } catch (e: any) {
                                // console.error("Failed to toggle bot:", e);

                                // Requirements: 8.5 - Display error message on failure
                                alert("Bot durumu değiştirilemedi: " + e.message);
                            } finally {
                                setIsLoading(false);
                            }
                        } else {
                            handleCreate();
                        }
                    }}
                    disabled={isLoading || (activeTab === "AUTO" && !connected)}
                    className={`w-full py-4 rounded-xl font-bold flex justify-center items-center transition-all shadow-lg hover:shadow-xl hover:scale-[1.02] active:scale-[0.98]
                        ${activeTab === 'GRID' ? 'bg-gradient-to-r from-binance-yellow to-yellow-500 text-black' :
                            activeTab === 'DCA' ? 'bg-gradient-to-r from-blue-500 to-blue-600 text-white' :
                                isBotRunning
                                    ? 'bg-gradient-to-r from-trade-red to-red-600 text-white'
                                    : 'bg-gradient-to-r from-trade-green to-emerald-600 text-white'}`}
                >
                    {isLoading ? (
                        <>
                            {/* Requirements: 8.4 - Show loading indicator during start/stop */}
                            <RefreshCw className="animate-spin mr-2" size={20} />
                            {isBotRunning ? 'Durduruluyor...' : 'Başlatılıyor...'}
                        </>
                    ) : activeTab === "AUTO" && isBotRunning ? (
                        <>
                            <StopCircle size={20} className="mr-2" />
                            Otomatik Botu Durdur
                        </>
                    ) : (
                        <>
                            <Play size={20} className="mr-2 fill-current" />
                            {activeTab} Botunu Başlat
                        </>
                    )}
                </button>

                {/* AI Signal Status - Only for AUTO mode */}
                {activeTab === "AUTO" && (
                    <div className="mt-4 space-y-3">
                        <div className="bg-gradient-to-br from-binance-gray/90 to-black border border-binance-yellow/30 rounded-xl p-4">
                            <div className="flex justify-between items-center mb-2">
                                <span className="text-xs text-gray-400 uppercase font-bold">AI ANALİZ DURUMU</span>
                                <Zap className="text-binance-yellow" size={16} />
                            </div>
                            <div className="flex items-center gap-2">
                                <div className={`w-2 h-2 rounded-full ${isBotRunning ? 'bg-trade-green animate-pulse' : 'bg-binance-yellow'}`}></div>
                                <span className={`text-sm font-bold ${isBotRunning ? 'text-trade-green' : 'text-binance-yellow'}`}>
                                    {isBotRunning ? 'Aktif - Otomatik Analiz' : 'Analiz Hazır - Manuel Mod'}
                                </span>
                            </div>

                            {/* AI Scan Stats */}
                            <div className="grid grid-cols-3 gap-2 mt-3 mb-1 text-center">
                                <div className="bg-binance-black/40 p-2 rounded-lg border border-gray-800">
                                    <div className="text-[9px] text-gray-500 uppercase">Toplam</div>
                                    <div className="text-sm font-bold text-gray-300">{aiStats.total_symbols}</div>
                                </div>
                                <div className="bg-binance-black/40 p-2 rounded-lg border border-gray-800">
                                    <div className="text-[9px] text-gray-500 uppercase">Taranan</div>
                                    <div className="text-sm font-bold text-binance-yellow">{aiStats.scanned_symbols}</div>
                                </div>
                                <div className="bg-binance-black/40 p-2 rounded-lg border border-gray-800">
                                    <div className="text-[9px] text-gray-500 uppercase">Hareketli</div>
                                    <div className="text-sm font-bold text-trade-green">{aiStats.active_symbols}</div>
                                </div>
                            </div>

                            {/* Analiz butonu - Bot durumundan bağımsız her zaman göster */}
                            <div className="mt-3 space-y-2">
                                <p className="text-[10px] text-gray-500">
                                    {isBotRunning ? 'Her 3 dakikada otomatik analiz yapılıyor' : 'Manuel analiz için butona tıklayın'}
                                </p>
                                <button
                                    onClick={async () => {
                                        if (!connected) {
                                            alert('❌ WebSocket bağlantısı yok');
                                            return;
                                        }
                                        try {
                                            await sendCommand("TRIGGER_ANALYSIS", {});
                                            alert('✅ Manuel analiz başlatıldı!');
                                        } catch (e: any) {
                                            // console.error("Error:", error); // Auto-added error handling
                                            alert('❌ Analiz başlatılamadı: ' + e.message);
                                        }
                                    }}
                                    disabled={!connected}
                                    className="w-full py-2 px-3 bg-binance-yellow/20 hover:bg-binance-yellow/30 text-binance-yellow text-xs font-bold rounded-lg border border-binance-yellow/30 transition-all flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                                >
                                    <RefreshCw size={12} />
                                    Şimdi Analiz Yap
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                {/* 💰 VARLIKLARIM - My Assets (LIVE MODE ONLY) */}
                <div className="mt-4 rounded-xl p-4 bg-gradient-to-br from-green-900/30 to-emerald-900/30 border border-green-500/30">
                    <div className="flex items-center justify-between mb-3">
                        <div className="flex items-center gap-2">
                            <Wallet size={16} className="text-green-400" />
                            <span className="text-xs font-bold text-white uppercase">Varlıklarım</span>
                            <span className="text-[10px] px-1.5 py-0.5 rounded bg-green-500/20 text-green-300 border border-green-500/30">
                                Gerçek
                            </span>
                        </div>
                    </div>

                    {/* Balance Display - LIVE ONLY */}
                    <div className="space-y-2">
                        <div className="flex justify-between items-center">
                            <span className="text-gray-400 text-sm">USDT (Binance)</span>
                            <span className="text-lg font-bold text-green-300 font-mono">
                                {realBalance.toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 4 })}
                            </span>
                        </div>
                        <div className="text-[10px] text-green-400">
                            ✅ Gerçek Binance bakiyeniz gösteriliyor
                        </div>
                    </div>
                </div>
            </div>
        </div >
    );
}
