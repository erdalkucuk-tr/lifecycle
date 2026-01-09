"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    Zap, Activity, LayoutDashboard,
    Settings as SettingsIcon, ShieldCheck,
    ArrowUpRight, ArrowDownLeft, TrendingUp,
    Play, Square, Cpu, BarChart3, LineChart, Flame
} from "lucide-react";
import NavigationSidebar from "@/components/NavigationSidebar";
import BotControlPanel from "@/components/BotControlPanel";
import ActiveTradesWidget from "@/components/ActiveTradesWidget";
import TradeHistoryWidget from "@/components/TradeHistoryWidget";
import { ChartComponent } from "@/components/ChartComponent";

export default function FuturesBotPage() {
    const { user, isLoading: authLoading, isAuthenticated } = useAuth();
    const {
        isConnected, setBotSettings,
        setBotRunning, setMarketType, setBalance,
        botRunning, balance, subscribe
    } = useStore();
    const { sendCommand } = useBackendWebSocket();
    const router = useRouter();
    const [initializing, setInitializing] = useState(true);
    const [chartData, setChartData] = useState<any[]>([]);
    const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

    // Fetch chart data
    const loadChartData = async (symbol: string = "BTCUSDT") => {
        try {
            const response = await sendCommand("GET_KLINES", {
                symbol,
                interval: "1h",
                limit: 100
            });

            if (response?.data && Array.isArray(response.data)) {
                setChartData(response.data);
            }
        } catch (error) { }
    };

    useEffect(() => {
        if (isConnected) {
            subscribe(['BTCUSDT']);
            loadChartData('BTCUSDT');

            sendCommand("GET_STATE", {})
                .then((state: any) => {
                    if (state) {
                        if (state.botSettings) setBotSettings(state.botSettings);
                        if (state.bot_running !== undefined) setBotRunning(state.bot_running);
                        setMarketType("FUTURES");
                        if (state.balance !== undefined) setBalance(state.balance);
                    }
                    setInitializing(false);
                })
                .catch(() => setInitializing(false));
        }
    }, [isConnected]);

    useEffect(() => {
        if (!authLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [authLoading, isAuthenticated, router]);

    if (authLoading || initializing) {
        return (
            <div className="min-h-screen bg-[#0B0E11] flex flex-col items-center justify-center gap-6">
                <div className="w-16 h-16 border-4 border-trade-red/20 border-t-trade-red rounded-full animate-spin" />
                <p className="text-gray-500 font-mono text-[10px] uppercase tracking-[0.3em]">Vadeli Robotu Hazırlanıyor...</p>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-[#0B0E11] text-white flex overflow-hidden">
            <NavigationSidebar mobileOpen={isMobileMenuOpen} setMobileOpen={setIsMobileMenuOpen} />

            <div className="flex-1 lg:ml-64 flex flex-col h-screen overflow-hidden">
                {/* Bot Header */}
                <header className="h-20 border-b border-white/5 flex items-center justify-between px-8 bg-[#0B0E11]/50 backdrop-blur-xl z-20">
                    <div className="flex items-center gap-4">
                        <div className={`p-3 rounded-2xl ${botRunning ? 'bg-trade-red/10 text-trade-red animate-pulse' : 'bg-gray-800 text-gray-500'} border border-white/5`}>
                            <Flame size={24} />
                        </div>
                        <div>
                            <h1 className="text-xl font-black uppercase tracking-tight">Vadeli (Futures) Otomatizasyonu</h1>
                            <div className="flex items-center gap-2">
                                <span className={`w-2 h-2 rounded-full ${isConnected ? 'bg-trade-green' : 'bg-trade-red'}`} />
                                <span className="text-[10px] font-bold text-gray-500 uppercase tracking-widest">
                                    {isConnected ? 'Sistem Çevrimiçi' : 'Bağlantı Yok'}
                                </span>
                            </div>
                        </div>
                    </div>

                    <div className="flex items-center gap-6">
                        <div className="text-right">
                            <div className="text-[9px] text-gray-500 font-black uppercase tracking-[0.2em] mb-1">Futures Bakiye</div>
                            <div className="text-xl font-mono font-black text-trade-red">
                                {Number(balance).toLocaleString()} <span className="text-xs">USDT</span>
                            </div>
                        </div>
                        <div className="h-10 w-px bg-white/5" />
                        <button className="p-3 bg-white/5 hover:bg-white/10 rounded-xl border border-white/5 transition-all text-gray-400 hover:text-white">
                            <SettingsIcon size={20} />
                        </button>
                    </div>
                </header>

                <main className="flex-1 overflow-y-auto custom-scrollbar p-8">
                    <div className="max-w-[1600px] mx-auto space-y-8">
                        {/* Status Cards */}
                        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
                            <div className="bg-[#181A20] border border-white/5 p-6 rounded-[2rem] hover:border-white/10 transition-colors">
                                <div className="text-[10px] text-gray-500 font-black uppercase tracking-widest mb-4 flex items-center gap-2">
                                    <Activity size={12} className="text-trade-red" /> Kaldıraçlı Robot
                                </div>
                                <div className={`text-2xl font-black uppercase tracking-tight ${botRunning ? 'text-trade-green' : 'text-trade-red'}`}>
                                    {botRunning ? 'Aktif' : 'Durduruldu'}
                                </div>
                            </div>
                            <div className="bg-[#181A20] border border-white/5 p-6 rounded-[2rem]">
                                <div className="text-[10px] text-gray-500 font-black uppercase tracking-widest mb-4 flex items-center gap-2">
                                    <ShieldCheck size={12} className="text-blue-400" /> Likidasyon Koruması
                                </div>
                                <div className="text-2xl font-black uppercase tracking-tight text-white">
                                    Ultra-Hızlı
                                </div>
                            </div>
                            <div className="bg-[#181A20] border border-white/5 p-6 rounded-[2rem]">
                                <div className="text-[10px] text-gray-500 font-black uppercase tracking-widest mb-4 flex items-center gap-2">
                                    <LineChart size={12} className="text-trade-red" /> Modül
                                </div>
                                <div className="text-2xl font-black uppercase tracking-tight text-white">
                                    Aggressive
                                </div>
                            </div>
                            <div className="bg-[#181A20] border border-white/5 p-6 rounded-[2rem]">
                                <div className="text-[10px] text-gray-500 font-black uppercase tracking-widest mb-4 flex items-center gap-2">
                                    <Zap size={12} className="text-binance-yellow" /> Tahmini Günlük
                                </div>
                                <div className="text-2xl font-black uppercase tracking-tight text-trade-green">
                                    +%0.00
                                </div>
                            </div>
                        </div>

                        {/* Main Grid */}
                        <div className="grid grid-cols-1 xl:grid-cols-12 gap-8">
                            {/* Control Panel */}
                            <div className="xl:col-span-4 space-y-8">
                                <BotControlPanel />
                                <div className="bg-gradient-to-br from-trade-red/10 to-transparent border border-trade-red/20 p-8 rounded-[2.5rem] relative overflow-hidden group">
                                    <Flame className="absolute -right-8 -top-8 w-32 h-32 text-trade-red/5 group-hover:scale-110 transition-transform duration-700" />
                                    <h3 className="text-lg font-black uppercase tracking-tight text-trade-red mb-2">Kaldıraç Gücü</h3>
                                    <p className="text-xs text-gray-400 leading-relaxed font-medium capitalize">
                                        Vadeli robotu, piyasadaki anlık volatiliteyi kaldıraç ile birleştirerek yüksek kar hedefiyle çalışır.
                                    </p>
                                </div>
                            </div>

                            {/* Center Section: Chart & Trades */}
                            <div className="xl:col-span-8 space-y-8">
                                <div className="bg-[#181A20] border border-white/5 rounded-[2.5rem] h-[500px] p-2">
                                    <div className="w-full h-full rounded-[2.2rem] overflow-hidden bg-black/40 border border-white/5">
                                        <ChartComponent symbol="BTCUSDT" data={chartData} />
                                    </div>
                                </div>

                                <div className="space-y-6">
                                    <div className="flex items-center justify-between px-2">
                                        <h2 className="text-xl font-black uppercase tracking-tight flex items-center gap-3 text-trade-red">
                                            <div className="w-1 h-6 bg-trade-red rounded-full" />
                                            Aktif Vadeli Pozisyonlar
                                        </h2>
                                    </div>
                                    <ActiveTradesWidget />
                                </div>
                            </div>
                        </div>

                        {/* Bottom: History */}
                        <div className="space-y-6 pb-20">
                            <h2 className="text-xl font-black uppercase tracking-tight flex items-center gap-3 px-2">
                                <div className="w-1 h-6 bg-blue-500 rounded-full" />
                                Futures Otomasyon Geçmişi
                            </h2>
                            <TradeHistoryWidget />
                        </div>
                    </div>
                </main>
            </div>
        </div>
    );
}
