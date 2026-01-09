"use client";
import { useState, useEffect } from 'react';
import { Activity, List, History, Zap, TrendingUp, TrendingDown, Clock, ShieldCheck, AlertCircle } from 'lucide-react';
import { useBackendWebSocket } from '@/providers/BackendWebSocketProvider';
import { useStore } from '@/store/useStore';
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { toNumber } from "../../../utils/decimal";

function cn(...inputs: ClassValue[]) {
    return twMerge(clsx(inputs));
}

export default function TradePage() {
    const [activeTab, setActiveTab] = useState('positions');
    const { positions, orders, tradeHistory, isConnected, botRunning, prices, setPositions, setOrders } = useStore();
    const { sendCommand, connected } = useBackendWebSocket();

    // ✅ Initial Data Fetch
    useEffect(() => {
        if (connected) {
            sendCommand<{ positions: any[] }>("GET_POSITIONS", {})
                .then(res => res.positions && setPositions(res.positions))
// .catch(e => console.error(e));

            sendCommand<{ orders: any[] }>("GET_OPEN_ORDERS", {})
                .then(res => res.orders && setOrders(res.orders))
// .catch(e => console.error(e));
        }
    }, [connected, sendCommand, setPositions, setOrders]);

    return (
        <div className="p-6 max-w-7xl mx-auto space-y-6">
            <header className="flex justify-between items-start">
                <div>
                    <h1 className="text-2xl font-black text-white uppercase tracking-tight flex items-center gap-3">
                        <Zap className={cn("transition-all duration-500", botRunning ? "text-binance-yellow animate-pulse" : "text-gray-600")} />
                        Otomatik Trade
                    </h1>
                    <p className="text-gray-400 text-sm">Real-time işlem akışı ve bot komuta merkezi.</p>
                </div>
                <div className="flex gap-4">
                    <div className={cn("px-4 py-2 rounded-xl border flex items-center gap-2 text-xs font-black uppercase tracking-widest transition-all",
                        isConnected ? "bg-green-500/10 border-green-500/20 text-green-400" : "bg-red-500/10 border-red-500/20 text-red-400")}>
                        <div className={cn("w-2 h-2 rounded-full", isConnected ? "bg-green-400 animate-pulse shadow-[0_0_8px_#4ade80]" : "bg-red-400")} />
                        {isConnected ? "Sistem Aktif" : "Bağlantı Kesildi"}
                    </div>
                </div>
            </header>

            {/* Quick Stats */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="bg-[#1e2329] border border-white/5 p-6 rounded-2xl">
                    <div className="text-[10px] font-black text-gray-500 uppercase tracking-widest mb-1">Açık Pozisyonlar</div>
                    <div className="text-2xl font-black text-white">{positions.length} <span className="text-xs text-gray-500 ml-1 font-normal uppercase tracking-tight">İşlem</span></div>
                </div>
                <div className="bg-[#1e2329] border border-white/5 p-6 rounded-2xl">
                    <div className="text-[10px] font-black text-gray-500 uppercase tracking-widest mb-1">Bekleyen Emirler</div>
                    <div className="text-2xl font-black text-white">{orders.length} <span className="text-xs text-gray-500 ml-1 font-normal uppercase tracking-tight">Emir</span></div>
                </div>
                <div className="bg-[#1e2329] border border-white/5 p-6 rounded-2xl">
                    <div className="text-[10px] font-black text-gray-500 uppercase tracking-widest mb-1">Bot Durumu</div>
                    <div className={cn("text-2xl font-black uppercase italic tracking-tighter", botRunning ? "text-trade-green" : "text-trade-red")}>
                        {botRunning ? "Running" : "Stopped"}
                    </div>
                </div>
            </div>

            {/* Tabs Navigation */}
            <div className="border-b border-white/10 flex space-x-6 overflow-x-auto scroller-hidden">
                {[
                    { id: 'positions', label: 'Pozisyonlar', icon: Activity, count: positions.length },
                    { id: 'orders', label: 'Emirler', icon: List, count: orders.length },
                    { id: 'history', label: 'Geçmiş', icon: History, count: tradeHistory.length },
                ].map((tab, idx) => (
                    <button key={tab.id}
                        onClick={() => setActiveTab(tab.id)}
                        className={cn(
                            "flex items-center gap-2 pb-3 px-1 text-sm font-bold uppercase tracking-wider transition-all border-b-2 whitespace-nowrap",
                            activeTab === tab.id
                                ? 'border-binance-yellow text-binance-yellow'
                                : 'border-transparent text-gray-500 hover:text-white'
                        )}
                    >
                        <tab.icon size={16} />
                        {tab.label}
                        {tab.count > 0 && <span className="ml-1 text-[10px] bg-white/10 px-1.5 py-0.5 rounded text-white/50 font-mono">{tab.count}</span>}
                    </button>
                ))}
            </div>

            {/* Content Area */}
            <div className="bg-[#1e2329] border border-white/5 rounded-2xl min-h-[500px] overflow-hidden flex flex-col">
                {activeTab === 'positions' && (
                    <div className="flex-1">
                        {positions.length > 0 ? (
                            <table className="w-full text-left border-collapse">
                                <thead className="bg-white/5 border-b border-white/5 text-[10px] font-black text-gray-500 uppercase tracking-widest">
                                    <tr>
                                        <th className="px-6 py-4">Sembol</th>
                                        <th className="px-6 py-4">Miktar</th>
                                        <th className="px-6 py-4">Giriş Fiyatı</th>
                                        <th className="px-6 py-4">Güncel Fiyat</th>
                                        <th className="px-6 py-4">Unrealized PNL</th>
                                        <th className="px-6 py-4 text-right">Açılış Zamanı</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-white/5">
                                    {positions.map((p, idx) => {
                                        const currentPrice = prices[p.symbol.toUpperCase()] || 0;
                                        const pnl = toNumber(p.unrealized_pnl || "0");
                                        const pnlIsPositive = pnl >= 0;

                                        return (
                                            <tr key={p.position_key || p.symbol + idx} className="hover:bg-white/5 transition-colors group">
                                                <td className="px-6 py-4">
                                                    <div className="flex items-center gap-2">
                                                        <span className="text-sm font-black text-white">{p.symbol}</span>
                                                        <span className="text-[10px] bg-white/5 px-2 py-0.5 rounded font-bold text-gray-500">
                                                            {p.leverage ? `${p.leverage}x` : 'SPOT'}
                                                        </span>
                                                    </div>
                                                </td>
                                                <td className="px-6 py-4 text-sm font-mono text-gray-300">{p.amount}</td>
                                                <td className="px-6 py-4 text-sm font-mono text-gray-300">{p.entry_price}</td>
                                                <td className="px-6 py-4 text-sm font-mono text-binance-yellow">{currentPrice || p.entry_price}</td>
                                                <td className={cn("px-6 py-4 text-sm font-black font-mono", pnlIsPositive ? "text-trade-green" : "text-trade-red")}>
                                                    {pnlIsPositive ? "+" : ""}{p.unrealized_pnl}%
                                                </td>
                                                <td className="px-6 py-4 text-[11px] text-gray-500 font-mono text-right">{p.opened_at || "Just now"}</td>
                                            </tr>
                                        );
                                    })}
                                </tbody>
                            </table>
                        ) : (
                            <div className="flex flex-col items-center justify-center h-96 text-gray-500 gap-4">
                                <Activity size={64} className="opacity-10" />
                                <div className="text-center">
                                    <p className="font-bold uppercase tracking-widest text-xs">Açık Pozisyon Yok</p>
                                    <p className="text-[11px] mt-1 italic">Bot yeni fırsatlar için piyasayı tarıyor.</p>
                                </div>
                            </div>
                        )}
                    </div>
                )}

                {activeTab === 'orders' && (
                    <div className="flex-1">
                        {orders.length > 0 ? (
                            <table className="w-full text-left border-collapse">
                                <thead className="bg-white/5 border-b border-white/5 text-[10px] font-black text-gray-500 uppercase tracking-widest">
                                    <tr>
                                        <th className="px-6 py-4">Sembol</th>
                                        <th className="px-6 py-4">Tip</th>
                                        <th className="px-6 py-4">Yön</th>
                                        <th className="px-6 py-4">Fiyat</th>
                                        <th className="px-6 py-4">Miktar</th>
                                        <th className="px-6 py-4 text-right">Eylem</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-white/5">
                                    {orders.map((o, idx) => (
                                        <tr key={o.order_id || idx} className="hover:bg-white/5 transition-colors">
                                            <td className="px-6 py-4 text-sm font-black text-white">{o.symbol}</td>
                                            <td className="px-6 py-4 text-xs font-bold text-gray-500 uppercase">{o.type}</td>
                                            <td className={cn("px-6 py-4 text-xs font-black uppercase", o.side === 'BUY' ? "text-trade-green" : "text-trade-red")}>
                                                {o.side}
                                            </td>
                                            <td className="px-6 py-4 text-sm font-mono text-gray-300">{o.price}</td>
                                            <td className="px-6 py-4 text-sm font-mono text-gray-300">{o.quantity}</td>
                                            <td className="px-6 py-4 text-right">
                                                <button className="text-[10px] bg-red-500/10 text-red-500 border border-red-500/20 px-3 py-1 rounded hover:bg-red-500/20 transition-colors uppercase font-bold">
                                                    İptal
                                                </button>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        ) : (
                            <div className="flex flex-col items-center justify-center h-96 text-gray-500 gap-4">
                                <List size={64} className="opacity-10" />
                                <div className="text-center">
                                    <p className="border border-white/5 px-4 py-2 rounded-lg bg-black/20 text-xs font-bold uppercase tracking-widest italic">Bekleyen emirler listesi boş.</p>
                                </div>
                            </div>
                        )}
                    </div>
                )}

                {activeTab === 'history' && (
                    <div className="flex-1">
                        {tradeHistory.length > 0 ? (
                            <div className="divide-y divide-white/5">
                                {tradeHistory.map((t, idx) => (
                                    <div key={idx} className="p-4 px-6 hover:bg-white/5 flex items-center justify-between text-xs font-mono">
                                        <div className="flex items-center gap-4">
                                            <div className={cn("w-2 h-2 rounded-full", t.side === 'BUY' ? "bg-trade-green" : "bg-trade-red")} />
                                            <span className="font-black text-white w-20">{t.symbol}</span>
                                            <span className={cn("w-12 font-bold", t.side === 'BUY' ? "text-trade-green" : "text-trade-red")}>{t.side}</span>
                                        </div>
                                        <div className="flex gap-8 text-gray-400">
                                            <span>Price: <span className="text-white">{t.filled_price || t.price}</span></span>
                                            <span>Qty: <span className="text-white">{t.filled_quantity || t.quantity}</span></span>
                                        </div>
                                        <div className="text-gray-600 italic">
                                            {t.timestamp ? new Date(t.timestamp).toLocaleTimeString() : 'Recently'}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        ) : (
                            <div className="flex-1 flex items-center justify-center h-96 text-gray-500">
                                <div className="text-center flex flex-col items-center gap-4">
                                    <History size={64} className="opacity-10" />
                                    <p className="text-xs font-bold uppercase tracking-widest italic">İşlem geçmişi bulunamadı.</p>
                                </div>
                            </div>
                        )}
                    </div>
                )}
            </div>

            {/* AI Monitoring Footer */}
            {!isConnected && (
                <div className="bg-red-500/10 border border-red-500/20 p-4 rounded-2xl flex items-center gap-3">
                    <AlertCircle className="text-red-400" />
                    <p className="text-xs text-red-200 font-bold uppercase tracking-wide">
                        Real-time veri akışı durdu. Lütfen ağ bağlantınızı kontrol edin veya sayfayı yenileyin.
                    </p>
                </div>
            )}
        </div>
    );
}
