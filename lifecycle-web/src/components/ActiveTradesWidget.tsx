"use client";

import { useState, useEffect } from "react";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { useStore } from "@/store/useStore";
import {
    RefreshCw, TrendingUp, TrendingDown, Clock,
    XCircle, Shield, Zap, AlertTriangle
} from "lucide-react";
import { toNumber } from "../utils/decimal";

export default function ActiveTradesWidget() {
    const { sendCommand, connected } = useBackendWebSocket();
    const {
        positions, setPositions,
        orders, setOrders,
        dataVersion
    } = useStore();

    const [loading, setLoading] = useState(false);
    const [activeTab, setActiveTab] = useState<'positions' | 'orders'>('positions');
    const [lastUpdate, setLastUpdate] = useState<Date | null>(null);

    const fetchData = async (forceRefresh: boolean = false) => {
        if (!connected) return;
        setLoading(true);
        try {
            const [posData, ordData] = await Promise.all([
                sendCommand<{ positions: any[] }>("GET_STATE", { 
                    include: ['positions', 'orders'],
                    force_refresh: forceRefresh 
                }),
                sendCommand<{ orders: any[] }>("GET_OPEN_ORDERS", {})
            ]);

            if (posData?.positions) setPositions(posData.positions);
            if (ordData?.orders) setOrders(ordData.orders);

            setLastUpdate(new Date());
        } catch (error) {
            // console.error("Data fetch error:", error);
        } finally {
            setLoading(false);
        }
    };

    // Initial fetch only - subsequent updates come via WebSocket STATE_SNAPSHOT
    useEffect(() => {
        if (connected) {
            fetchData(); // Single initial fetch, then WebSocket handles updates
        }
    }, [connected]);

    // Update lastUpdate when store data changes
    useEffect(() => {
        setLastUpdate(new Date());
    }, [positions, orders]);

    const handleClosePosition = async (symbol: string) => {
        if (!confirm(`${symbol} pozisyonunu kapatmak istediğinize emin misiniz?`)) return;
        try {
            // Manuel kapatmada force: true - kâr koruması bypass edilir
            await sendCommand("CLOSE_POSITION", { symbol, force: true });
            // The WS event POSITION_UPDATE/CLOSED will update the store
        } catch (e: any) {
            alert("Hata: " + e.message);
        }
    };

    const handleCancelOrder = async (orderId: string, symbol: string) => {
        try {
            await sendCommand("CANCEL_ORDER", { order_id: orderId, symbol });
            // The WS event ORDER_UPDATE will update the store
        } catch (e: any) {
            alert("Hata: " + e.message);
        }
    };

    const formatCurrency = (val: number | string) => {
        const num = typeof val === 'string' ? toNumber(val) : val;
        return new Intl.NumberFormat('en-US', {
            style: 'currency', currency: 'USD', minimumFractionDigits: 2
        }).format(num || 0);
    };

    return (
        <div className="bg-[#181A20] border border-white/5 rounded-3xl overflow-hidden shadow-2xl">
            {/* Tabs Header */}
            <div className="flex items-center justify-between px-8 py-2 bg-white/5 border-b border-white/5">
                <div className="flex gap-8">
                    <button
                        onClick={() => setActiveTab('positions')}
                        className={`py-4 text-[11px] font-black uppercase tracking-widest transition-all relative ${activeTab === 'positions' ? 'text-white' : 'text-gray-500 hover:text-gray-300'
                            }`}
                    >
                        POZİSYONLAR ({positions.length})
                        {activeTab === 'positions' && <div className="absolute bottom-0 left-0 right-0 h-1 bg-binance-yellow shadow-[0_0_10px_#F3BA2F]" />}
                    </button>
                    <button
                        onClick={() => setActiveTab('orders')}
                        className={`py-4 text-[11px] font-black uppercase tracking-widest transition-all relative ${activeTab === 'orders' ? 'text-white' : 'text-gray-500 hover:text-gray-300'
                            }`}
                    >
                        AÇIK EMİRLER ({orders.length})
                        {activeTab === 'orders' && <div className="absolute bottom-0 left-0 right-0 h-1 bg-binance-yellow shadow-[0_0_10px_#F3BA2F]" />}
                    </button>
                </div>

                <div className="flex items-center gap-4">
                    <div className="text-[10px] text-gray-500 font-mono hidden md:block">
                        SON GÜNCELLEME: {lastUpdate ? lastUpdate.toLocaleTimeString() : '---'}
                    </div>
                    <button 
                        onClick={() => fetchData(true)} 
                        className="p-2 hover:bg-white/5 rounded-lg transition-all text-gray-400 hover:text-white"
                        title="Manuel işlem sonrası güncellemek için tıklayın"
                    >
                        <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
                    </button>
                </div>
            </div>

            {/* Content Area */}
            <div className="overflow-x-auto min-h-[300px]">
                {activeTab === 'positions' ? (
                    <table className="w-full text-sm text-left border-separate border-spacing-0">
                        <thead className="text-[10px] text-gray-500 uppercase font-black bg-black/20">
                            <tr>
                                <th className="px-8 py-4 border-b border-white/5">Sembol</th>
                                <th className="px-8 py-4 border-b border-white/5">Miktar</th>
                                <th className="px-8 py-4 border-b border-white/5 text-right">Güncel Fiyat</th>
                                <th className="px-8 py-4 border-b border-white/5 text-right text-blue-400">HEDEF (TP)</th>
                                <th className="px-8 py-4 border-b border-white/5 text-right">KAR (%)</th>
                                <th className="px-8 py-4 border-b border-white/5 text-right">Değer (USDT)</th>
                                <th className="px-8 py-4 border-b border-white/5 text-right">24s Değişim</th>
                                <th className="px-8 py-4 border-b border-white/5 text-right">Eylem</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-white/5">
                            {positions.length === 0 ? (
                                <tr>
                                    <td colSpan={8} className="px-8 py-20 text-center text-gray-600 uppercase text-[10px] font-black tracking-widest">
                                        Aktif Pozisyon Bulunmuyor
                                    </td>
                                </tr>
                            ) : (
                                positions.map((pos, idx) => {
                                    const amount = toNumber(pos.amount || "0");
                                    const currentPrice = toNumber(pos.current_price || pos.mark_price || "0");
                                    const valueUsdt = amount * currentPrice;
                                    const change24h = toNumber(pos.price_change_24h || "0");

                                    // Calculate PnL %
                                    const entryPrice = toNumber(pos.avg_entry_price || "0");
                                    let pnlPct = toNumber(pos.unrealized_pnl_pct || "0");

                                    // Fallback PnL calculation if backend sends 0
                                    if (pnlPct === 0 && entryPrice > 0 && currentPrice > 0) {
                                        pnlPct = ((currentPrice - entryPrice) / entryPrice) * 100;
                                    }

                                    // Find potential TP order (Limit Sell)
                                    // Note: Order matching logic might need strict type checking based on API response
                                    const tpOrder = orders.find((o: any) =>
                                        o.symbol === pos.symbol &&
                                        o.side === 'SELL' &&
                                        ['LIMIT', 'TAKE_PROFIT', 'TAKE_PROFIT_LIMIT'].includes(o.type)
                                    );
                                    const tpPrice = tpOrder ? toNumber(tpOrder.price) : 0;

                                    return (
                                        <tr key={idx} className="hover:bg-white/[0.02] transition-colors group">
                                            <td className="px-8 py-4">
                                                <div className="flex items-center gap-3">
                                                    <span className="font-black text-white">{pos.symbol}</span>
                                                    <span className="px-2 py-0.5 rounded-[4px] text-[10px] font-black bg-binance-yellow/10 text-binance-yellow">
                                                        SPOT
                                                    </span>
                                                </div>
                                            </td>
                                            <td className="px-8 py-4 font-mono text-gray-300">{amount.toFixed(4)}</td>
                                            <td className="px-8 py-4 text-right font-mono text-gray-300">
                                                {currentPrice > 0 ? formatCurrency(currentPrice) : '--'}
                                            </td>
                                            <td className="px-8 py-4 text-right font-mono text-blue-400 font-bold">
                                                {tpPrice > 0 ? formatCurrency(tpPrice) : '--'}
                                            </td>
                                            <td className="px-8 py-4 text-right">
                                                <div className={`inline-flex items-center justify-center px-3 py-1 rounded-lg font-mono font-black border ${pnlPct >= 0
                                                        ? 'bg-trade-green/10 text-trade-green border-trade-green/20'
                                                        : 'bg-trade-red/10 text-trade-red border-trade-red/20'
                                                    }`}>
                                                    {pnlPct > 0 ? '+' : ''}{pnlPct.toFixed(2)}%
                                                </div>
                                            </td>
                                            <td className="px-8 py-4 text-right font-mono text-white font-bold opacity-60">
                                                {valueUsdt > 0 ? formatCurrency(valueUsdt) : '--'}
                                            </td>
                                            <td className={`px-8 py-4 text-right font-mono font-bold ${change24h >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>
                                                {change24h !== 0 ? `${change24h > 0 ? '+' : ''}${change24h.toFixed(2)}%` : '--'}
                                            </td>
                                            <td className="px-8 py-4 text-right">
                                                <button
                                                    onClick={() => handleClosePosition(pos.symbol)}
                                                    className="px-4 py-2 bg-trade-red/10 hover:bg-trade-red/20 text-trade-red text-[10px] font-black rounded-lg transition-all border border-trade-red/20"
                                                >
                                                    SAT
                                                </button>
                                            </td>
                                        </tr>
                                    );
                                })
                            )}
                        </tbody>
                    </table>
                ) : (
                    <table className="w-full text-sm text-left border-separate border-spacing-0">
                        <thead className="text-[10px] text-gray-500 uppercase font-black bg-black/20">
                            <tr>
                                <th className="px-8 py-4 border-b border-white/5">Sembol</th>
                                <th className="px-8 py-4 border-b border-white/5">Tip</th>
                                <th className="px-8 py-4 border-b border-white/5">Yön</th>
                                <th className="px-8 py-4 border-b border-white/5 text-right">Fiyat</th>
                                <th className="px-8 py-4 border-b border-white/5 text-right">Miktar</th>
                                <th className="px-8 py-4 border-b border-white/5 text-right">Eylem</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-white/5">
                            {orders.length === 0 ? (
                                <tr>
                                    <td colSpan={6} className="px-8 py-20 text-center text-gray-600 uppercase text-[10px] font-black tracking-widest">
                                        Bekleyen Emir Bulunmuyor
                                    </td>
                                </tr>
                            ) : (
                                orders.map((ord, idx) => (
                                    <tr key={idx} className="hover:bg-white/[0.02] transition-colors group">
                                        <td className="px-8 py-4 font-black text-white">{ord.symbol}</td>
                                        <td className="px-8 py-4 text-xs font-bold text-gray-500">{ord.type}</td>
                                        <td className="px-8 py-4">
                                            <span className={`text-[10px] font-black ${ord.side === 'BUY' ? 'text-trade-green' : 'text-trade-red'}`}>
                                                {ord.side === 'BUY' ? 'ALIM' : 'SATIM'}
                                            </span>
                                        </td>
                                        <td className="px-8 py-4 text-right font-mono text-gray-300">{formatCurrency(ord.price)}</td>
                                        <td className="px-8 py-4 text-right font-mono text-gray-300">{ord.quantity}</td>
                                        <td className="px-8 py-4 text-right">
                                            <button
                                                onClick={() => handleCancelOrder(ord.order_id, ord.symbol)}
                                                className="p-2 hover:bg-white/10 rounded-lg transition-all text-gray-500 hover:text-trade-red"
                                            >
                                                <XCircle size={18} />
                                            </button>
                                        </td>
                                    </tr>
                                ))
                            )}
                        </tbody>
                    </table>
                )}
            </div>

            {/* Footer / Stats */}
            <div className="px-8 py-4 bg-black/40 border-t border-white/5 flex justify-between items-center">
                <div className="flex gap-6">
                    <div className="flex items-center gap-2">
                        <Zap size={12} className="text-binance-yellow" />
                        <span className="text-[10px] text-gray-500 font-black uppercase">Fiyat Kaynağı: BINANCE</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <Shield size={12} className="text-trade-green" />
                        <span className="text-[10px] text-gray-500 font-black uppercase">Mod: SOVEREIGN LIVE EXECUTION</span>
                    </div>
                </div>
            </div>
        </div>
    );
}

