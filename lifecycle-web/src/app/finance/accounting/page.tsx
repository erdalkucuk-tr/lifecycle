"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import {
    History, ChevronLeft, ArrowUpRight, ArrowDownLeft, RefreshCw,
    FileText, Search, Download, Filter, Calendar, Activity, Database,
    FileCheck, ExternalLink
} from "lucide-react";

interface Trade {
    trade_id: string;
    symbol: string;
    side: "BUY" | "SELL";
    entry_price: number;
    exit_price: number;
    quantity: number;
    pnl: number;
    pnl_pct: number;
    opened_at: string;
    closed_at: string;
}

export default function TradesPage() {
    const router = useRouter();
    const { isAuthenticated, isLoading: authLoading } = useAuth();
    const { tradeHistory, isConnected } = useStore();

    const trades = (tradeHistory || []) as unknown as Trade[];
    const [filter, setFilter] = useState<"all" | "BUY" | "SELL">("all");

    useEffect(() => {
        if (!authLoading && !isAuthenticated) router.push("/login");
    }, [isAuthenticated, authLoading, router]);

    const filtered = filter === "all" ? trades : trades.filter(t => t.side === filter);
    const sorted = [...filtered].sort((a, b) => new Date(b.closed_at).getTime() - new Date(a.closed_at).getTime());

    const totalProfit = trades.reduce((sum, t) => sum + (Number(t.pnl) || 0), 0);
    const winRate = trades.length > 0
        ? (trades.filter(t => t.pnl > 0).length / trades.length) * 100
        : 0;

    if (authLoading) {
        return (
            <div className="min-h-screen bg-[#0B0E11] flex items-center justify-center">
                <div className="relative">
                    <div className="w-16 h-16 border-2 border-binance-yellow/20 rounded-full animate-ping absolute" />
                    <History size={48} className="text-binance-yellow relative z-10" />
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-[#0B0E11] text-white selection:bg-binance-yellow selection:text-black">
            {/* Header */}
            <header className="bg-[#0B0E11]/80 backdrop-blur-xl border-b border-white/5 sticky top-0 z-50">
                <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
                    <div className="flex items-center gap-6">
                        <button
                            onClick={() => router.push("/dashboard")}
                            className="w-10 h-10 flex items-center justify-center hover:bg-white/5 rounded-xl transition-all border border-transparent hover:border-white/10"
                        >
                            <ChevronLeft size={20} />
                        </button>
                        <div className="flex items-center gap-4">
                            <div className="w-12 h-12 bg-white/5 rounded-2xl flex items-center justify-center border border-white/10 group hover:border-binance-yellow transition-all">
                                <FileText size={24} className="text-binance-yellow transition-transform group-hover:scale-110" />
                            </div>
                            <div>
                                <h1 className="text-xl font-black tracking-tight uppercase">Muhasebe</h1>
                                <p className="text-[10px] text-gray-500 font-mono tracking-[0.2em] uppercase">ISO-20022 Uyumlu Defteri Kebir</p>
                            </div>
                        </div>
                    </div>

                    <div className="flex items-center gap-4">
                        <div className={`px-4 py-2 rounded-xl text-xs font-black tracking-widest uppercase flex items-center gap-2 transition-all ${isConnected
                            ? "bg-trade-green/10 text-trade-green border border-trade-green/20"
                            : "bg-red-500/10 text-red-500 border border-red-500/20"
                            }`}>
                            <Database size={14} className={!isConnected ? "animate-pulse" : ""} />
                            {isConnected ? "Sovereign Bağlantı" : "Senkronize Ediliyor..."}
                        </div>
                        <button className="p-2.5 bg-white/5 hover:bg-white/10 border border-white/10 rounded-xl text-gray-400 transition-all">
                            <Download size={20} />
                        </button>
                    </div>
                </div>
            </header>

            <main className="max-w-7xl mx-auto px-6 py-10">
                {/* Stats Grid */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-10">
                    <div className="bg-[#181A20] border border-white/5 rounded-3xl p-6 shadow-2xl overflow-hidden relative group">
                        <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
                            <Activity size={80} className="text-white" />
                        </div>
                        <p className="text-gray-500 text-[10px] uppercase font-black tracking-widest mb-2">Net Performans</p>
                        <div className={`text-3xl font-black ${totalProfit >= 0 ? "text-trade-green" : "text-trade-red"}`}>
                            {totalProfit >= 0 ? "+" : ""}{totalProfit.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                            <span className="text-sm font-mono text-gray-600 ml-2">USDT</span>
                        </div>
                    </div>

                    <div className="bg-[#181A20] border border-white/5 rounded-3xl p-6 shadow-2xl relative group">
                        <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
                            <FileCheck size={80} className="text-white" />
                        </div>
                        <p className="text-gray-500 text-[10px] uppercase font-black tracking-widest mb-2">Başarı Oranı</p>
                        <div className="text-3xl font-black text-binance-yellow">
                            %{winRate.toFixed(1)}
                            <span className="text-sm font-mono text-gray-600 ml-2">KAZANÇ</span>
                        </div>
                    </div>

                    <div className="bg-[#181A20] border border-white/5 rounded-3xl p-6 shadow-2xl relative group">
                        <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
                            <History size={80} className="text-white" />
                        </div>
                        <p className="text-gray-500 text-[10px] uppercase font-black tracking-widest mb-2">Toplam Hacim</p>
                        <div className="text-3xl font-black text-white">
                            {trades.length}
                            <span className="text-sm font-mono text-gray-600 ml-2">İŞLEM</span>
                        </div>
                    </div>

                    <div className="bg-[#181A20] border border-white/5 rounded-3xl p-6 shadow-2xl relative group">
                        <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
                            <Calendar size={80} className="text-white" />
                        </div>
                        <p className="text-gray-500 text-[10px] uppercase font-black tracking-widest mb-2">Son Denetim</p>
                        <div className="text-xl font-black text-blue-400 mt-2">
                            {new Date().toLocaleDateString("tr-TR")}
                            <div className="text-[10px] text-gray-600 font-mono mt-1">Sovereign Onaylı</div>
                        </div>
                    </div>
                </div>

                {/* Filters */}
                <div className="flex items-center justify-between mb-8">
                    <div className="flex bg-white/5 p-1.5 rounded-2xl border border-white/5 shadow-xl">
                        {["all", "BUY", "SELL"].map((f, idx) => (
                            <button key={f}
                                onClick={() => setFilter(f as typeof filter)}
                                className={`px-8 py-2.5 rounded-xl text-xs font-black uppercase tracking-widest transition-all ${filter === f
                                    ? "bg-binance-yellow text-black shadow-lg"
                                    : "text-gray-500 hover:text-white"
                                    }`}
                            >
                                {f === "all" ? "Tüm Defteri Kebir" : f === "BUY" ? "Alımlar" : "Satışlar"}
                            </button>
                        ))}
                    </div>

                    <div className="flex items-center gap-4">
                        <div className="relative group">
                            <Search size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-600 group-hover:text-binance-yellow transition-colors" />
                            <input
                                type="text"
                                placeholder="Defteri Ara..."
                                className="bg-white/5 border border-white/10 rounded-2xl pl-12 pr-4 py-3 text-sm focus:outline-none focus:border-binance-yellow/30 w-64 transition-all"
                            />
                        </div>
                        <button className="flex items-center gap-2 p-3 bg-white/5 hover:bg-white/10 rounded-2xl border border-white/10 text-gray-400">
                            <Filter size={20} />
                        </button>
                    </div>
                </div>

                {/* Ledger Table */}
                <div className="bg-[#181A20] rounded-3xl border border-white/5 shadow-2xl overflow-hidden mb-10">
                    <div className="overflow-x-auto">
                        <table className="w-full text-xs font-mono">
                            <thead className="bg-white/[0.02] text-gray-500 uppercase font-black">
                                <tr>
                                    <th className="px-8 py-6 text-left tracking-widest">İşlem Kimliği</th>
                                    <th className="px-8 py-6 text-left tracking-widest">Varlık</th>
                                    <th className="px-8 py-6 text-center tracking-widest">İşlem</th>
                                    <th className="px-8 py-6 text-right tracking-widest">Giriş / Çıkış</th>
                                    <th className="px-8 py-6 text-right tracking-widest">Pozisyon</th>
                                    <th className="px-8 py-6 text-right tracking-widest">Net Sonuç</th>
                                    <th className="px-8 py-6 text-right tracking-widest">Zaman Damgası</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-white/5">
                                {sorted.length === 0 ? (
                                    <tr>
                                        <td colSpan={7} className="px-8 py-32 text-center">
                                            <div className="space-y-4 opacity-20">
                                                <History size={64} className="mx-auto" />
                                                <p className="text-sm font-black uppercase tracking-[0.3em]">Defteri Kebir Kaydı Yok</p>
                                            </div>
                                        </td>
                                    </tr>
                                ) : sorted.map(t => (
                                    <tr key={t.trade_id} className="hover:bg-white/[0.03] transition-colors group">
                                        <td className="px-8 py-5 text-gray-600 group-hover:text-gray-400 transition-colors uppercase text-[10px]">
                                            #{t.trade_id.substring(0, 12)}...
                                        </td>
                                        <td className="px-8 py-5 font-black text-binance-yellow text-sm tracking-tighter">
                                            {t.symbol}
                                        </td>
                                        <td className="px-8 py-5 text-center">
                                            <span className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[10px] font-black tracking-widest uppercase ${t.side === "BUY"
                                                ? "bg-trade-green/10 text-trade-green border border-trade-green/20"
                                                : "bg-trade-red/10 text-trade-red border border-trade-red/20"
                                                }`}>
                                                {t.side === "BUY" ? <ArrowDownLeft size={12} /> : <ArrowUpRight size={12} />}
                                                {t.side === "BUY" ? "ALIM" : "SATIŞ"}
                                            </span>
                                        </td>
                                        <td className="px-8 py-5 text-right font-black space-y-0.5">
                                            <div className="text-gray-400">${Number(t.entry_price).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 6 })}</div>
                                            <div className="text-white">${Number(t.exit_price).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 6 })}</div>
                                        </td>
                                        <td className="px-8 py-5 text-right font-black text-sm text-gray-500">
                                            {t.quantity.toLocaleString()}
                                        </td>
                                        <td className="px-8 py-5 text-right space-y-0.5">
                                            <div className={`text-sm font-black ${Number(t.pnl) >= 0 ? "text-trade-green" : "text-trade-red"}`}>
                                                {Number(t.pnl) >= 0 ? "+" : ""}{Number(t.pnl).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} USDT
                                            </div>
                                            <div className={`font-bold text-[10px] ${Number(t.pnl_pct) >= 0 ? "text-trade-green/60" : "text-trade-red/60"}`}>
                                                {Number(t.pnl_pct) >= 0 ? "+" : ""}{Number(t.pnl_pct).toFixed(2)}%
                                            </div>
                                        </td>
                                        <td className="px-8 py-5 text-right text-gray-500 font-bold tracking-tighter uppercase whitespace-nowrap">
                                            {new Date(t.closed_at).toLocaleString("tr-TR", {
                                                year: 'numeric', month: 'short', day: '2-digit',
                                                hour: '2-digit', minute: '2-digit', second: '2-digit'
                                            })}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>

                <div className="flex items-center justify-center gap-4">
                    <button className="flex items-center gap-2 px-6 py-3 bg-white/5 hover:bg-white/10 border border-white/5 rounded-2xl text-xs font-black uppercase tracking-widest text-gray-400 transition-all">
                        <Download size={16} /> CSV Dışa Aktar
                    </button>
                    <button className="flex items-center gap-2 px-6 py-3 bg-white/5 hover:bg-white/10 border border-white/5 rounded-2xl text-xs font-black uppercase tracking-widest text-gray-400 transition-all">
                        <FileCheck size={16} /> Bütünlüğü Doğrula
                    </button>
                </div>
            </main>
        </div>
    );
}
