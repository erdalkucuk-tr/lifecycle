"use client";

import { useState, useEffect, useMemo } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { useConfig, TradingBotType } from "@/hooks/useConfig";
import {
    ChevronLeft, Eye, EyeOff, TrendingUp, Wallet,
    Grid3X3, ArrowDownUp, Snowflake, RefreshCw, Scale,
    Timer, Layers, Zap, BarChart3, Skull, Activity, Shield,
    Settings, Play, Pause, AlertTriangle, Gauge,
    Menu
} from "lucide-react";
import NavigationSidebar from "@/components/NavigationSidebar";

const ICON_MAP: Record<string, any> = {
    "grid": Grid3X3,
    "arrow-down-up": ArrowDownUp,
    "snowflake": Snowflake,
    "refresh": RefreshCw,
    "scale": Scale,
    "zap": Zap,
    "timer": Timer,
    "layers": Layers,
    "bot": Zap,
};

const COLOR_MAP: Record<string, { color: string; bgColor: string; borderColor: string; glow: string }> = {
    "yellow": { color: "text-binance-yellow", bgColor: "bg-binance-yellow/5", borderColor: "border-binance-yellow/20", glow: "shadow-[0_0_15px_rgba(243,186,47,0.1)]" },
    "blue": { color: "text-blue-400", bgColor: "bg-blue-500/5", borderColor: "border-blue-500/20", glow: "shadow-[0_0_15px_rgba(59,130,246,0.1)]" },
    "cyan": { color: "text-cyan-400", bgColor: "bg-cyan-500/5", borderColor: "border-cyan-500/20", glow: "shadow-[0_0_15px_rgba(6,182,212,0.1)]" },
    "purple": { color: "text-purple-400", bgColor: "bg-purple-500/5", borderColor: "border-purple-500/20", glow: "shadow-[0_0_15px_rgba(168,85,247,0.1)]" },
    "green": { color: "text-green-400", bgColor: "bg-green-500/5", borderColor: "border-green-500/20", glow: "shadow-[0_0_15px_rgba(34,197,94,0.1)]" },
    "orange": { color: "text-orange-400", bgColor: "bg-orange-500/5", borderColor: "border-orange-500/20", glow: "shadow-[0_0_15px_rgba(249,115,22,0.1)]" },
    "emerald": { color: "text-emerald-400", bgColor: "bg-emerald-500/5", borderColor: "border-emerald-500/20", glow: "shadow-[0_0_15px_rgba(16,185,129,0.1)]" },
    "amber": { color: "text-amber-400", bgColor: "bg-amber-500/5", borderColor: "border-amber-500/20", glow: "shadow-[0_0_15px_rgba(245,158,11,0.1)]" },
    "pink": { color: "text-pink-400", bgColor: "bg-pink-500/5", borderColor: "border-pink-500/20", glow: "shadow-[0_0_15px_rgba(236,72,153,0.1)]" },
    "indigo": { color: "text-indigo-400", bgColor: "bg-indigo-500/5", borderColor: "border-indigo-500/20", glow: "shadow-[0_0_15px_rgba(99,102,241,0.1)]" },
    "purple-gradient": { color: "text-purple-400", bgColor: "bg-white/5", borderColor: "border-purple-500/30", glow: "shadow-[0_0_20px_rgba(168,85,247,0.2)]" },
};

export default function TradingBotsPage() {
    const router = useRouter();
    const { isAuthenticated, isLoading, isApproved } = useAuth();
    const { balance } = useStore();
    const { config } = useConfig();

    const [activeFilter, setActiveFilter] = useState("all");
    const [showBalance, setShowBalance] = useState(true);
    const [killSwitchActive, setKillSwitchActive] = useState(false);
    const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

    useEffect(() => {
        if (!isLoading && !isAuthenticated) router.push("/login");
        if (!isLoading && isAuthenticated && !isApproved) router.push("/pending");
    }, [isAuthenticated, isLoading, isApproved, router]);

    const botTypes = config.trading_bots?.types || [];
    const filterTabs = config.trading_bots?.filter_tabs || [];

    const filteredBots = useMemo(() => {
        return botTypes
            .filter((bot: TradingBotType) => bot.category.includes(activeFilter))
            .filter((bot: TradingBotType) => !bot.is_primary);
    }, [botTypes, activeFilter]);

    const totalBalance = typeof balance === "number" ? balance : 0;

    if (isLoading) {
        return (
            <div className="min-h-screen bg-[#0B0E11] flex items-center justify-center">
                <div className="relative">
                    <div className="w-16 h-16 border-2 border-binance-yellow/20 rounded-full animate-ping absolute" />
                    <Zap size={48} className="text-binance-yellow relative z-10" />
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-[#0B0E11] text-white selection:bg-binance-yellow selection:text-black flex">

            <NavigationSidebar mobileOpen={isMobileMenuOpen} setMobileOpen={setIsMobileMenuOpen} />

            <div className="flex-1 lg:ml-72 flex flex-col h-screen overflow-hidden">
                <header className="sticky top-0 z-30 bg-[#0B0E11]/80 backdrop-blur-xl border-b border-white/5 shrink-0">
                    <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
                        <div className="flex items-center gap-6">
                            <button
                                onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
                                className="lg:hidden p-2 hover:bg-white/5 rounded-lg transition-colors text-white"
                            >
                                <Menu size={20} />
                            </button>
                            <button
                                onClick={() => router.push("/dashboard")}
                                className="w-10 h-10 flex items-center justify-center hover:bg-white/5 rounded-xl transition-all border border-transparent hover:border-white/10 hidden md:flex"
                            >
                                <ChevronLeft size={20} />
                            </button>
                            <div className="flex items-center gap-4">
                                <div className="w-12 h-12 bg-white/5 rounded-2xl flex items-center justify-center border border-white/10 group hover:border-binance-yellow transition-all">
                                    <Zap size={24} className="text-binance-yellow transition-transform group-hover:scale-110" />
                                </div>
                                <div>
                                    <h1 className="text-xl font-black tracking-tight uppercase">Bot Pro</h1>
                                    <p className="text-[10px] text-gray-500 font-mono tracking-[0.2em] uppercase">Savaş Odası Komuta Merkezi</p>
                                </div>
                            </div>
                        </div>

                        <div className="flex items-center gap-4">
                            <div className="flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-black tracking-widest uppercase transition-all shadow-lg bg-binance-yellow/10 text-binance-yellow border border-binance-yellow/20 animate-pulse">
                                <Shield size={14} />
                                Sovereign Canlı
                            </div>

                            <button
                                onClick={() => setKillSwitchActive(!killSwitchActive)}
                                className={`flex items-center gap-2 px-6 py-2.5 rounded-xl text-xs font-black tracking-widest uppercase transition-all shadow-2xl border-2 ${killSwitchActive
                                    ? "bg-trade-red border-trade-red text-white animate-pulse"
                                    : "bg-white/5 border-trade-red/30 text-trade-red hover:bg-trade-red/10"
                                    }`}
                            >
                                <Skull size={16} />
                                Global Durdurma Butonu
                            </button>
                        </div>
                    </div>
                </header>
                <main className="max-w-7xl mx-auto px-6 py-10 flex-1 overflow-y-auto w-full">
                    {/* Status Dashboard */}
                    <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 mb-12">
                        <div className="lg:col-span-8 bg-[#181A20] border border-white/5 rounded-3xl p-8 shadow-2xl relative overflow-hidden group">
                            <div className="absolute top-0 right-0 p-8 opacity-5 group-hover:opacity-10 transition-opacity">
                                <Activity size={150} className="text-white" />
                            </div>
                            <div className="flex flex-col md:flex-row justify-between gap-8 relative z-10">
                                <div>
                                    <p className="text-gray-500 text-[10px] uppercase font-black tracking-[0.2em] mb-3 flex items-center gap-2">
                                        <Wallet size={14} className="text-binance-yellow" />
                                        Dinamik Bot Bakiyesi
                                    </p>
                                    <div className="flex items-center gap-4">
                                        <h2 className="text-5xl font-black tracking-tighter">
                                            {showBalance ? `$${totalBalance.toLocaleString("en-US", { minimumFractionDigits: 2 })}` : "••••••••"}
                                        </h2>
                                        <button onClick={() => setShowBalance(!showBalance)} className="p-2 hover:bg-white/5 rounded-lg transition-colors text-gray-600">
                                            {showBalance ? <Eye size={20} /> : <EyeOff size={20} />}
                                        </button>
                                    </div>
                                    <div className="flex items-center gap-3 mt-4">
                                        <div className="px-3 py-1 bg-trade-green/10 border border-trade-green/20 rounded-lg text-trade-green text-[10px] font-black uppercase">
                                            Günlük KÂR: +%2.4
                                        </div>
                                        <div className="px-3 py-1 bg-white/5 border border-white/10 rounded-lg text-gray-500 text-[10px] font-black uppercase">
                                            Aktif Botlar: 4/12
                                        </div>
                                    </div>
                                </div>
                                <div className="flex flex-col gap-3 justify-end">
                                    <button className="px-8 py-3 bg-binance-yellow text-black font-black uppercase text-xs tracking-widest rounded-xl shadow-[0_0_20px_rgba(243,186,47,0.3)] hover:scale-105 transition-all">
                                        Yeni Bot Konuşlandır
                                    </button>
                                    <button className="px-8 py-3 bg-white/5 border border-white/10 text-white font-black uppercase text-xs tracking-widest rounded-xl hover:bg-white/10 transition-all">
                                        Sistem Tanılama
                                    </button>
                                </div>
                            </div>
                        </div>

                        <div className="lg:col-span-4 bg-gradient-to-br from-[#181A20] to-[#0B0E11] border border-white/5 rounded-3xl p-8 shadow-2xl flex flex-col justify-between group">
                            <div className="flex items-center justify-between mb-6">
                                <div className="text-[10px] font-black text-gray-500 uppercase tracking-widest">Global Risk Profili</div>
                                <Activity size={18} className="text-trade-green animate-pulse" />
                            </div>
                            <div>
                                <div className="text-4xl font-black text-white mb-2">Optimal</div>
                                <p className="text-[10px] text-gray-500 font-mono italic">"Nöral ağlar mevcut işlem oturumunda nominal entropi raporluyor."</p>
                            </div>
                            <div className="mt-8 space-y-4">
                                <div className="flex justify-between items-end">
                                    <span className="text-[10px] text-gray-400 uppercase font-black">Verimlilik</span>
                                    <span className="text-xl font-black text-binance-yellow">%98.4</span>
                                </div>
                                <div className="w-full h-1.5 bg-gray-800 rounded-full overflow-hidden">
                                    <div className="h-full bg-gradient-to-r from-binance-yellow to-orange-550 rounded-full" style={{ width: '98.4%' }}></div>
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Filter & Search */}
                    <div className="flex flex-col md:flex-row items-center justify-between gap-6 mb-10">
                        <div className="flex bg-white/5 p-1.5 rounded-2xl border border-white/5 shadow-xl w-full md:w-auto overflow-x-auto no-scrollbar">
                            {filterTabs.map((tab: any) => (
                                <button
                                    key={tab.id}
                                    onClick={() => setActiveFilter(tab.id)}
                                    className={`px-8 py-2.5 rounded-xl text-xs font-black uppercase tracking-widest transition-all whitespace-nowrap ${activeFilter === tab.id
                                        ? "bg-binance-yellow text-black shadow-lg"
                                        : "text-gray-500 hover:text-white"
                                        }`}
                                >
                                    {tab.label}
                                </button>
                            ))}
                        </div>

                        <div className="flex items-center gap-4 w-full md:w-auto">
                            <button className="flex items-center gap-2 px-6 py-3 bg-white/5 hover:bg-white/10 border border-white/10 rounded-2xl text-xs font-black uppercase tracking-widest text-gray-400">
                                <Settings size={16} /> Genel Ayarlar
                            </button>
                        </div>
                    </div>

                    {/* Bot Grid */}
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6 mb-12">
                        {filteredBots.map((bot: TradingBotType) => {
                            const colors = COLOR_MAP[bot.color] || COLOR_MAP["yellow"];
                            const IconComponent = ICON_MAP[bot.icon] || Zap;
                            return (
                                <div
                                    key={bot.id}
                                    onClick={() => router.push(`/bots/${bot.id}`)}
                                    className={`group relative bg-[#181A20] border ${colors.borderColor} rounded-3xl p-6 cursor-pointer hover:border-white/20 transition-all ${colors.glow} ${!bot.enabled ? 'opacity-40 grayscale pointer-events-none' : ''}`}
                                >
                                    <div className="flex items-center justify-between mb-6">
                                        <div className={`p-3 rounded-2xl ${colors.bgColor} ${colors.color}`}>
                                            <IconComponent size={24} />
                                        </div>
                                        <div className="flex flex-col items-end">
                                            <div className="text-[9px] text-gray-600 font-black uppercase tracking-tighter">Durum</div>
                                            {bot.enabled ? (
                                                <div className="flex items-center gap-1.5">
                                                    <div className="w-1.5 h-1.5 bg-trade-green rounded-full shadow-[0_0_5px_#05D572]" />
                                                    <span className="text-[10px] text-trade-green font-black uppercase">Aktif</span>
                                                </div>
                                            ) : (
                                                <span className="text-[10px] text-gray-500 font-black uppercase tracking-tighter">Kapalı</span>
                                            )}
                                        </div>
                                    </div>
                                    <h3 className="text-lg font-black text-white mb-2 uppercase tracking-tight">{bot.name}</h3>
                                    <p className="text-xs text-gray-500 leading-relaxed mb-6 font-medium">
                                        {bot.description}
                                    </p>

                                    <div className="pt-6 border-t border-white/5 flex items-center justify-between">
                                        <div className="flex gap-2">
                                            <div className="px-2 py-1 bg-white/5 border border-white/10 rounded text-[9px] font-black text-gray-400">125X</div>
                                            <div className="px-2 py-1 bg-white/5 border border-white/10 rounded text-[9px] font-black text-gray-400 uppercase">Scalp</div>
                                        </div>
                                        <button className={`w-8 h-8 flex items-center justify-center rounded-lg transition-all ${bot.enabled ? 'bg-binance-yellow text-black shadow-lg scale-0 group-hover:scale-100 opacity-0 group-hover:opacity-100 uppercase font-black text-[10px]' : 'bg-white/5 text-gray-600 cursor-not-allowed'}`}>
                                            <Play size={14} fill="currentColor" />
                                        </button>
                                    </div>
                                </div>
                            );
                        })}
                    </div>

                    {/* Sovereign AI Bot Section */}
                    <div className="mt-16">
                        <div className="flex items-center gap-4 mb-8">
                            <div className="w-1 h-8 bg-purple-500 rounded-full shadow-[0_0_10px_#A855F7]" />
                            <h2 className="text-2xl font-black uppercase tracking-tight">Sovereign Nöral Çekirdek</h2>
                        </div>

                        <div
                            onClick={() => router.push("/dashboard/settings")}
                            className="group relative bg-[#181A20] border border-purple-500/30 rounded-[2.5rem] p-1 shadow-[0_0_50px_rgba(168,85,247,0.1)] cursor-pointer overflow-hidden"
                        >
                            <div className="absolute inset-x-0 bottom-0 h-px bg-gradient-to-r from-transparent via-purple-500 to-transparent opacity-50" />
                            <div className="bg-gradient-to-br from-[#181A20] to-[#0B0E11] rounded-[2.4rem] p-10 flex flex-col lg:flex-row items-center justify-between gap-12">
                                <div className="flex items-center gap-10 flex-1">
                                    <div className="relative">
                                        <div className="absolute -inset-4 bg-purple-500/20 rounded-3xl blur-2xl animate-pulse" />
                                        <div className="w-24 h-24 rounded-3xl bg-gradient-to-br from-purple-600 to-blue-600 flex items-center justify-center shadow-2xl relative border border-white/10">
                                            <Zap size={48} className="text-white" />
                                        </div>
                                        <div className="absolute -bottom-2 -right-2 w-10 h-10 bg-binance-yellow rounded-2xl flex items-center justify-center border-4 border-[#121418] shadow-lg">
                                            <Zap size={16} fill="black" className="text-black" />
                                        </div>
                                    </div>
                                    <div className="space-y-3">
                                        <div className="flex items-center gap-3">
                                            <h3 className="text-3xl font-black text-white uppercase tracking-tighter">Lifecycle Sovereign AI</h3>
                                            <div className="px-3 py-1 bg-white/5 border border-purple-500/30 rounded-full text-[9px] font-black text-purple-400 uppercase tracking-widest">Kuantum Motoru</div>
                                        </div>
                                        <p className="text-gray-400 max-w-xl text-sm leading-relaxed font-medium">
                                            Zirve işlem altyapımız. 2000+ parite genelinde her 100ms'de 40+ nöral katman taranmaktadır.
                                            Otonom likidite algılama, emir akışı parçalama analizi ve sıfır gecikmeli yürütme geçidi.
                                        </p>
                                        <div className="flex gap-6 pt-4">
                                            <div>
                                                <div className="text-[10px] text-gray-500 uppercase font-black mb-1">Başarı Oranı</div>
                                                <div className="text-xl font-black text-trade-green font-mono">92.4%</div>
                                            </div>
                                            <div>
                                                <div className="text-[10px] text-gray-500 uppercase font-black mb-1">Ort. Yürütme</div>
                                                <div className="text-xl font-black text-white font-mono">1.2ms</div>
                                            </div>
                                            <div>
                                                <div className="text-[10px] text-gray-500 uppercase font-black mb-1">Risk Koruması</div>
                                                <div className="text-xl font-black text-blue-400 font-mono">DNA-001</div>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                <div className="flex flex-col gap-4 w-full lg:w-72">
                                    <button className="w-full py-5 bg-gradient-to-r from-purple-600 to-indigo-600 text-white font-black uppercase text-xs tracking-[0.2em] rounded-2xl shadow-xl hover:scale-105 transition-all flex items-center justify-center gap-3">
                                        <Play size={16} fill="white" /> YZ Başlat
                                    </button>
                                    <button className="w-full py-5 bg-white/5 border border-white/10 text-gray-400 font-black uppercase text-xs tracking-[0.2em] rounded-2xl hover:bg-white/10 transition-all flex items-center justify-center gap-3">
                                        <Settings size={16} /> Gelişmiş Matris
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </main>
            </div>
        </div>
    );
}
