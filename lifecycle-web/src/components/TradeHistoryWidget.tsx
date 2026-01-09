"use client";

import { useState, useEffect } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { ENDPOINTS } from "@/utils/endpoints";
import {
    History, RefreshCw, TrendingUp,
    Calendar, Download, Search
} from "lucide-react";

interface TradeRecord {
    symbol: string;
    side: "BUY" | "SELL";
    quantity: number;
    price: number;
    cost: number;
    fee?: number;
    commission?: number;
    timestamp: string;
    pnl?: number;
    mode?: "LIVE";
}

/**
 * TradeHistoryWidget
 * 
 * ✅ REST API ile geçmiş işlemleri çeker (WebSocket değil)
 * Geçmiş veriler statik olduğu için REST daha uygun
 */
export default function TradeHistoryWidget() {
    const { token } = useAuth();
    const { tradeHistory, setTradeHistory } = useStore();
    const [loading, setLoading] = useState(false);
    const [searchTerm, setSearchTerm] = useState("");

    const fetchHistory = async () => {
        if (!token) return;
        setLoading(true);
        try {
            const res = await fetch(`${ENDPOINTS.WALLET.HISTORY}?limit=100`, {
                headers: { Authorization: `Bearer ${token}` }
            });
            
            if (res.ok) {
                const data = await res.json();
                const transactions = data.transactions || [];
                
                // Map to TradeRecord format
                const trades: TradeRecord[] = transactions.map((t: any) => ({
                    symbol: t.symbol || t.asset || "UNKNOWN",
                    side: t.type === "trade" ? (t.side || "BUY") : t.type?.toUpperCase(),
                    quantity: t.quantity || t.amount || 0,
                    price: t.price || 0,
                    cost: t.cost || (t.quantity * t.price) || 0,
                    fee: t.fee || 0,
                    timestamp: t.timestamp || t.time || new Date().toISOString(),
                    pnl: t.pnl || t.realized_pnl || undefined,
                    mode: "LIVE"
                }));
                
                setTradeHistory(trades);
            }
        } catch (error) {
            console.error("Failed to fetch trade history:", error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchHistory();
    }, [token]);

    const formatCurrency = (val: number) => {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD',
            minimumFractionDigits: 2
        }).format(val);
    };

    const formatDate = (dateStr: string) => {
        try {
            const date = new Date(dateStr);
            return date.toLocaleString('tr-TR', {
                day: '2-digit',
                month: '2-digit',
                year: 'numeric',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit'
            });
        } catch {
            return dateStr;
        }
    };

    const filteredHistory = (tradeHistory || [])
        .filter((trade: any) => trade.symbol?.toLowerCase().includes(searchTerm.toLowerCase()));

    return (
        <div className="bg-[#181A20] border border-white/5 rounded-3xl overflow-hidden shadow-2xl">
            {/* Header */}
            <div className="p-6 border-b border-white/5 flex flex-col md:flex-row justify-between items-center gap-4 bg-white/5">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-binance-yellow/10 rounded-xl flex items-center justify-center border border-binance-yellow/20">
                        <History className="text-binance-yellow" size={20} />
                    </div>
                    <div>
                        <h3 className="text-white font-black uppercase tracking-tight">İŞLEM GEÇMİŞİ</h3>
                        <p className="text-[10px] text-gray-500 font-mono uppercase">
                            Onaylanmış Gerçek İşlem Kayıtları
                        </p>
                    </div>
                </div>

                <div className="flex items-center gap-3 w-full md:w-auto">
                    <div className="relative flex-1 md:w-64">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={14} />
                        <input
                            type="text"
                            placeholder="Sembol ara..."
                            value={searchTerm}
                            onChange={(e) => setSearchTerm(e.target.value)}
                            className="w-full bg-black/20 border border-white/10 rounded-xl py-2 pl-10 pr-4 text-xs text-white focus:border-binance-yellow/50 transition-colors outline-none"
                        />
                    </div>
                    <button
                        onClick={fetchHistory}
                        disabled={loading}
                        className="p-2 hover:bg-white/5 rounded-xl transition-all border border-white/10 text-gray-400 hover:text-white"
                    >
                        <RefreshCw size={18} className={loading ? "animate-spin" : ""} />
                    </button>
                    <button className="p-2 hover:bg-white/5 rounded-xl transition-all border border-white/10 text-gray-400 hover:text-white">
                        <Download size={18} />
                    </button>
                </div>
            </div>

            {/* Table */}
            <div className="overflow-x-auto min-h-[400px]">
                <table className="w-full text-sm text-left border-separate border-spacing-0">
                    <thead className="text-[10px] text-gray-500 uppercase font-black tracking-widest bg-black/40 sticky top-0 z-10">
                        <tr>
                            <th className="px-6 py-4 border-b border-white/5">Tarih</th>
                            <th className="px-6 py-4 border-b border-white/5">Sembol</th>
                            <th className="px-6 py-4 border-b border-white/5">Yön</th>
                            <th className="px-6 py-4 border-b border-white/5 text-right">Fiyat</th>
                            <th className="px-6 py-4 border-b border-white/5 text-right">Miktar</th>
                            <th className="px-6 py-4 border-b border-white/5 text-right">Maliyet</th>
                            <th className="px-6 py-4 border-b border-white/5 text-right">PNL</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-white/5">
                        {filteredHistory.length === 0 ? (
                            <tr>
                                <td colSpan={7} className="px-6 py-20 text-center">
                                    <div className="flex flex-col items-center gap-4 text-gray-500">
                                        <div className="w-16 h-16 bg-white/5 rounded-full flex items-center justify-center">
                                            <Calendar size={32} strokeWidth={1} />
                                        </div>
                                        <p className="text-xs uppercase tracking-widest">Henüz işlem geçmişi bulunmuyor</p>
                                    </div>
                                </td>
                            </tr>
                        ) : (
                            filteredHistory.map((trade: any, idx: number) => (
                                <tr key={idx} className="hover:bg-white/[0.02] transition-colors group">
                                    <td className="px-6 py-4 text-gray-500 font-mono text-[10px]">
                                        {formatDate(trade.timestamp)}
                                    </td>
                                    <td className="px-6 py-4">
                                        <span className="font-black text-white">{trade.symbol}</span>
                                    </td>
                                    <td className="px-6 py-4">
                                        <span className={`px-2 py-1 rounded text-[10px] font-black uppercase tracking-tighter ${trade.side === 'BUY'
                                            ? 'bg-trade-green/10 text-trade-green border border-trade-green/20'
                                            : 'bg-trade-red/10 text-trade-red border border-trade-red/20'
                                            }`}>
                                            {trade.side === 'BUY' ? 'ALIŞ' : 'SATIŞ'}
                                        </span>
                                    </td>
                                    <td className="px-6 py-4 text-right font-mono text-gray-300">
                                        {formatCurrency(trade.price)}
                                    </td>
                                    <td className="px-6 py-4 text-right font-mono text-gray-300">
                                        {trade.quantity}
                                    </td>
                                    <td className="px-6 py-4 text-right font-mono text-gray-300">
                                        {formatCurrency(trade.cost)}
                                    </td>
                                    <td className="px-6 py-4 text-right font-mono font-bold">
                                        {trade.pnl !== undefined ? (
                                            <span className={trade.pnl >= 0 ? 'text-trade-green' : 'text-trade-red'}>
                                                {trade.pnl > 0 ? '+' : ''}{formatCurrency(trade.pnl)}
                                            </span>
                                        ) : (
                                            <span className="text-gray-600">—</span>
                                        )}
                                    </td>
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>
            </div>

            {/* Footer */}
            <div className="p-4 bg-black/20 border-t border-white/5 flex justify-between items-center">
                <div className="text-[10px] text-gray-600 uppercase font-black tracking-widest">
                    Toplam {filteredHistory.length} Kayıt
                </div>
                <div className="flex items-center gap-2 text-[10px] text-gray-500">
                    <TrendingUp size={12} className="text-trade-green" />
                    <span className="text-trade-green font-bold">SOVEREIGN OS</span>
                </div>
            </div>
        </div>
    );
}
