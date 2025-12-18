"use client";

import { useState, useEffect, useCallback } from "react";
import {
    TrendingUp, TrendingDown, Activity, DollarSign,
    Target, AlertTriangle, Calendar, BarChart3,
    ArrowUpRight, ArrowDownRight, Trophy, Skull,
    Percent, Clock, RefreshCw
} from "lucide-react";
import { useRealtime } from "@/hooks/useRealtime";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";


interface PerformanceMetrics {
    total_trades: number;
    winning_trades: number;
    losing_trades: number;
    win_rate: number;
    total_pnl: number;
    gross_profit: number;
    gross_loss: number;
    avg_pnl: number;
    avg_win: number;
    avg_loss: number;
    profit_factor: number;
    max_drawdown: number;
    max_drawdown_pct: number;
    current_drawdown_pct: number;
    sharpe_ratio: number;
    max_profit: number;
    max_loss: number;
    longest_win_streak: number;
    longest_lose_streak: number;
}

interface DailyData {
    date: string;
    total_trades: number;
    winning_trades: number;
    win_rate: number;
    pnl: number;
    equity: number;
    drawdown_pct: number;
}

interface DrawdownData {
    max_drawdown: number;
    max_drawdown_pct: number;
    current_drawdown: number;
    current_drawdown_pct: number;
    time_in_drawdown_pct: number;
}

export default function PerformanceDashboard() {
    const [metrics, setMetrics] = useState<PerformanceMetrics | null>(null);
    const [daily, setDaily] = useState<DailyData[]>([]);
    const [drawdown, setDrawdown] = useState<DrawdownData | null>(null);
    const [equityCurve, setEquityCurve] = useState<{ timestamp: string; equity: number }[]>([]);
    const [loading, setLoading] = useState(true);
    const [period, setPeriod] = useState<"daily" | "weekly" | "monthly">("daily");
    const { sendCommand } = useBackendWebSocket();

    const getToken = () => {
        if (typeof window !== "undefined") {
            return localStorage.getItem("token");
        }
        return null;
    };

    const fetchData = useCallback(async () => {
        const token = getToken();
        if (!token) return;

        try {
            // Refactored to WebSocket - consolidated or parallel calls
            const [metricsData, dailyData, drawdownData, equityData] = await Promise.all([
                sendCommand<PerformanceMetrics>("GET_PERFORMANCE_METRICS", {}),
                sendCommand<{ data: DailyData[] }>("GET_DAILY_PERFORMANCE", { days: 30 }),
                sendCommand<DrawdownData>("GET_DRAWDOWN_STATS", {}),
                sendCommand<{ data: { timestamp: string; equity: number }[] }>("GET_EQUITY_CURVE", {})
            ]);

            if (metricsData) setMetrics(metricsData);
            if (dailyData?.data) setDaily(dailyData.data);
            if (drawdownData) setDrawdown(drawdownData);
            if (equityData?.data) setEquityCurve(equityData.data);

        } catch (error) {
            console.error("Failed to fetch performance data:", error);
        } finally {
            setLoading(false);
        }
    }, [sendCommand]);

    // Real-time updates with WebSocket support
    useRealtime(fetchData, { listenToData: true });

    const formatCurrency = (value: number) => {
        const prefix = value >= 0 ? "+" : "";
        return `${prefix}$${Math.abs(value).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    };

    const formatPercent = (value: number) => {
        const prefix = value >= 0 ? "+" : "";
        return `${prefix}${value.toFixed(2)}%`;
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center h-96">
                <RefreshCw className="w-8 h-8 animate-spin text-binance-yellow" />
            </div>
        );
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <h1 className="text-2xl font-bold text-[var(--foreground)]">
                    📊 Performans Analizi
                </h1>
                <div className="flex gap-2">
                    {(["daily", "weekly", "monthly"] as const).map((p) => (
                        <button
                            key={p}
                            onClick={() => setPeriod(p)}
                            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${period === p
                                ? "bg-binance-yellow text-black"
                                : "bg-[var(--card-bg)] border border-[var(--card-border)] text-[var(--foreground)] hover:border-binance-yellow"
                                }`}
                        >
                            {p === "daily" ? "Günlük" : p === "weekly" ? "Haftalık" : "Aylık"}
                        </button>
                    ))}
                </div>
            </div>

            {/* Main Stats Grid */}
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
                {/* Win Rate */}
                <StatCard
                    icon={Target}
                    label="Win Rate"
                    value={`${metrics?.win_rate?.toFixed(1) || 0}%`}
                    color={metrics?.win_rate && metrics.win_rate >= 50 ? "green" : "red"}
                />

                {/* Total P&L */}
                <StatCard
                    icon={DollarSign}
                    label="Toplam K/Z"
                    value={formatCurrency(metrics?.total_pnl || 0)}
                    color={metrics?.total_pnl && metrics.total_pnl >= 0 ? "green" : "red"}
                />

                {/* Profit Factor */}
                <StatCard
                    icon={BarChart3}
                    label="Profit Factor"
                    value={metrics?.profit_factor?.toFixed(2) || "0.00"}
                    color={metrics?.profit_factor && metrics.profit_factor >= 1 ? "green" : "red"}
                />

                {/* Sharpe Ratio */}
                <StatCard
                    icon={Activity}
                    label="Sharpe Ratio"
                    value={metrics?.sharpe_ratio?.toFixed(2) || "0.00"}
                    color={metrics?.sharpe_ratio && metrics.sharpe_ratio >= 1 ? "green" : "yellow"}
                />

                {/* Max Drawdown */}
                <StatCard
                    icon={TrendingDown}
                    label="Max Drawdown"
                    value={`${drawdown?.max_drawdown_pct?.toFixed(2) || 0}%`}
                    color="red"
                />

                {/* Total Trades */}
                <StatCard
                    icon={Calendar}
                    label="Toplam İşlem"
                    value={metrics?.total_trades?.toString() || "0"}
                    color="yellow"
                />
            </div>

            {/* Detailed Stats */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Win/Loss Breakdown */}
                <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-6">
                    <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                        <Trophy className="w-5 h-5 text-binance-yellow" />
                        Kazanç/Kayıp Dağılımı
                    </h3>

                    <div className="space-y-4">
                        {/* Win/Loss Bar */}
                        <div className="h-4 bg-[#2B3139] rounded-full overflow-hidden flex">
                            <div
                                className="bg-binance-green h-full"
                                style={{ width: `${metrics?.win_rate || 0}%` }}
                            />
                            <div
                                className="bg-binance-red h-full"
                                style={{ width: `${100 - (metrics?.win_rate || 0)}%` }}
                            />
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            <div className="text-center p-4 bg-binance-green/10 rounded-lg border border-binance-green/30">
                                <div className="text-2xl font-bold text-binance-green">
                                    {metrics?.winning_trades || 0}
                                </div>
                                <div className="text-sm text-[var(--muted)]">Kazanan</div>
                            </div>
                            <div className="text-center p-4 bg-binance-red/10 rounded-lg border border-binance-red/30">
                                <div className="text-2xl font-bold text-binance-red">
                                    {metrics?.losing_trades || 0}
                                </div>
                                <div className="text-sm text-[var(--muted)]">Kaybeden</div>
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-4 pt-4 border-t border-[var(--card-border)]">
                            <div>
                                <div className="text-sm text-[var(--muted)]">Ort. Kazanç</div>
                                <div className="text-lg font-semibold text-binance-green">
                                    {formatCurrency(metrics?.avg_win || 0)}
                                </div>
                            </div>
                            <div>
                                <div className="text-sm text-[var(--muted)]">Ort. Kayıp</div>
                                <div className="text-lg font-semibold text-binance-red">
                                    {formatCurrency(metrics?.avg_loss || 0)}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Streaks & Extremes */}
                <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-6">
                    <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                        <Activity className="w-5 h-5 text-binance-yellow" />
                        Seriler & Ekstremler
                    </h3>

                    <div className="space-y-4">
                        <div className="grid grid-cols-2 gap-4">
                            <div className="p-4 bg-binance-green/10 rounded-lg border border-binance-green/30">
                                <div className="flex items-center gap-2 mb-1">
                                    <ArrowUpRight className="w-4 h-4 text-binance-green" />
                                    <span className="text-sm text-[var(--muted)]">En Uzun Kazanç Serisi</span>
                                </div>
                                <div className="text-2xl font-bold text-binance-green">
                                    {metrics?.longest_win_streak || 0}
                                </div>
                            </div>
                            <div className="p-4 bg-binance-red/10 rounded-lg border border-binance-red/30">
                                <div className="flex items-center gap-2 mb-1">
                                    <ArrowDownRight className="w-4 h-4 text-binance-red" />
                                    <span className="text-sm text-[var(--muted)]">En Uzun Kayıp Serisi</span>
                                </div>
                                <div className="text-2xl font-bold text-binance-red">
                                    {metrics?.longest_lose_streak || 0}
                                </div>
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-4 pt-4 border-t border-[var(--card-border)]">
                            <div className="p-4 bg-[#2B3139] rounded-lg">
                                <div className="flex items-center gap-2 mb-1">
                                    <Trophy className="w-4 h-4 text-binance-yellow" />
                                    <span className="text-sm text-[var(--muted)]">En İyi İşlem</span>
                                </div>
                                <div className="text-xl font-bold text-binance-green">
                                    {formatCurrency(metrics?.max_profit || 0)}
                                </div>
                            </div>
                            <div className="p-4 bg-[#2B3139] rounded-lg">
                                <div className="flex items-center gap-2 mb-1">
                                    <Skull className="w-4 h-4 text-binance-red" />
                                    <span className="text-sm text-[var(--muted)]">En Kötü İşlem</span>
                                </div>
                                <div className="text-xl font-bold text-binance-red">
                                    {formatCurrency(metrics?.max_loss || 0)}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Drawdown Analysis */}
            <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-6">
                <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                    <AlertTriangle className="w-5 h-5 text-binance-red" />
                    Drawdown Analizi
                </h3>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="p-4 bg-[#2B3139] rounded-lg text-center">
                        <div className="text-sm text-[var(--muted)] mb-1">Max Drawdown</div>
                        <div className="text-2xl font-bold text-binance-red">
                            {drawdown?.max_drawdown_pct?.toFixed(2) || 0}%
                        </div>
                        <div className="text-xs text-[var(--muted)]">
                            ${Math.abs(drawdown?.max_drawdown || 0).toFixed(2)}
                        </div>
                    </div>
                    <div className="p-4 bg-[#2B3139] rounded-lg text-center">
                        <div className="text-sm text-[var(--muted)] mb-1">Mevcut Drawdown</div>
                        <div className={`text-2xl font-bold ${(drawdown?.current_drawdown_pct || 0) > 5 ? "text-binance-red" : "text-binance-yellow"}`}>
                            {drawdown?.current_drawdown_pct?.toFixed(2) || 0}%
                        </div>
                        <div className="text-xs text-[var(--muted)]">
                            ${Math.abs(drawdown?.current_drawdown || 0).toFixed(2)}
                        </div>
                    </div>
                    <div className="p-4 bg-[#2B3139] rounded-lg text-center">
                        <div className="text-sm text-[var(--muted)] mb-1">Drawdown Süresi</div>
                        <div className="text-2xl font-bold text-[var(--foreground)]">
                            {drawdown?.time_in_drawdown_pct?.toFixed(1) || 0}%
                        </div>
                        <div className="text-xs text-[var(--muted)]">Zamanın</div>
                    </div>
                    <div className="p-4 bg-[#2B3139] rounded-lg text-center">
                        <div className="text-sm text-[var(--muted)] mb-1">Risk Durumu</div>
                        <div className={`text-xl font-bold ${(drawdown?.current_drawdown_pct || 0) > 10 ? "text-binance-red" :
                            (drawdown?.current_drawdown_pct || 0) > 5 ? "text-binance-yellow" :
                                "text-binance-green"
                            }`}>
                            {(drawdown?.current_drawdown_pct || 0) > 10 ? "⚠️ Yüksek" :
                                (drawdown?.current_drawdown_pct || 0) > 5 ? "⚡ Orta" :
                                    "✅ Düşük"}
                        </div>
                    </div>
                </div>
            </div>

            {/* Daily Performance Table */}
            <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-6">
                <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                    <Calendar className="w-5 h-5 text-binance-yellow" />
                    Günlük Performans (Son 30 Gün)
                </h3>

                <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                        <thead>
                            <tr className="border-b border-[var(--card-border)]">
                                <th className="py-3 px-4 text-left text-[var(--muted)]">Tarih</th>
                                <th className="py-3 px-4 text-center text-[var(--muted)]">İşlem</th>
                                <th className="py-3 px-4 text-center text-[var(--muted)]">Win Rate</th>
                                <th className="py-3 px-4 text-right text-[var(--muted)]">K/Z</th>
                                <th className="py-3 px-4 text-right text-[var(--muted)]">Sermaye</th>
                                <th className="py-3 px-4 text-right text-[var(--muted)]">Drawdown</th>
                            </tr>
                        </thead>
                        <tbody>
                            {daily.slice(0, 10).map((d) => (
                                <tr key={d.date} className="border-b border-[var(--card-border)]/50 hover:bg-[#2B3139]/50">
                                    <td className="py-3 px-4 font-medium">{d.date}</td>
                                    <td className="py-3 px-4 text-center">{d.total_trades}</td>
                                    <td className="py-3 px-4 text-center">
                                        <span className={d.win_rate >= 50 ? "text-binance-green" : "text-binance-red"}>
                                            {d.win_rate.toFixed(1)}%
                                        </span>
                                    </td>
                                    <td className={`py-3 px-4 text-right font-medium ${d.pnl >= 0 ? "text-binance-green" : "text-binance-red"}`}>
                                        {formatCurrency(d.pnl)}
                                    </td>
                                    <td className="py-3 px-4 text-right">
                                        ${d.equity.toLocaleString("en-US", { minimumFractionDigits: 2 })}
                                    </td>
                                    <td className={`py-3 px-4 text-right ${d.drawdown_pct > 5 ? "text-binance-red" : "text-[var(--muted)]"}`}>
                                        {d.drawdown_pct.toFixed(2)}%
                                    </td>
                                </tr>
                            ))}
                            {daily.length === 0 && (
                                <tr>
                                    <td colSpan={6} className="py-8 text-center text-[var(--muted)]">
                                        Henüz veri yok
                                    </td>
                                </tr>
                            )}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}

// Stat Card Component
function StatCard({
    icon: Icon,
    label,
    value,
    color
}: {
    icon: any;
    label: string;
    value: string;
    color: "green" | "red" | "yellow"
}) {
    const colorClasses = {
        green: "text-binance-green",
        red: "text-binance-red",
        yellow: "text-binance-yellow"
    };

    return (
        <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-4">
            <div className="flex items-center gap-2 mb-2">
                <Icon className={`w-4 h-4 ${colorClasses[color]}`} />
                <span className="text-xs text-[var(--muted)]">{label}</span>
            </div>
            <div className={`text-xl font-bold ${colorClasses[color]}`}>
                {value}
            </div>
        </div>
    );
}
