"use client";

import { useState } from "react";
import { Activity, TrendingUp, TrendingDown, BarChart3, Loader2, RefreshCw } from "lucide-react";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

interface BacktestResult {
    symbol: string;
    timeframe: string;
    days: number;
    initial_capital: number;
    final_capital: number;
    total_return_pct: number;
    total_trades: number;
    winning_trades: number;
    losing_trades: number;
    win_rate: number;
    max_drawdown: number;
    sharpe_ratio: number;
}

interface BacktestWidgetProps {
    className?: string;
}


const SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"];
const TIMEFRAMES = [
    { value: "1h", label: "1 Saat" },
    { value: "4h", label: "4 Saat" },
    { value: "1d", label: "1 Gün" },
];

export default function BacktestWidget({ className = "" }: BacktestWidgetProps) {
    const [selectedSymbol, setSelectedSymbol] = useState("BTCUSDT");
    const [selectedTimeframe, setSelectedTimeframe] = useState("1h");
    const [days, setDays] = useState(30);
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<BacktestResult | null>(null);
    const [error, setError] = useState<string | null>(null);
    const { sendCommand } = useBackendWebSocket();

    const runBacktest = async () => {
        setLoading(true);
        setError(null);

        try {
            // Refactored to WebSocket
            const data = await sendCommand<BacktestResult>("RUN_BACKTEST", {
                symbol: selectedSymbol,
                timeframe: selectedTimeframe,
                days: days
            });
            setResult(data);
        } catch (e: any) {
            setError(e.message || "Backtest failed");
            setResult(null);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className={`bg-binance-gray/50 rounded-xl p-4 border border-binance-gray ${className}`}>
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm text-gray-400 font-medium flex items-center">
                    <BarChart3 size={14} className="mr-2 text-binance-yellow" />
                    Backtest Simülasyonu
                </h2>
            </div>

            {/* Controls */}
            <div className="grid grid-cols-3 gap-2 mb-4">
                <select
                    value={selectedSymbol}
                    onChange={(e) => setSelectedSymbol(e.target.value)}
                    className="bg-binance-black border border-binance-gray rounded-lg px-2 py-1.5 text-xs text-white focus:border-binance-yellow focus:outline-none"
                >
                    {SYMBOLS.map((s) => (
                        <option key={s} value={s}>{s.replace("USDT", "")}</option>
                    ))}
                </select>

                <select
                    value={selectedTimeframe}
                    onChange={(e) => setSelectedTimeframe(e.target.value)}
                    className="bg-binance-black border border-binance-gray rounded-lg px-2 py-1.5 text-xs text-white focus:border-binance-yellow focus:outline-none"
                >
                    {TIMEFRAMES.map((tf) => (
                        <option key={tf.value} value={tf.value}>{tf.label}</option>
                    ))}
                </select>

                <select
                    value={days}
                    onChange={(e) => setDays(Number(e.target.value))}
                    className="bg-binance-black border border-binance-gray rounded-lg px-2 py-1.5 text-xs text-white focus:border-binance-yellow focus:outline-none"
                >
                    <option value={7}>7 Gün</option>
                    <option value={14}>14 Gün</option>
                    <option value={30}>30 Gün</option>
                    <option value={60}>60 Gün</option>
                    <option value={90}>90 Gün</option>
                </select>
            </div>

            {/* Run Button */}
            <button
                onClick={runBacktest}
                disabled={loading}
                className="w-full bg-binance-yellow hover:bg-binance-yellow/90 text-black font-semibold py-2 rounded-lg transition-all disabled:opacity-50 flex items-center justify-center space-x-2 mb-4"
            >
                {loading ? (
                    <>
                        <Loader2 size={16} className="animate-spin" />
                        <span>Çalışıyor...</span>
                    </>
                ) : (
                    <>
                        <RefreshCw size={16} />
                        <span>Backtest Başlat</span>
                    </>
                )}
            </button>

            {/* Error */}
            {error && (
                <div className="text-xs text-trade-red bg-trade-red/10 p-2 rounded-lg mb-4">
                    {error}
                </div>
            )}

            {/* Results */}
            {result && (
                <div className="space-y-3">
                    {/* P/L Card */}
                    <div className={`p-3 rounded-lg ${result.total_return_pct >= 0 ? 'bg-trade-green/10 border border-trade-green/30' : 'bg-trade-red/10 border border-trade-red/30'}`}>
                        <div className="flex items-center justify-between">
                            <span className="text-xs text-gray-400">Toplam Getiri</span>
                            {result.total_return_pct >= 0 ? (
                                <TrendingUp size={16} className="text-trade-green" />
                            ) : (
                                <TrendingDown size={16} className="text-trade-red" />
                            )}
                        </div>
                        <p className={`text-2xl font-bold ${result.total_return_pct >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>
                            {result.total_return_pct >= 0 ? '+' : ''}{result.total_return_pct.toFixed(2)}%
                        </p>
                        <p className="text-xs text-gray-500">
                            ${result.initial_capital.toLocaleString()} → ${result.final_capital.toLocaleString()}
                        </p>
                    </div>

                    {/* Stats Grid */}
                    <div className="grid grid-cols-2 gap-2">
                        <div className="bg-binance-black/50 p-2 rounded-lg">
                            <p className="text-[10px] text-gray-500 uppercase">İşlem Sayısı</p>
                            <p className="text-sm font-mono text-white">{result.total_trades}</p>
                        </div>
                        <div className="bg-binance-black/50 p-2 rounded-lg">
                            <p className="text-[10px] text-gray-500 uppercase">Kazanma Oranı</p>
                            <p className={`text-sm font-mono ${result.win_rate >= 50 ? 'text-trade-green' : 'text-trade-red'}`}>
                                {result.win_rate.toFixed(1)}%
                            </p>
                        </div>
                        <div className="bg-binance-black/50 p-2 rounded-lg">
                            <p className="text-[10px] text-gray-500 uppercase">Max Drawdown</p>
                            <p className="text-sm font-mono text-trade-red">-{result.max_drawdown.toFixed(2)}%</p>
                        </div>
                        <div className="bg-binance-black/50 p-2 rounded-lg">
                            <p className="text-[10px] text-gray-500 uppercase">Sharpe Ratio</p>
                            <p className={`text-sm font-mono ${result.sharpe_ratio >= 1 ? 'text-trade-green' : 'text-gray-300'}`}>
                                {result.sharpe_ratio.toFixed(2)}
                            </p>
                        </div>
                    </div>

                    {/* Trade Distribution */}
                    <div className="flex items-center space-x-2 text-xs">
                        <span className="text-gray-500">Dağılım:</span>
                        <span className="text-trade-green">{result.winning_trades} kazanan</span>
                        <span className="text-gray-500">/</span>
                        <span className="text-trade-red">{result.losing_trades} kaybeden</span>
                    </div>
                </div>
            )}

            {/* Empty State */}
            {!result && !loading && !error && (
                <div className="text-center py-6 text-gray-500">
                    <Activity size={32} className="mx-auto mb-2 opacity-50" />
                    <p className="text-xs">Strateji performansını test etmek için backtest başlatın</p>
                </div>
            )}
        </div>
    );
}
