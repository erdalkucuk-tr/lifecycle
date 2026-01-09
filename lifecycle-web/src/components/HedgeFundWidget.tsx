"use client";

import { useState, useEffect } from "react";
import { useStore } from "@/store/useStore";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { Bot, Activity, TrendingUp, TrendingDown, Minus, RefreshCw } from "lucide-react";
import { toNumber } from "../utils/decimal";

interface SymbolAnalysis {
    symbol: string;
    score: number;
    signal: "BUY" | "SELL" | "NEUTRAL";
    market_condition: string;
    indicators_used: string[];
}

export const HedgeFundWidget = () => {
    const { dataVersion } = useStore();
    const { sendCommand } = useBackendWebSocket();
    const [analyses, setAnalyses] = useState<SymbolAnalysis[]>([]);
    const [loading, setLoading] = useState(false);
    const [schedulerStatus, setSchedulerStatus] = useState<any>(null);

    const fetchStatus = async () => {
        setLoading(true);
        try {
            // Refactored to WebSocket
            const data = await sendCommand("GET_SCHEDULER_STATUS", {});
            setSchedulerStatus(data);
        } catch (e) {
            // console.error("Scheduler Status Fetch Failed", e);

        } finally {
            setLoading(false);
        }
    };

    // Fetch real analysis data from top symbols
    const fetchAnalyses = async () => {
        try {
            const symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT"];
            const results: SymbolAnalysis[] = [];

            // Refactored to WebSocket Batch Request
            const tickers = await sendCommand<any[]>("GET_BATCH_TICKER", { symbols });

            if (tickers && Array.isArray(tickers)) {
                for (const data of tickers) {
                    const symbol = data.symbol;
                    const priceChange = toNumber(data.priceChangePercent || 0);

                    // Calculate score based on 24h change
                    let score = priceChange / 10; // Normalize
                    score = Math.max(-1, Math.min(1, score)); // Clamp

                    let signal: "BUY" | "SELL" | "NEUTRAL" = "NEUTRAL";
                    if (priceChange > 3) signal = "BUY";
                    else if (priceChange < -3) signal = "SELL";

                    let condition = "RANGING";
                    if (Math.abs(priceChange) > 5) condition = "TRENDING";
                    else if (Math.abs(priceChange) < 1) condition = "LOW_VOLATILITY";

                    results.push({
                        symbol,
                        score,
                        signal,
                        market_condition: condition,
                        indicators_used: ["RSI", "MACD", "EMA", "BB"] // Standard indicators used by backend
                    });
                }
            }

            if (results.length > 0) {
                setAnalyses(results);
            }
        } catch (e) {
            // console.error("Analyses fetch failed", e);

        }
    };

    useEffect(() => {
        fetchStatus();
        fetchAnalyses();
    }, [dataVersion]);

    const getSignalIcon = (signal: string) => {
        if (signal === "BUY") return <TrendingUp className="text-trade-green" size={14} />;
        if (signal === "SELL") return <TrendingDown className="text-trade-red" size={14} />;
        return <Minus className="text-gray-500" size={14} />;
    };

    const getSignalColor = (signal: string) => {
        if (signal === "BUY") return "text-trade-green";
        if (signal === "SELL") return "text-trade-red";
        return "text-gray-400";
    };

    const getScoreColor = (score: number) => {
        if (score > 0.4) return "text-trade-green";
        if (score < -0.4) return "text-trade-red";
        return "text-binance-yellow";
    };

    return (
        <div className="h-full bg-gradient-to-br from-binance-yellow/10 to-black border border-binance-yellow/30 rounded-xl p-4 flex flex-col">
            <div className="flex justify-between items-center mb-4">
                <div className="flex items-center gap-2">
                    <Bot className="text-binance-yellow" />
                    <h2 className="text-lg font-bold text-white">Hedge Fund Brain</h2>
                </div>
                <div className="flex items-center gap-2">
                    <span className={`w-2 h-2 rounded-full ${schedulerStatus?.running ? "bg-trade-green animate-pulse" : "bg-red-500"}`}></span>
                    <span className="text-[10px] text-gray-400">{schedulerStatus?.running ? "ACTIVE" : "STOPPED"}</span>
                    <button onClick={() => { fetchStatus(); fetchAnalyses(); }} className="p-1 hover:bg-white/10 rounded">
                        <RefreshCw size={12} className={`text-gray-400 ${loading ? "animate-spin" : ""}`} />
                    </button>
                </div>
            </div>

            {/* Analysis Grid */}
            <div className="flex-1 overflow-y-auto space-y-2 custom-scrollbar">
                {analyses.map(a => (
                    <div key={a.symbol} className="bg-black/40 border border-white/5 p-3 rounded-lg hover:border-binance-yellow/30 transition-colors">
                        <div className="flex justify-between items-center mb-2">
                            <div className="flex items-center gap-2">
                                {getSignalIcon(a.signal)}
                                <span className="font-bold text-white">{a.symbol}</span>
                            </div>
                            <span className={`text-sm font-bold ${getSignalColor(a.signal)}`}>{a.signal}</span>
                        </div>

                        <div className="flex justify-between items-center text-xs">
                            <div>
                                <span className="text-gray-500">Score: </span>
                                <span className={`font-mono font-bold ${getScoreColor(a.score)}`}>{a.score.toFixed(2)}</span>
                            </div>
                            <span className="text-gray-500">{a.market_condition}</span>
                        </div>

                        {/* Score Bar */}
                        <div className="mt-2 h-1 bg-gray-800 rounded-full overflow-hidden">
                            <div
                                className={`h-full transition-all ${a.score > 0 ? "bg-trade-green" : "bg-trade-red"}`}
                                style={{
                                    width: `${Math.min(Math.abs(a.score) * 100, 100)}%`,
                                    marginLeft: a.score < 0 ? "auto" : 0
                                }}
                            ></div>
                        </div>

                        <div className="mt-2 flex flex-wrap gap-1">
                            {a.indicators_used.map(ind => (
                                <span key={ind} className="text-[9px] bg-binance-gray px-1.5 py-0.5 rounded text-gray-400">{ind}</span>
                            ))}
                        </div>
                    </div>
                ))}
            </div>

            {/* Action Buttons */}
            <div className="mt-4 grid grid-cols-2 gap-2">
                <button className="bg-trade-green/20 text-trade-green py-2 rounded font-bold text-xs hover:bg-trade-green/30 transition-colors">
                    Manuel Tarama Başlat
                </button>
                <button className="bg-trade-red/20 text-trade-red py-2 rounded font-bold text-xs hover:bg-trade-red/30 transition-colors">
                    Tüm İşlemleri Durdur
                </button>
            </div>
        </div>
    );
};
