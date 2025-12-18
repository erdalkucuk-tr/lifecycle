"use client";

import { useState, useEffect, useCallback } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useRouter } from "next/navigation";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { useStore } from "@/store/useStore";
import {
    TrendingUp, TrendingDown, Calendar, DollarSign,
    BarChart3, Target, AlertTriangle, ArrowLeft,
    Loader2, Download, RefreshCw, Bot
} from "lucide-react";
import { PnlChartComponent } from "@/components/PnlChartComponent";

interface Trade {
    trade_id: string;
    symbol: string;
    side: string;
    quantity: number;
    entry_price: number;
    exit_price: number;
    pnl: number;
    pnl_pct: number;
    opened_at: string;
    closed_at: string;
}

interface PerformanceStats {
    total_trades: number;
    winning_trades: number;
    losing_trades: number;
    win_rate: number;
    total_pnl: number;
    avg_win: number;
    avg_loss: number;
    profit_factor: number;
    best_trade: { symbol: string; pnl: number; pnl_pct: number } | null;
    worst_trade: { symbol: string; pnl: number; pnl_pct: number } | null;
}

interface Portfolio {
    balance: number;
    equity: number;
    unrealized_pnl: number;
    initial_balance: number;
    total_return: number;
    total_return_pct: number;
    open_positions: number;
    total_trades: number;
}

export default function ReportsPage() {
    const { isAuthenticated, isLoading, token } = useAuth();
    const router = useRouter();
    const { sendCommand, connected } = useBackendWebSocket();
    const { botRunning } = useStore();
    const [loading, setLoading] = useState(true);
    const [period, setPeriod] = useState<"today" | "week" | "month" | "all">("week");
    const [trades, setTrades] = useState<Trade[]>([]);
    const [stats, setStats] = useState<PerformanceStats | null>(null);
    const [portfolio, setPortfolio] = useState<Portfolio | null>(null);
    const [chartData, setChartData] = useState<any[]>([]);

    useEffect(() => {
        if (!isLoading && !isAuthenticated) router.push("/login");
    }, [isLoading, isAuthenticated, router]);

    const fetchData = useCallback(async () => {
        if (!connected) return;
        setLoading(true);
        try {
            // Fetch all data via WebSocket commands
            const [tradesResult, statsResult, portfolioResult, chartResult] = await Promise.all([
                sendCommand("GET_PAPER_TRADES", { limit: 100 }),
                sendCommand("GET_PAPER_STATS", {}),
                sendCommand("GET_PAPER_PORTFOLIO", {}),
                sendCommand("GET_PAPER_CHART", { days: 30 })
            ]);

            if (tradesResult.success) {
                setTrades(tradesResult.data?.trades || []);
            }
            if (statsResult.success) {
                setStats(statsResult.data);
            }
            if (portfolioResult.success) {
                setPortfolio(portfolioResult.data);
            }
            if (chartResult.success) {
                setChartData(chartResult.data || []);
            }
        } catch (e) {
            console.error("Reports fetch error:", e);
        } finally {
            setLoading(false);
        }
    }, [sendCommand, connected]);

    // Fetch on connect
    useEffect(() => {
        fetchData();
    }, [fetchData]);

    if (isLoading || loading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <Loader2 className="w-12 h-12 text-binance-yellow animate-spin" />
            </div>
        );
    }

    // Bot not running - show warning
    if (!botRunning) {
        return (
            <div className="min-h-screen bg-binance-black text-white p-6">
                <div className="flex items-center gap-4 mb-8">
                    <button onClick={() => router.push("/dashboard")} className="p-2 hover:bg-binance-gray rounded-lg">
                        <ArrowLeft size={20} />
                    </button>
                    <div>
                        <h1 className="text-2xl font-bold">Kar/Zarar Raporu</h1>
                        <p className="text-gray-400 text-sm">Paper Trading Performans Analizi</p>
                    </div>
                </div>
                <div className="flex flex-col items-center justify-center min-h-[400px] bg-binance-gray/30 border border-binance-gray rounded-xl p-8">
                    <div className="w-20 h-20 rounded-full bg-orange-500/10 flex items-center justify-center mb-6">
                        <AlertTriangle size={40} className="text-orange-500" />
                    </div>
                    <h2 className="text-2xl font-bold mb-2">Bot Başlatılmalı</h2>
                    <p className="text-gray-400 text-center max-w-md mb-6">
                        Kar/Zarar raporlarını görüntüleyebilmek için önce trading botunu başlatmanız gerekmektedir.
                    </p>
                    <button
                        onClick={() => router.push("/dashboard")}
                        className="flex items-center gap-2 px-6 py-3 bg-binance-yellow hover:bg-binance-yellow/90 text-black font-bold rounded-lg transition-all"
                    >
                        <Bot size={18} />
                        Dashboard'a Git ve Botu Başlat
                    </button>
                </div>
            </div>
        );
    }

    const filteredTrades = trades.filter(t => {
        const date = new Date(t.closed_at);
        const now = new Date();
        switch (period) {
            case "today":
                return date.toDateString() === now.toDateString();
            case "week":
                const weekAgo = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
                return date >= weekAgo;
            case "month":
                const monthAgo = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
                return date >= monthAgo;
            default:
                return true;
        }
    });

    const periodPnl = filteredTrades.reduce((sum, t) => sum + t.pnl, 0);

    return (
        <div className="min-h-screen bg-binance-black text-white p-6">
            {/* Header */}
            <div className="flex items-center justify-between mb-8">
                <div className="flex items-center gap-4">
                    <button onClick={() => router.push("/dashboard")} className="p-2 hover:bg-binance-gray rounded-lg">
                        <ArrowLeft size={20} />
                    </button>
                    <div>
                        <h1 className="text-2xl font-bold">Kar/Zarar Raporu</h1>
                        <p className="text-gray-400 text-sm">Paper Trading Performans Analizi</p>
                    </div>
                </div>
                <div className="flex items-center gap-3">
                    <button onClick={fetchData} className="p-2 bg-binance-gray hover:bg-binance-gray/80 rounded-lg">
                        <RefreshCw size={18} />
                    </button>
                    <button className="flex items-center gap-2 bg-binance-yellow text-black px-4 py-2 rounded-lg font-bold hover:bg-binance-yellow/80">
                        <Download size={18} />
                        CSV İndir
                    </button>
                </div>
            </div>

            {/* Period Selector */}
            <div className="flex gap-2 mb-6">
                {["today", "week", "month", "all"].map(p => (
                    <button key={p} onClick={() => setPeriod(p as any)}
                        className={`px-4 py-2 rounded-lg font-medium transition ${period === p ? 'bg-binance-yellow text-black' : 'bg-binance-gray text-gray-300 hover:bg-binance-gray/80'}`}>
                        {p === "today" ? "Bugün" : p === "week" ? "Bu Hafta" : p === "month" ? "Bu Ay" : "Tümü"}
                    </button>
                ))}
            </div>

            {/* Summary Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
                {/* Portfolio Value */}
                <div className="bg-gradient-to-br from-binance-gray to-binance-black border border-binance-gray rounded-xl p-5">
                    <div className="flex justify-between items-start mb-3">
                        <span className="text-gray-400 text-sm">Portföy Değeri</span>
                        <DollarSign size={20} className="text-binance-yellow" />
                    </div>
                    <p className="text-2xl font-bold">${portfolio?.equity?.toLocaleString() || '---'}</p>
                    <p className={`text-sm mt-1 ${(portfolio?.total_return_pct || 0) >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>
                        {(portfolio?.total_return_pct || 0) >= 0 ? '+' : ''}{portfolio?.total_return_pct?.toFixed(2) || '0.00'}%
                    </p>
                </div>

                {/* Period PnL */}
                <div className="bg-gradient-to-br from-binance-gray to-binance-black border border-binance-gray rounded-xl p-5">
                    <div className="flex justify-between items-start mb-3">
                        <span className="text-gray-400 text-sm">Dönem K/Z</span>
                        {periodPnl >= 0 ? <TrendingUp size={20} className="text-trade-green" /> : <TrendingDown size={20} className="text-trade-red" />}
                    </div>
                    <p className={`text-2xl font-bold ${periodPnl >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>
                        {periodPnl >= 0 ? '+' : ''}${periodPnl.toFixed(2)}
                    </p>
                    <p className="text-gray-400 text-sm mt-1">{filteredTrades.length} işlem</p>
                </div>

                {/* Win Rate */}
                <div className="bg-gradient-to-br from-binance-gray to-binance-black border border-binance-gray rounded-xl p-5">
                    <div className="flex justify-between items-start mb-3">
                        <span className="text-gray-400 text-sm">Kazanma Oranı</span>
                        <Target size={20} className="text-purple-400" />
                    </div>
                    <p className="text-2xl font-bold">{stats?.win_rate?.toFixed(1) || '0.0'}%</p>
                    <p className="text-gray-400 text-sm mt-1">{stats?.winning_trades || 0}W / {stats?.losing_trades || 0}L</p>
                </div>

                {/* Profit Factor */}
                <div className="bg-gradient-to-br from-binance-gray to-binance-black border border-binance-gray rounded-xl p-5">
                    <div className="flex justify-between items-start mb-3">
                        <span className="text-gray-400 text-sm">Profit Factor</span>
                        <BarChart3 size={20} className="text-blue-400" />
                    </div>
                    <p className="text-2xl font-bold">{stats?.profit_factor?.toFixed(2) || '0.00'}</p>
                    <p className="text-gray-400 text-sm mt-1">Avg Win: ${stats?.avg_win?.toFixed(2) || '0'}</p>
                </div>
            </div>

            {/* Best & Worst Trades */}
            {stats?.best_trade && stats?.worst_trade && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-8">
                    <div className="bg-trade-green/10 border border-trade-green/30 rounded-xl p-5">
                        <div className="flex items-center gap-2 mb-2">
                            <TrendingUp className="text-trade-green" />
                            <span className="font-bold text-trade-green">En İyi İşlem</span>
                        </div>
                        <p className="text-lg font-bold">{stats.best_trade.symbol}</p>
                        <p className="text-trade-green font-mono">+${stats.best_trade.pnl.toFixed(2)} ({stats.best_trade.pnl_pct.toFixed(2)}%)</p>
                    </div>
                    <div className="bg-trade-red/10 border border-trade-red/30 rounded-xl p-5">
                        <div className="flex items-center gap-2 mb-2">
                            <TrendingDown className="text-trade-red" />
                            <span className="font-bold text-trade-red">En Kötü İşlem</span>
                        </div>
                        <p className="text-lg font-bold">{stats.worst_trade.symbol}</p>
                        <p className="text-trade-red font-mono">${stats.worst_trade.pnl.toFixed(2)} ({stats.worst_trade.pnl_pct.toFixed(2)}%)</p>
                    </div>
                </div>
            )}

            {/* PnL Chart */}
            <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-5 mb-8">
                <div className="flex items-center gap-2 mb-4">
                    <TrendingUp size={20} className="text-binance-yellow" />
                    <h2 className="font-bold">Kümülatif K/Z Grafiği (Son 30 Gün)</h2>
                </div>
                <div className="h-[300px] w-full">
                    {chartData.length > 0 ? (
                        <PnlChartComponent data={chartData} height={300} />
                    ) : (
                        <div className="flex items-center justify-center h-full text-gray-500">
                            Grafik verisi yok
                        </div>
                    )}
                </div>
            </div>

            {/* Trade History Table */}
            <div className="bg-binance-gray/30 border border-binance-gray rounded-xl overflow-hidden">
                <div className="p-4 border-b border-binance-gray flex justify-between items-center">
                    <h2 className="font-bold">İşlem Geçmişi</h2>
                    <span className="text-sm text-gray-400">{filteredTrades.length} işlem</span>
                </div>
                <div className="overflow-x-auto">
                    <table className="w-full">
                        <thead className="bg-binance-gray/50">
                            <tr className="text-left text-sm text-gray-400">
                                <th className="p-4">Tarih</th>
                                <th className="p-4">Sembol</th>
                                <th className="p-4">Yön</th>
                                <th className="p-4">Miktar</th>
                                <th className="p-4">Giriş</th>
                                <th className="p-4">Çıkış</th>
                                <th className="p-4">K/Z</th>
                                <th className="p-4">%</th>
                            </tr>
                        </thead>
                        <tbody>
                            {filteredTrades.length === 0 ? (
                                <tr>
                                    <td colSpan={8} className="p-8 text-center text-gray-500">
                                        Bu dönemde işlem bulunamadı
                                    </td>
                                </tr>
                            ) : (
                                filteredTrades.map(trade => (
                                    <tr key={trade.trade_id} className="border-t border-binance-gray/30 hover:bg-binance-gray/20">
                                        <td className="p-4 text-sm">{new Date(trade.closed_at).toLocaleString('tr-TR')}</td>
                                        <td className="p-4 font-bold">{trade.symbol}</td>
                                        <td className="p-4">
                                            <span className={`px-2 py-1 rounded text-xs font-bold ${trade.side === 'BUY' ? 'bg-trade-green/20 text-trade-green' : 'bg-trade-red/20 text-trade-red'}`}>
                                                {trade.side}
                                            </span>
                                        </td>
                                        <td className="p-4 font-mono">{trade.quantity}</td>
                                        <td className="p-4 font-mono">${trade.entry_price.toLocaleString()}</td>
                                        <td className="p-4 font-mono">${trade.exit_price.toLocaleString()}</td>
                                        <td className={`p-4 font-mono font-bold ${trade.pnl >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>
                                            {trade.pnl >= 0 ? '+' : ''}${trade.pnl.toFixed(2)}
                                        </td>
                                        <td className={`p-4 font-mono ${trade.pnl_pct >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>
                                            {trade.pnl_pct >= 0 ? '+' : ''}{trade.pnl_pct.toFixed(2)}%
                                        </td>
                                    </tr>
                                ))
                            )}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}
