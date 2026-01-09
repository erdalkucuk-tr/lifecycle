"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    Zap, Shield, Crown, BarChart3, Activity,
    Terminal as TerminalIcon, RefreshCw, Menu
} from "lucide-react";

// Components
import BotControlPanel from "@/components/BotControlPanel";
import ActiveTradesWidget from "@/components/ActiveTradesWidget";
import TradeHistoryWidget from "@/components/TradeHistoryWidget";
import { ChartComponent } from "@/components/ChartComponent";
import { useSidebar } from "@/providers/SidebarProvider";
import NavigationSidebar from "@/components/NavigationSidebar";

export default function TradingTerminalPage() {
    const { user, isLoading: authLoading, isAuthenticated } = useAuth();
    const {
        isConnected, setBotSettings,
        setBotRunning, setMarketType, setBalance,
        subscribe
    } = useStore();
    const { sendCommand } = useBackendWebSocket();
    const { toggleSidebar } = useSidebar();
    const router = useRouter();
    const [initializing, setInitializing] = useState(true);
    const [chartData, setChartData] = useState<any[]>([]);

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
        } catch (error) {
            // console.error("Failed to load chart data:", error);

        }
    };

    // Initial state fetch
    useEffect(() => {
        if (isConnected) {
            subscribe(['BTCUSDT']);
            loadChartData('BTCUSDT'); // Load chart data

            sendCommand("GET_STATE", {})
                .then((state: any) => {
                    if (state) {
                        if (state.botSettings) setBotSettings(state.botSettings);
                        if (state.bot_running !== undefined) setBotRunning(state.bot_running);
                        if (state.marketType) setMarketType(state.marketType);
                        if (state.balance !== undefined) setBalance(state.balance);
                    }
                    setInitializing(false);
                })
                .catch(() => {
                    setInitializing(false);
                });
        }
    }, [isConnected, subscribe, sendCommand, setBotSettings, setBotRunning, setMarketType, setBalance]);

    // Auth check
    useEffect(() => {
        if (!authLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [authLoading, isAuthenticated, router]);

    const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

    if (authLoading || initializing) {
        return (
            <div className="min-h-screen bg-[#0B0E11] flex flex-col items-center justify-center gap-6">
                <div className="relative">
                    <div className="w-24 h-24 border-4 border-binance-yellow/20 rounded-full animate-spin border-t-binance-yellow shadow-[0_0_30px_rgba(243,186,47,0.1)]" />
                    <Zap className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 text-binance-yellow animate-pulse" size={32} />
                </div>
                <div className="flex flex-col items-center gap-2">
                    <h2 className="text-white font-black uppercase tracking-[0.3em] text-sm text-center">Lifecycle Sovereign Terminal</h2>
                    <p className="text-[10px] text-gray-600 font-mono uppercase animate-pulse">Kozmik Çekirdek Bağlanıyor...</p>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-[#0B0E11] text-white flex overflow-hidden">
            <NavigationSidebar mobileOpen={isMobileMenuOpen} setMobileOpen={setIsMobileMenuOpen} />

            <div className="flex-1 lg:ml-64 flex flex-col h-screen overflow-hidden">
                {/* Top Navigation Bar */}
                <header className="sticky top-0 z-30 bg-[#0B0E11]/80 backdrop-blur-md border-b border-white/5 h-16 shrink-0 transition-all duration-300">
                    <div className="h-full px-4 lg:px-6 flex items-center justify-between">
                        <div className="flex items-center gap-4">
                            <button
                                onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
                                className="lg:hidden bg-white/5 hover:bg-white/10 p-2 rounded-lg border border-white/5 hover:border-white/10 transition-all text-gray-400 hover:text-white"
                            >
                                <Menu size={20} />
                            </button>

                            <div className="flex items-center gap-3">
                                <div className="w-8 h-8 bg-binance-yellow rounded-lg flex items-center justify-center shadow-[0_0_15px_rgba(243,186,47,0.15)] group-hover:scale-110 transition-transform">
                                    <TerminalIcon className="w-4 h-4 text-black" />
                                </div>
                                <div className="leading-tight">
                                    <h1 className="text-sm font-black tracking-tight uppercase">TERMINAL</h1>
                                    <div className="flex items-center gap-1.5">
                                        <div className={`w-1.5 h-1.5 rounded-full ${isConnected ? 'bg-trade-green animate-pulse' : 'bg-trade-red'}`} />
                                        <span className={`text-[9px] font-bold uppercase ${isConnected ? 'text-trade-green' : 'text-trade-red'}`}>
                                            {isConnected ? 'ONLINE' : 'OFFLINE'}
                                        </span>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Right Side items */}
                        <div className="hidden lg:flex items-center gap-6">
                            <div className="flex items-center gap-4 px-4 py-1.5 bg-white/5 rounded-full border border-white/5">
                                <div className="flex items-center gap-2">
                                    <span className="text-[10px] text-gray-500 font-bold uppercase">Gecikme</span>
                                    <span className="text-xs text-trade-green font-mono font-bold">0.8ms</span>
                                </div>
                                <div className="w-px h-3 bg-white/10" />
                                <div className="flex items-center gap-2">
                                    <Activity size={12} className="text-binance-yellow" />
                                    <span className="text-[10px] text-white font-bold uppercase">Çekirdek Aktif</span>
                                </div>
                            </div>

                            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-binance-yellow/10 border border-binance-yellow/20 text-binance-yellow">
                                <Crown size={14} />
                                <span className="text-[10px] font-black uppercase tracking-wide">
                                    GERÇEK HESAP
                                </span>
                            </div>
                        </div>
                    </div>
                </header>

                <main className="p-8 lg:p-12 overflow-y-auto flex-1 custom-scrollbar">
                    <div className="max-w-[1920px] mx-auto space-y-12">

                        {/* Top Section: Control & Chart */}
                        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
                            {/* Left: Component Control */}
                            <div className="lg:col-span-12 xl:col-span-5 space-y-8">
                                <BotControlPanel />

                                {/* Performance Mini-Widget */}
                                <div className="bg-[#181A20] border border-white/5 rounded-[2.5rem] p-8 flex justify-between items-center group hover:border-white/10 transition-colors">
                                    <div className="space-y-4">
                                        <div className="text-[10px] text-gray-500 font-black uppercase tracking-widest flex items-center gap-2">
                                            <BarChart3 size={12} className="text-blue-400" /> HAFTALIK PERFORMANS
                                        </div>
                                        <div className="flex items-baseline gap-2">
                                            <span className="text-3xl font-black text-white">+12.4</span>
                                            <span className="text-sm font-black text-trade-green">%</span>
                                        </div>
                                    </div>
                                    <div className="h-16 w-32 bg-white/5 rounded-2xl flex items-center justify-center border border-white/5 relative overflow-hidden">
                                        <div className="absolute inset-x-2 bottom-4 top-8 flex items-end gap-1 px-2">
                                            {[40, 60, 30, 80, 50, 90, 70].map((h, i) => (
                                                <div key={i} className="flex-1 bg-trade-green/30 rounded-t-sm" style={{ height: `${h}%` }} />
                                            ))}
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Right: Real-time Chart */}
                            <div className="lg:col-span-12 xl:col-span-7 h-[650px] bg-[#181A20] border border-white/5 rounded-[2.5rem] p-1 flex flex-col shadow-2xl overflow-hidden">
                                <div className="flex-1 rounded-[2.3rem] overflow-hidden border border-white/5 bg-black/40">
                                    <ChartComponent symbol="BTCUSDT" data={chartData} />
                                </div>
                            </div>
                        </div>

                        {/* Middle Section: Active Data */}
                        <div className="space-y-8">
                            <div className="flex items-center gap-4">
                                <div className="w-1 h-8 bg-binance-yellow rounded-full shadow-[0_0_10px_#F3BA2F]" />
                                <h2 className="text-2xl font-black uppercase tracking-tight">CANLI EMİR VE POZİSYONLAR</h2>
                            </div>
                            <ActiveTradesWidget />
                        </div>

                        {/* Bottom Section: History */}
                        <div className="space-y-8 pb-12">
                            <div className="flex items-center gap-4">
                                <div className="w-1 h-8 bg-blue-500 rounded-full shadow-[0_0_10px_#3B82F6]" />
                                <h2 className="text-2xl font-black uppercase tracking-tight">ARŞİV VE DENETİM</h2>
                            </div>
                            <TradeHistoryWidget />
                        </div>

                    </div>
                </main>
            </div>
        </div>
    );
}
