"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore"; // ✅ Use Store
import { History, ChevronLeft, ArrowUpRight, ArrowDownLeft, RefreshCw } from "lucide-react";

// Local Trade Interface (or import from types)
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

    // ✅ Real-time Data
    const { tradeHistory, isConnected } = useStore();

    // Cast store history to local Trade type
    const trades = (tradeHistory || []) as unknown as Trade[];

    const [filter, setFilter] = useState<"all" | "BUY" | "SELL">("all");

    useEffect(() => {
        if (!authLoading && !isAuthenticated) router.push("/login");
    }, [isAuthenticated, authLoading, router]);

    const filtered = filter === "all" ? trades : trades.filter(t => t.side === filter);
    // Sort by date desc (assuming store might be appended/chronological)
    const sorted = [...filtered].sort((a, b) => new Date(b.closed_at).getTime() - new Date(a.closed_at).getTime());

    const totalProfit = trades.reduce((sum, t) => sum + (Number(t.pnl) || 0), 0);

    // If still connecting and no data, show loading? 
    // Or just show empty state if connected but no trades.
    // Let's use authLoading as primary gate.
    if (authLoading) {
        return <div className="min-h-screen bg-binance-black flex items-center justify-center"><History size={48} className="text-binance-yellow animate-pulse" /></div>;
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            <header className="bg-binance-gray/50 border-b border-binance-gray sticky top-0 z-50">
                <div className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
                    <div className="flex items-center gap-4">
                        <button onClick={() => router.push("/dashboard")} className="p-2 hover:bg-binance-gray rounded-lg"><ChevronLeft size={20} /></button>
                        <div><h1 className="text-lg font-bold">İşlem Geçmişi</h1><p className="text-xs text-gray-400">{trades.length} işlem</p></div>
                    </div>
                    <div className="flex items-center gap-3">
                        <div className={`px-3 py-2 rounded-lg text-sm font-bold flex items-center gap-2 ${isConnected ? "bg-green-500/10 text-green-500" : "bg-red-500/10 text-red-500"}`}>
                            <RefreshCw size={14} className={!isConnected ? "animate-spin" : ""} />
                            {isConnected ? "Canlı (WS)" : "Bağlanıyor..."}
                        </div>
                        <div className={`px-4 py-2 rounded-lg ${totalProfit >= 0 ? "bg-trade-green/10 text-trade-green" : "bg-trade-red/10 text-trade-red"}`}>
                            Toplam Kar: {totalProfit >= 0 ? "+" : ""}{totalProfit.toFixed(2)} USDT
                        </div>
                    </div>
                </div>
            </header>
            <main className="max-w-6xl mx-auto px-4 py-8">
                <div className="flex gap-2 mb-6">
                    {["all", "BUY", "SELL"].map(f => (
                        <button key={f} onClick={() => setFilter(f as typeof filter)} className={`px-4 py-2 rounded-lg text-sm font-bold ${filter === f ? "bg-binance-yellow text-black" : "bg-binance-gray/30 text-gray-400"}`}>
                            {f === "all" ? "Tümü" : f === "BUY" ? "Alımlar" : "Satımlar"}
                        </button>
                    ))}
                </div>
                <div className="bg-binance-gray/30 rounded-xl border border-binance-gray overflow-hidden">
                    <table className="w-full text-sm">
                        <thead className="bg-binance-black/50 text-xs text-gray-500 uppercase">
                            <tr>
                                <th className="px-6 py-4 text-left">Sembol</th>
                                <th className="px-6 py-4">Yön</th>
                                <th className="px-6 py-4 text-right">Giriş Fiyatı</th>
                                <th className="px-6 py-4 text-right">Çıkış Fiyatı</th>
                                <th className="px-6 py-4 text-right">Miktar</th>
                                <th className="px-6 py-4 text-right">Kar/Zarar</th>
                                <th className="px-6 py-4 text-right">Kar %</th>
                                <th className="px-6 py-4 text-right">Kapanış Zamanı</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-800">
                            {sorted.length === 0 ? (
                                <tr>
                                    <td colSpan={8} className="px-6 py-12 text-center text-gray-500">
                                        <History size={48} className="mx-auto mb-4 opacity-30" />
                                        <p>Henüz işlem geçmişi yok</p>
                                    </td>
                                </tr>
                            ) : sorted.map(t => (
                                <tr key={t.trade_id} className="hover:bg-binance-black/30">
                                    <td className="px-6 py-4 font-bold text-binance-yellow">{t.symbol}</td>
                                    <td className="px-6 py-4 text-center">
                                        <span className={`inline-flex items-center gap-1 px-2 py-1 rounded text-xs font-bold ${t.side === "BUY" ? "bg-trade-green/20 text-trade-green" : "bg-trade-red/20 text-trade-red"}`}>
                                            {t.side === "BUY" ? <ArrowDownLeft size={12} /> : <ArrowUpRight size={12} />}{t.side === "BUY" ? "ALIŞ" : "SATIŞ"}
                                        </span>
                                    </td>
                                    <td className="px-6 py-4 text-right font-mono">${Number(t.entry_price).toFixed(6)}</td>
                                    <td className="px-6 py-4 text-right font-mono">${Number(t.exit_price).toFixed(6)}</td>
                                    <td className="px-6 py-4 text-right font-mono">{t.quantity}</td>
                                    <td className={`px-6 py-4 text-right font-mono font-bold ${Number(t.pnl) >= 0 ? "text-trade-green" : "text-trade-red"}`}>
                                        {Number(t.pnl) >= 0 ? "+" : ""}{Number(t.pnl).toFixed(2)} USDT
                                    </td>
                                    <td className={`px-6 py-4 text-right font-mono ${Number(t.pnl_pct) >= 0 ? "text-trade-green" : "text-trade-red"}`}>
                                        {Number(t.pnl_pct) >= 0 ? "+" : ""}{Number(t.pnl_pct).toFixed(2)}%
                                    </td>
                                    <td className="px-6 py-4 text-right text-gray-400 text-xs">{new Date(t.closed_at).toLocaleString("tr-TR")}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </main>
        </div>
    );
}
