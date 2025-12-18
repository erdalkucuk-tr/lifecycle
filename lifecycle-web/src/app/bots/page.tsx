"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    Bot, ChevronLeft, Play, Pause, Trash2, Settings, RefreshCw,
    TrendingUp, TrendingDown, DollarSign, Clock, AlertTriangle,
    Grid3X3, ArrowDownUp, Sparkles, Plus
} from "lucide-react";

interface ActiveBot {
    id: string;
    type: "GRID" | "DCA" | "AUTO_INVEST";
    symbol: string;
    status: "RUNNING" | "PAUSED" | "STOPPED";
    profit_usdt: number;
    profit_pct: number;
    created_at: string;
    last_trade?: string;
    config: Record<string, any>;
}

// Mock data for demo
const MOCK_BOTS: ActiveBot[] = [
    {
        id: "grid-btc-001",
        type: "GRID",
        symbol: "BTCUSDT",
        status: "RUNNING",
        profit_usdt: 127.45,
        profit_pct: 2.34,
        created_at: "2024-12-10T10:30:00Z",
        last_trade: "2024-12-12T21:45:00Z",
        config: { lower: 88000, upper: 105000, grids: 30 }
    },
    {
        id: "dca-eth-002",
        type: "DCA",
        symbol: "ETHUSDT",
        status: "RUNNING",
        profit_usdt: 45.20,
        profit_pct: 1.12,
        created_at: "2024-12-08T14:00:00Z",
        last_trade: "2024-12-12T19:30:00Z",
        config: { base_order: 100, safety_orders: 5 }
    },
    {
        id: "grid-sol-003",
        type: "GRID",
        symbol: "SOLUSDT",
        status: "PAUSED",
        profit_usdt: -12.30,
        profit_pct: -0.45,
        created_at: "2024-12-11T08:00:00Z",
        config: { lower: 180, upper: 250, grids: 20 }
    }
];

export default function BotsPage() {
    const router = useRouter();
    const { user, token, isAuthenticated, isLoading } = useAuth();
    const { sendCommand, connected } = useBackendWebSocket();

    const [bots, setBots] = useState<ActiveBot[]>([]);
    const [loading, setLoading] = useState(true);
    const [actionLoading, setActionLoading] = useState<string | null>(null);
    const [filter, setFilter] = useState<"all" | "RUNNING" | "PAUSED">("all");

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [isAuthenticated, isLoading, router]);

    const fetchBots = useCallback(async () => {
        if (!connected) return;
        try {
            const result = await sendCommand("GET_BOTS", {});
            if (result.success && result.data) {
                setBots(result.data);
            } else {
                // Fallback to mock data
                setBots(MOCK_BOTS);
            }
        } catch (e) {
            setBots(MOCK_BOTS);
        } finally {
            setLoading(false);
        }
    }, [sendCommand, connected]);

    // Fetch on connect
    useEffect(() => {
        fetchBots();
    }, [fetchBots]);

    const handlePauseBot = async (botId: string) => {
        setActionLoading(botId);
        await new Promise(r => setTimeout(r, 1000));
        setBots(bots.map(b => b.id === botId ? { ...b, status: b.status === "RUNNING" ? "PAUSED" : "RUNNING" } : b));
        setActionLoading(null);
    };

    const handleDeleteBot = async (botId: string) => {
        if (!confirm("Bu botu silmek istediğinize emin misiniz?")) return;
        setActionLoading(botId);
        await new Promise(r => setTimeout(r, 1000));
        setBots(bots.filter(b => b.id !== botId));
        setActionLoading(null);
    };

    const filteredBots = filter === "all" ? bots : bots.filter(b => b.status === filter);

    const totalProfit = bots.reduce((sum, b) => sum + b.profit_usdt, 0);
    const runningCount = bots.filter(b => b.status === "RUNNING").length;

    if (isLoading || loading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <Bot size={48} className="text-binance-yellow animate-pulse" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {/* Header */}
            <header className="bg-binance-gray/50 border-b border-binance-gray sticky top-0 z-50">
                <div className="max-w-6xl mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-4">
                            <button
                                onClick={() => router.push("/dashboard")}
                                className="p-2 hover:bg-binance-gray rounded-lg transition-colors"
                            >
                                <ChevronLeft size={20} />
                            </button>
                            <div className="flex items-center space-x-3">
                                <Bot size={24} className="text-purple-400" />
                                <div>
                                    <h1 className="text-lg font-bold">Aktif Botlarım</h1>
                                    <p className="text-xs text-gray-400">{bots.length} bot • {runningCount} çalışıyor</p>
                                </div>
                            </div>
                        </div>
                        <button
                            onClick={() => router.push("/dashboard")}
                            className="bg-binance-yellow text-black px-4 py-2 rounded-lg font-bold flex items-center gap-2 hover:bg-binance-yellow/90"
                        >
                            <Plus size={18} />
                            Yeni Bot
                        </button>
                    </div>
                </div>
            </header>

            <main className="max-w-6xl mx-auto px-4 py-8">
                {/* Stats Cards */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
                    <div className="bg-binance-gray/30 p-4 rounded-xl border border-binance-gray">
                        <div className="text-gray-400 text-xs mb-1">Toplam Kar</div>
                        <div className={`text-2xl font-bold ${totalProfit >= 0 ? "text-trade-green" : "text-trade-red"}`}>
                            {totalProfit >= 0 ? "+" : ""}{totalProfit.toFixed(2)} USDT
                        </div>
                    </div>
                    <div className="bg-binance-gray/30 p-4 rounded-xl border border-binance-gray">
                        <div className="text-gray-400 text-xs mb-1">Aktif Bot</div>
                        <div className="text-2xl font-bold text-purple-400">{runningCount}</div>
                    </div>
                    <div className="bg-binance-gray/30 p-4 rounded-xl border border-binance-gray">
                        <div className="text-gray-400 text-xs mb-1">Duraklatılmış</div>
                        <div className="text-2xl font-bold text-binance-yellow">{bots.filter(b => b.status === "PAUSED").length}</div>
                    </div>
                    <div className="bg-binance-gray/30 p-4 rounded-xl border border-binance-gray">
                        <div className="text-gray-400 text-xs mb-1">Toplam Bot</div>
                        <div className="text-2xl font-bold text-white">{bots.length}</div>
                    </div>
                </div>

                {/* Filter Tabs */}
                <div className="flex gap-2 mb-6">
                    {[
                        { key: "all", label: "Tümü" },
                        { key: "RUNNING", label: "Çalışan" },
                        { key: "PAUSED", label: "Duraklatılmış" }
                    ].map((f) => (
                        <button
                            key={f.key}
                            onClick={() => setFilter(f.key as any)}
                            className={`px-4 py-2 rounded-lg text-sm font-bold transition-colors ${filter === f.key
                                ? "bg-binance-yellow text-black"
                                : "bg-binance-gray/30 text-gray-400 hover:text-white"
                                }`}
                        >
                            {f.label}
                        </button>
                    ))}
                </div>

                {/* Bots List */}
                {filteredBots.length === 0 ? (
                    <div className="text-center py-16">
                        <Bot size={64} className="mx-auto text-gray-700 mb-4" />
                        <p className="text-gray-400 mb-4">Bu kategoride bot bulunamadı.</p>
                        <button
                            onClick={() => router.push("/dashboard")}
                            className="bg-binance-yellow text-black px-6 py-3 rounded-lg font-bold"
                        >
                            İlk Botunu Oluştur
                        </button>
                    </div>
                ) : (
                    <div className="space-y-4">
                        {filteredBots.map((bot) => (
                            <div
                                key={bot.id}
                                className="bg-binance-gray/30 rounded-xl border border-binance-gray p-6 hover:border-binance-gray/80 transition-colors"
                            >
                                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                                    {/* Bot Info */}
                                    <div className="flex items-center gap-4">
                                        <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${bot.type === "GRID" ? "bg-binance-yellow/10" :
                                            bot.type === "DCA" ? "bg-blue-500/10" : "bg-purple-500/10"
                                            }`}>
                                            {bot.type === "GRID" ? <Grid3X3 size={24} className="text-binance-yellow" /> :
                                                bot.type === "DCA" ? <ArrowDownUp size={24} className="text-blue-400" /> :
                                                    <Sparkles size={24} className="text-purple-400" />}
                                        </div>
                                        <div>
                                            <div className="flex items-center gap-2">
                                                <span className="font-bold text-lg">{bot.symbol}</span>
                                                <span className={`px-2 py-0.5 rounded text-xs font-bold ${bot.status === "RUNNING" ? "bg-trade-green/20 text-trade-green" :
                                                    bot.status === "PAUSED" ? "bg-binance-yellow/20 text-binance-yellow" :
                                                        "bg-gray-700 text-gray-400"
                                                    }`}>
                                                    {bot.status === "RUNNING" ? "Çalışıyor" : bot.status === "PAUSED" ? "Duraklatıldı" : "Durduruldu"}
                                                </span>
                                            </div>
                                            <div className="text-xs text-gray-500 flex items-center gap-4 mt-1">
                                                <span>{bot.type} Bot</span>
                                                <span className="flex items-center gap-1">
                                                    <Clock size={12} />
                                                    {new Date(bot.created_at).toLocaleDateString("tr-TR")}
                                                </span>
                                            </div>
                                        </div>
                                    </div>

                                    {/* Profit */}
                                    <div className="text-center md:text-right">
                                        <div className={`text-xl font-bold flex items-center justify-center md:justify-end gap-1 ${bot.profit_usdt >= 0 ? "text-trade-green" : "text-trade-red"
                                            }`}>
                                            {bot.profit_usdt >= 0 ? <TrendingUp size={18} /> : <TrendingDown size={18} />}
                                            {bot.profit_usdt >= 0 ? "+" : ""}{bot.profit_usdt.toFixed(2)} USDT
                                        </div>
                                        <div className={`text-sm ${bot.profit_pct >= 0 ? "text-trade-green" : "text-trade-red"}`}>
                                            {bot.profit_pct >= 0 ? "+" : ""}{bot.profit_pct.toFixed(2)}%
                                        </div>
                                    </div>

                                    {/* Actions */}
                                    <div className="flex items-center gap-2">
                                        <button
                                            onClick={() => handlePauseBot(bot.id)}
                                            disabled={actionLoading === bot.id}
                                            className={`p-3 rounded-lg transition-colors ${bot.status === "RUNNING"
                                                ? "bg-binance-yellow/10 hover:bg-binance-yellow/20 text-binance-yellow"
                                                : "bg-trade-green/10 hover:bg-trade-green/20 text-trade-green"
                                                }`}
                                        >
                                            {actionLoading === bot.id ? (
                                                <RefreshCw size={18} className="animate-spin" />
                                            ) : bot.status === "RUNNING" ? (
                                                <Pause size={18} />
                                            ) : (
                                                <Play size={18} />
                                            )}
                                        </button>
                                        <button className="p-3 bg-binance-gray/50 hover:bg-binance-gray rounded-lg text-gray-400 hover:text-white transition-colors">
                                            <Settings size={18} />
                                        </button>
                                        <button
                                            onClick={() => handleDeleteBot(bot.id)}
                                            disabled={actionLoading === bot.id}
                                            className="p-3 bg-trade-red/10 hover:bg-trade-red/20 rounded-lg text-trade-red transition-colors"
                                        >
                                            <Trash2 size={18} />
                                        </button>
                                    </div>
                                </div>

                                {/* Config Preview */}
                                <div className="mt-4 pt-4 border-t border-gray-800 flex flex-wrap gap-4 text-xs text-gray-500">
                                    {Object.entries(bot.config).map(([key, value]) => (
                                        <span key={key} className="bg-binance-black/50 px-2 py-1 rounded">
                                            {key}: <span className="text-gray-300">{value}</span>
                                        </span>
                                    ))}
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </main>
        </div>
    );
}
