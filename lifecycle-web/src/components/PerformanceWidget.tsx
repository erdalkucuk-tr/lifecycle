"use client";

import { useState, useEffect } from "react";
import { useStore } from "@/store/useStore";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    TrendingUp, TrendingDown, Activity, DollarSign,
    Target, AlertTriangle, RefreshCw, Calendar
} from "lucide-react";

interface PerformanceStats {
    total_trades: number;
    winning_trades: number;
    losing_trades: number;
    win_rate: number;
    total_pnl: number;
    avg_pnl: number;
    max_profit: number;
    max_loss: number;
    total_volume: number;
}

interface PerformanceWidgetProps {
    className?: string;
}


export default function PerformanceWidget({ className = "" }: PerformanceWidgetProps) {
    const { tradeHistory } = useStore();
    const { sendCommand } = useBackendWebSocket();
    const [stats, setStats] = useState<PerformanceStats | null>(null);
    const [loading, setLoading] = useState(true);
    const [days, setDays] = useState(30);
    const [error, setError] = useState<string | null>(null);

    const fetchPerformance = async () => {
        setLoading(true);
        setError(null);

        try {
            // Refactored to WebSocket
            const data = await sendCommand<PerformanceStats>("GET_TIMESCALE_PERFORMANCE", { days });

            if (data) {
                setStats(data);
            }
        } catch (e: any) {
            setError(e.message || "Performans verileri alınamadı");
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchPerformance();
    }, [days, tradeHistory, sendCommand]);

    const formatCurrency = (value: number) => {
        return new Intl.NumberFormat('tr-TR', {
            style: 'currency',
            currency: 'USD',
            minimumFractionDigits: 2
        }).format(value);
    };

    const formatPercent = (value: number) => {
        return `${value >= 0 ? '+' : ''}${value.toFixed(2)}%`;
    };

    return (
        <div className={`bg-binance-gray/50 rounded-xl p-4 border border-binance-gray ${className}`}>
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm text-gray-400 font-medium flex items-center">
                    <Activity size={14} className="mr-2 text-binance-yellow" />
                    Trading Performansı
                </h2>
                <div className="flex items-center space-x-2">
                    <select
                        value={days}
                        onChange={(e) => setDays(Number(e.target.value))}
                        className="bg-binance-black border border-binance-gray rounded px-2 py-1 text-xs text-gray-300 focus:border-binance-yellow focus:outline-none"
                    >
                        <option value={7}>7 Gün</option>
                        <option value={30}>30 Gün</option>
                        <option value={90}>90 Gün</option>
                    </select>
                    <button
                        onClick={fetchPerformance}
                        disabled={loading}
                        className="p-1.5 hover:bg-binance-gray rounded transition-colors"
                    >
                        <RefreshCw size={12} className={`text-gray-400 ${loading ? 'animate-spin' : ''}`} />
                    </button>
                </div>
            </div>

            {/* Loading State */}
            {loading && !stats && (
                <div className="flex items-center justify-center py-8">
                    <RefreshCw size={24} className="animate-spin text-binance-yellow" />
                </div>
            )}

            {/* Error State */}
            {error && (
                <div className="text-xs text-trade-red bg-trade-red/10 p-3 rounded-lg">
                    <AlertTriangle size={14} className="inline mr-1" />
                    {error}
                </div>
            )}

            {/* Stats Display */}
            {stats && (
                <div className="space-y-4">
                    {/* Main P/L Card */}
                    <div className={`p-4 rounded-lg ${(stats?.total_pnl || 0) >= 0
                        ? 'bg-trade-green/10 border border-trade-green/20'
                        : 'bg-trade-red/10 border border-trade-red/20'
                        }`}>
                        <div className="flex items-center justify-between mb-2">
                            <span className="text-xs text-gray-400 flex items-center">
                                <DollarSign size={12} className="mr-1" />
                                Toplam P/L
                            </span>
                            {(stats?.total_pnl || 0) >= 0 ? (
                                <TrendingUp size={16} className="text-trade-green" />
                            ) : (
                                <TrendingDown size={16} className="text-trade-red" />
                            )}
                        </div>
                        <p className={`text-2xl font-bold ${(stats?.total_pnl || 0) >= 0 ? 'text-trade-green' : 'text-trade-red'
                            }`}>
                            {formatCurrency(stats?.total_pnl || 0)}
                        </p>
                    </div>

                    {/* Stats Grid */}
                    <div className="grid grid-cols-2 gap-3">
                        {/* Total Trades */}
                        <div className="bg-binance-black/50 p-3 rounded-lg">
                            <div className="flex items-center text-xs text-gray-500 mb-1">
                                <Activity size={10} className="mr-1" />
                                Toplam İşlem
                            </div>
                            <p className="text-lg font-bold text-white">{stats?.total_trades || 0}</p>
                        </div>

                        {/* Win Rate */}
                        <div className="bg-binance-black/50 p-3 rounded-lg">
                            <div className="flex items-center text-xs text-gray-500 mb-1">
                                <Target size={10} className="mr-1" />
                                Kazanma Oranı
                            </div>
                            <p className={`text-lg font-bold ${(stats?.win_rate || 0) >= 50 ? 'text-trade-green' : 'text-trade-red'
                                }`}>
                                {(stats?.win_rate || 0).toFixed(1)}%
                            </p>
                        </div>

                        {/* Winning Trades */}
                        <div className="bg-binance-black/50 p-3 rounded-lg">
                            <div className="text-xs text-gray-500 mb-1">Kazanan</div>
                            <p className="text-lg font-bold text-trade-green">{stats?.winning_trades || 0}</p>
                        </div>

                        {/* Losing Trades */}
                        <div className="bg-binance-black/50 p-3 rounded-lg">
                            <div className="text-xs text-gray-500 mb-1">Kaybeden</div>
                            <p className="text-lg font-bold text-trade-red">{stats?.losing_trades || 0}</p>
                        </div>

                        {/* Max Profit */}
                        <div className="bg-binance-black/50 p-3 rounded-lg">
                            <div className="text-xs text-gray-500 mb-1">En İyi İşlem</div>
                            <p className="text-sm font-mono text-trade-green">
                                {formatCurrency(stats?.max_profit || 0)}
                            </p>
                        </div>

                        {/* Max Loss */}
                        <div className="bg-binance-black/50 p-3 rounded-lg">
                            <div className="text-xs text-gray-500 mb-1">En Kötü İşlem</div>
                            <p className="text-sm font-mono text-trade-red">
                                {formatCurrency(stats?.max_loss || 0)}
                            </p>
                        </div>
                    </div>

                    {/* Volume */}
                    <div className="bg-binance-black/50 p-3 rounded-lg">
                        <div className="flex items-center justify-between">
                            <span className="text-xs text-gray-500">Toplam Hacim</span>
                            <span className="text-sm font-mono text-gray-300">
                                {formatCurrency(stats?.total_volume || 0)}
                            </span>
                        </div>
                    </div>

                    {/* Average P/L */}
                    <div className="flex items-center justify-between text-xs pt-2 border-t border-binance-gray/50">
                        <span className="text-gray-500">Ortalama P/L</span>
                        <span className={`font-mono ${(stats?.avg_pnl || 0) >= 0 ? 'text-trade-green' : 'text-trade-red'
                            }`}>
                            {formatCurrency(stats?.avg_pnl || 0)} / işlem
                        </span>
                    </div>
                </div>
            )}

            {/* Empty State */}
            {!loading && !error && stats?.total_trades === 0 && (
                <div className="text-center py-8 text-gray-500">
                    <Calendar size={32} className="mx-auto mb-2 opacity-50" />
                    <p className="text-xs">Son {days} günde işlem yok</p>
                </div>
            )}
        </div>
    );
}
