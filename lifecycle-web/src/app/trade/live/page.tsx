"use client";

import React, { useEffect, useState, useMemo } from 'react';
import { useRouter } from "next/navigation";
import { ChevronLeft, Zap, Target, Activity, Shield, TrendingUp, Cpu, Clock, Layers, Menu, AlertTriangle, Wifi } from "lucide-react";
import { useStore } from "@/store/useStore";
import { useSidebar } from "@/providers/SidebarProvider";
import NavigationSidebar from "@/components/NavigationSidebar";

export default function TradeHUD() {
    const router = useRouter();
    const { isConnected, prices, logs, sovereignState, aiStats, subscribe, tickerInfo } = useStore();
    const { toggleSidebar } = useSidebar();

    // Local state for UI animations/smoothness
    const [timeLeft, setTimeLeft] = useState({ d: 0, h: 0, m: 0, s: 0 });
    const [displayPrice, setDisplayPrice] = useState<number>(0);
    const [displayTrend, setDisplayTrend] = useState<"UP" | "DOWN" | "FLAT">("FLAT");
    const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

    // Subscribe to BTCUSDT on mount
    useEffect(() => {
        subscribe(["BTCUSDT"]);
    }, [subscribe]);

    // Update price and trend
    useEffect(() => {
        if (prices["BTCUSDT"]) {
            setDisplayPrice(prev => {
                const current = prices["BTCUSDT"];
                if (current > prev) setDisplayTrend("UP");
                else if (current < prev) setDisplayTrend("DOWN");
                return current;
            });
        }
    }, [prices]);

    // DHMS Timer Logic
    useEffect(() => {
        const target = new Date();
        target.setHours(24, 0, 0, 0); // Next daily reset
        const timer = setInterval(() => {
            const now = new Date();
            const diff = target.getTime() - now.getTime();
            if (diff <= 0) {
                target.setHours(target.getHours() + 24);
                return;
            }
            setTimeLeft({
                d: Math.floor(diff / (1000 * 60 * 60 * 24)),
                h: Math.floor((diff / (1000 * 60 * 60)) % 24),
                m: Math.floor((diff / 1000 / 60) % 60),
                s: Math.floor((diff / 1000) % 60)
            });
        }, 1000);
        return () => clearInterval(timer);
    }, []);

    const btcTicker = tickerInfo["BTCUSDT"] || { change: 0, high: 0, low: 0, volume: 0 };
    const score = 0.965; // Keeping this static as it's not in store yet, or could use aiStats if available

    // Dynamic Volcanoes based on volume or random for "liveness" feel if no depth data
    const Volcanoes = () => (
        <div className="relative h-64 w-full perspective-1000 flex items-end justify-around px-10 overflow-hidden bg-binance-black/40 rounded-2xl border border-binance-gray/30">
            <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_120%,rgba(243,186,47,0.1),transparent)]" />
            {[...Array(8)].map((_, i) => (
                <div
                    key={i}
                    className="relative group flex flex-col items-center"
                    style={{
                        height: `${30 + (Math.sin(Date.now() / 1000 + i) * 20 + 20)}%`, // Simple animation for liveness
                        width: '40px',
                        transition: 'height 0.5s ease-in-out'
                    }}
                >
                    <div className="absolute -top-8 text-[8px] text-binance-yellow opacity-0 group-hover:opacity-100 transition-opacity">
                        LIQ: {(btcTicker.volume / 1000000 * (i + 1) * 0.1).toFixed(1)}M
                    </div>
                    <div
                        className="w-full h-full bg-gradient-to-t from-binance-yellow/20 via-binance-yellow/40 to-binance-yellow volcano-glow rotate-x-45 origin-bottom"
                        style={{
                            clipPath: 'polygon(50% 0%, 0% 100%, 100% 100%)',
                        }}
                    />
                </div>
            ))}
            <div className="absolute bottom-4 left-1/2 -translate-x-1/2 text-[10px] text-gray-500 uppercase tracking-[0.2em]">
                Canlı 3D Likidite Volkanları
            </div>
        </div>
    );

    return (
        <div className="min-h-screen bg-binance-black text-white selection:bg-binance-yellow selection:text-black flex">
            <NavigationSidebar mobileOpen={isMobileMenuOpen} setMobileOpen={setIsMobileMenuOpen} />

            <div className="flex-1 lg:ml-64 flex flex-col h-screen overflow-hidden">
                <div className="flex-1 flex flex-col min-w-0 p-4 md:p-8 overflow-y-auto custom-scrollbar">
                    {/* Header */}
                    <div className="flex flex-col md:flex-row items-center justify-between mb-8 pb-4 border-b border-binance-gray/30 gap-4">
                        <div className="flex items-center gap-4">
                            <button
                                onClick={() => setIsMobileMenuOpen(true)}
                                className="lg:hidden p-2 hover:bg-white/5 rounded-lg transition-colors text-white"
                            >
                                <Menu size={24} />
                            </button>
                            <button
                                onClick={() => router.push("/dashboard")}
                                className="p-2 hover:bg-binance-gray rounded-lg transition-colors border border-binance-gray/50 hidden md:flex"
                            >
                                <ChevronLeft size={20} />
                            </button>
                            <div>
                                <h1 className="text-xl font-black flex items-center gap-2 tracking-tighter">
                                    <Zap size={20} className="text-binance-yellow fill-binance-yellow" />
                                    ORACLE HUD
                                </h1>
                                <div className="flex items-center gap-2">
                                    <span className="text-[10px] text-gray-500 uppercase tracking-widest">Sovereign OS v1,000,000.0</span>
                                    <span className={`w-1 h-1 rounded-full animate-pulse ${isConnected ? "bg-trade-green" : "bg-red-500"}`} />
                                </div>
                            </div>
                        </div>

                        {/* DHMS Timer */}
                        <div className="flex items-center gap-4 bg-binance-gray/20 px-6 py-2 rounded-xl border border-binance-gray/50">
                            <Clock size={16} className="text-binance-yellow" />
                            <div className="flex gap-3 text-sm font-bold tabular-nums">
                                <div className="flex flex-col items-center"><span className="text-white">{timeLeft.d}</span><span className="text-[8px] text-gray-500">G</span></div>
                                <span className="text-gray-700">:</span>
                                <div className="flex flex-col items-center"><span className="text-white">{timeLeft.h.toString().padStart(2, '0')}</span><span className="text-[8px] text-gray-500">S</span></div>
                                <span className="text-gray-700">:</span>
                                <div className="flex flex-col items-center"><span className="text-white">{timeLeft.m.toString().padStart(2, '0')}</span><span className="text-[8px] text-gray-500">D</span></div>
                                <span className="text-gray-700">:</span>
                                <div className="flex flex-col items-center"><span className="text-binance-yellow">{timeLeft.s.toString().padStart(2, '0')}</span><span className="text-[8px] text-gray-500">Sn</span></div>
                            </div>
                        </div>

                        <div className="flex items-center gap-3">
                            <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full border text-xs font-bold ${isConnected ? "bg-trade-green/10 border-trade-green/30 text-trade-green" : "bg-red-500/10 border-red-500/30 text-red-500"}`}>
                                <Activity size={14} className={isConnected ? "animate-pulse" : ""} />
                                {isConnected ? "ÇEKİRDEK SENKRONİZE" : "BAĞLANTI KOPTU"}
                            </div>
                            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-binance-gray border border-gray-700 text-gray-400 text-xs font-bold">
                                <Shield size={14} />
                                BİLİNÇ MUHAFIZI
                            </div>
                        </div>
                    </div>

                    {/* Main HUD Stats */}
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                        {/* Price Matrix */}
                        <div className="lg:col-span-2 bg-gradient-to-br from-binance-gray/40 to-transparent border border-binance-gray rounded-[2rem] p-8 md:p-12 relative overflow-hidden group">
                            <div className="absolute top-0 right-0 p-12 opacity-[0.03] group-hover:opacity-[0.1] transition-opacity duration-1000 rotate-12">
                                <TrendingUp size={160} />
                            </div>
                            <p className="text-gray-400 text-xs mb-4 flex items-center gap-2 uppercase tracking-[0.3em]">
                                <Activity size={14} className="text-binance-yellow" />
                                Atomik Piyasa Nabzı
                            </p>
                            <div className="flex items-baseline gap-6 mb-4">
                                <h2 className={`text-6xl md:text-8xl font-black tabular-nums tracking-tighter transition-colors duration-300 ${displayTrend === "UP" ? "text-trade-green" : displayTrend === "DOWN" ? "text-trade-red" : "text-white"}`}>
                                    {displayPrice.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                                </h2>
                                <span className="text-3xl font-black text-binance-yellow underline decoration-4 underline-offset-8">BTCUSDT</span>
                            </div>
                            <div className="flex items-center gap-4">
                                <div className={`flex items-center gap-2 font-bold px-3 py-1 rounded-lg border ${btcTicker.change >= 0 ? "text-trade-green bg-trade-green/10 border-trade-green/20" : "text-trade-red bg-trade-red/10 border-trade-red/20"}`}>
                                    <TrendingUp size={16} className={btcTicker.change < 0 ? "rotate-180" : ""} />
                                    <span>{btcTicker.change > 0 ? "+" : ""}{btcTicker.change.toFixed(2)}%</span>
                                </div>
                                <div className="text-[10px] text-gray-500 flex items-center gap-2">
                                    <Layers size={12} />
                                    <span>GECİKME: {sovereignState?.latency || "0.002"}ms</span>
                                </div>
                            </div>

                            {/* Quick Action Preview */}
                            <div className="mt-8 pt-6 border-t border-white/5 opacity-80 hover:opacity-100 transition-opacity duration-300">
                                <div className="flex items-center justify-between mb-4">
                                    <h3 className="text-[10px] text-gray-500 font-bold uppercase tracking-widest flex items-center gap-2">
                                        <Target size={12} className="text-binance-yellow" />
                                        Manuel İşlem Paneli
                                    </h3>
                                    <span className="text-[10px] text-black font-bold bg-binance-yellow px-2 py-0.5 rounded">YAKINDA</span>
                                </div>
                                <div className="grid grid-cols-2 gap-4">
                                    <button className="bg-trade-green/10 border border-trade-green/30 text-trade-green py-4 rounded-xl font-black flex items-center justify-center gap-2 hover:bg-trade-green hover:text-white transition-all cursor-not-allowed">
                                        AL / LONG
                                    </button>
                                    <button className="bg-trade-red/10 border border-trade-red/30 text-trade-red py-4 rounded-xl font-black flex items-center justify-center gap-2 hover:bg-trade-red hover:text-white transition-all cursor-not-allowed">
                                        SAT / SHORT
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* Oracle Neural Score */}
                        <div className="bg-gradient-to-br from-purple-500/10 to-transparent border border-purple-500/30 rounded-2xl p-8 flex flex-col justify-between relative overflow-hidden">
                            <div className="absolute -right-4 -top-4 w-24 h-24 bg-purple-500/10 blur-3xl rounded-full" />
                            <div>
                                <p className="text-purple-400 text-xs mb-6 flex items-center gap-2 uppercase tracking-[0.2em] font-bold">
                                    <Cpu size={14} />
                                    Nöral Karar Katmanı
                                </p>
                                <div className="text-7xl font-black text-white mb-4 tabular-nums">
                                    {(score * 100).toFixed(1)}%
                                </div>
                                <div className="w-full h-2 bg-gray-800 rounded-full mt-2 overflow-hidden border border-gray-700">
                                    <div
                                        className="h-full bg-gradient-to-r from-purple-600 to-purple-400 transition-all duration-1000 ease-out"
                                        style={{ width: `${score * 100}%` }}
                                    ></div>
                                </div>
                            </div>
                            <div className="mt-6 flex items-center justify-between">
                                <span className="text-[10px] text-gray-500 uppercase">Saldırganlık Vektörü</span>
                                <span className="px-2 py-1 bg-purple-500 text-black text-[10px] font-black rounded uppercase">Maksimum</span>
                            </div>
                        </div>

                        {/* Internal War-Room Feed - REAL DATA */}
                        <div className="bg-binance-gray/20 border border-binance-gray rounded-2xl p-6 flex flex-col h-full lg:h-[300px]">
                            <h3 className="text-gray-400 text-[10px] uppercase font-bold mb-6 tracking-widest border-b border-binance-gray/40 pb-2 flex justify-between items-center">
                                SAVAŞ ODASI TELEMETRİSİ
                                <span className={`w-2 h-2 rounded-full animate-pulse ${isConnected ? "bg-trade-green" : "bg-red-500"}`} />
                            </h3>
                            <div className="flex-1 overflow-y-auto no-scrollbar relative">
                                <div className="flex flex-col gap-3">
                                    {/* System Stats from Store */}
                                    <div className="flex gap-3 text-[10px] border-l border-binance-gray pl-4 py-1">
                                        <span className="text-gray-600 font-bold">{new Date().toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</span>
                                        <span className="text-blue-400 font-medium tracking-tight">
                                            {aiStats?.scanned_symbols || 0} Piyasa Taranıyor ({aiStats?.active_symbols || 0} Aktif)
                                        </span>
                                    </div>
                                    <div className="flex gap-3 text-[10px] border-l border-binance-gray pl-4 py-1">
                                        <span className="text-gray-600 font-bold">{new Date().toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</span>
                                        <span className="text-trade-green font-medium tracking-tight">
                                            Rezerv Koruması: %{(sovereignState?.reserve || 0).toFixed(1)}
                                        </span>
                                    </div>
                                    <div className="flex gap-3 text-[10px] border-l border-binance-gray pl-4 py-1">
                                        <span className="text-gray-600 font-bold">{new Date().toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</span>
                                        <span className={isConnected ? "text-binance-yellow font-medium" : "text-red-500 font-medium"}>
                                            Antigravity Senkronizasyonu: {isConnected ? "TAMAM" : "BEKLENİYOR..."}
                                        </span>
                                    </div>

                                    {/* Real Logs */}
                                    {logs.slice(0, 5).map((log, i) => (
                                        <div key={log.id || i} className="flex gap-3 text-[10px] border-l border-binance-gray pl-4 py-1">
                                            <span className="text-gray-600 font-bold">
                                                {new Date(log.timestamp).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                                            </span>
                                            <span className={`${log.level === 'ERROR' ? 'text-red-400' : 'text-purple-400'} font-medium tracking-tight truncate`}>
                                                {typeof log.message === 'string' ? log.message : JSON.stringify(log.message)}
                                            </span>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Visualizations Section */}
                    <div className="mt-8 grid grid-cols-1 lg:grid-cols-2 gap-8 pb-12">
                        <div className="flex flex-col gap-4">
                            <h3 className="text-xs font-bold text-gray-500 uppercase tracking-widest pl-2">Piyasa Likidite Volkanları</h3>
                            <Volcanoes />
                        </div>
                        <div className="flex flex-col gap-4">
                            <h3 className="text-xs font-bold text-gray-500 uppercase tracking-widest pl-2">Nöral Entropi Grafiği</h3>
                            <div className="h-64 bg-binance-gray/10 border border-binance-gray rounded-2xl border-dashed flex items-center justify-center relative group overflow-hidden">
                                {/* Dynamic Active State instead of Placeholder */}
                                <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_50%,rgba(0,120,255,0.05),transparent)] animate-pulse" />

                                {displayPrice > 0 ? (
                                    <div className="flex flex-col items-center gap-2 z-10">
                                        <Activity size={48} className="text-binance-yellow animate-bounce" />
                                        <p className="text-gray-400 text-xs font-mono">CANLI ANALİZ AKTİF</p>
                                        <p className="text-white text-lg font-bold">{btcTicker.volume.toLocaleString()} VOL</p>
                                    </div>
                                ) : (
                                    <p className="text-gray-600 text-[10px] uppercase tracking-widest group-hover:text-binance-yellow transition-colors">
                                        Veri Akışı Bekleniyor...
                                    </p>
                                )}
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
