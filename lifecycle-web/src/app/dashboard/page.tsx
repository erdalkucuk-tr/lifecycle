"use client";

export const dynamic = "force-dynamic";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import ActiveTradesWidget from "@/components/ActiveTradesWidget";
import WalletWidget from "@/components/WalletWidget";
import {
    Loader2, Menu, Zap, Lock, RefreshCw,
    Play, Square, Crown, Shield, LogIn, Wallet
} from "lucide-react";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { useSidebar } from "@/providers/SidebarProvider";

export default function DashboardPage() {
    const { user, isLoading: authLoading, isAuthenticated, isApproved, token } = useAuth();
    const { botRunning, setBotRunning, sovereignState, hasApiKeys, setHasApiKeys, isConnected, balance, binanceConnected } = useStore();
    const router = useRouter();
    const { sendCommand, connected } = useBackendWebSocket();
    const { toggleSidebar } = useSidebar();

    const [isBotLoading, setIsBotLoading] = useState(false);

    useEffect(() => {
        if (connected && isAuthenticated) {
            sendCommand("GET_STATE", {}).then((data: any) => {
                if (data && data.type === 'STATE_SNAPSHOT') {
                    if (data.bot_running !== undefined) {
                        setBotRunning(data.bot_running);
                    }
                }
            }).catch(() => { });
        }
    }, [connected, isAuthenticated, sendCommand]);

    useEffect(() => {
        if (!authLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [authLoading, isAuthenticated, router]);

    useEffect(() => {
        if (!authLoading && isAuthenticated) {
            sendCommand("SET_ACCOUNT_MODE", { mode: "LIVE" }).catch(() => { });
        }
    }, [authLoading, isAuthenticated, sendCommand]);

    const isLiveMode = true;

    const handleBotToggle = async () => {
        setIsBotLoading(true);
        try {
            if (botRunning) {
                await sendCommand("STOP_BOT", {});
                setBotRunning(false);
            } else {
                await sendCommand("START_BOT", {});
                setBotRunning(true);
            }
        } catch (e: any) {
            alert("Bot islemi basarisiz: " + e.message);
        } finally {
            setIsBotLoading(false);
        }
    };

    useEffect(() => {
        if (!authLoading && isAuthenticated && !isApproved) {
            router.push("/pending");
        }
    }, [authLoading, isAuthenticated, isApproved, router]);

    useEffect(() => {
        if (isConnected && isLiveMode) {
            sendCommand<{ has_keys: boolean }>("GET_KEY_STATUS", {})
                .then(data => {
                    if (data?.has_keys !== undefined) {
                        setHasApiKeys(data.has_keys);
                    }
                })
                .catch(() => { });
        }
    }, [isConnected, isLiveMode, sendCommand, setHasApiKeys]);

    const [systemHealth, setSystemHealth] = useState<{
        api: "healthy" | "unhealthy" | "loading";
        database: "healthy" | "unhealthy" | "loading";
        redis: "healthy" | "unhealthy" | "loading";
        executor: "healthy" | "unhealthy" | "loading";
        binance: "healthy" | "unhealthy" | "loading" | "warning";
        analysis: "healthy" | "unhealthy" | "loading";
        scheduler: "healthy" | "unhealthy" | "loading";
    }>({
        api: "loading",
        database: "loading",
        redis: "loading",
        executor: "loading",
        binance: "loading",
        analysis: "loading",
        scheduler: "loading"
    });

    const [banStatus, setBanStatus] = useState<{
        is_banned: boolean;
        status: string;
        ban_end_local?: string;
        remaining_seconds?: number;
        last_ban_end?: string;
        message?: string;
    }>({
        is_banned: false,
        status: "loading"
    });

    useEffect(() => {
        const fetchHealth = async () => {
            try {
                const res = await fetch('/api/health/system');
                if (res.ok) {
                    const data = await res.json();
                    setSystemHealth({
                        api: data.api?.status || "unhealthy",
                        database: data.database?.status || "unhealthy",
                        redis: data.redis?.status || "unhealthy",
                        executor: data.executor?.status || "unhealthy",
                        binance: data.binance?.status || "unhealthy",
                        analysis: data.analysis?.status || "unhealthy",
                        scheduler: data.scheduler?.status || "unhealthy"
                    });
                } else {
                    setSystemHealth({ api: "unhealthy", database: "unhealthy", redis: "unhealthy", executor: "unhealthy", binance: "unhealthy", analysis: "unhealthy", scheduler: "unhealthy" });
                }
            } catch (e) {
                setSystemHealth({ api: "unhealthy", database: "unhealthy", redis: "unhealthy", executor: "unhealthy", binance: "unhealthy", analysis: "unhealthy", scheduler: "unhealthy" });
            }
        };
        fetchHealth();
        const interval = setInterval(fetchHealth, 15000);
        return () => clearInterval(interval);
    }, []);

    useEffect(() => {
        const fetchBanStatus = async () => {
            try {
                const res = await fetch('/api/health/ban-status');
                if (res.ok) {
                    const data = await res.json();
                    setBanStatus(data);
                }
            } catch (e) {
                setBanStatus({ is_banned: false, status: "error" });
            }
        };
        fetchBanStatus();
        const interval = setInterval(fetchBanStatus, 5000);
        return () => clearInterval(interval);
    }, []);

    const StatusIndicator = ({ label, status, tooltip }: { label: string, status: "healthy" | "unhealthy" | "loading" | "warning", tooltip?: string }) => {
        const colors = {
            healthy: { bg: "bg-green-500/10", border: "border-green-500/20", dot: "bg-green-500", text: "text-green-400" },
            unhealthy: { bg: "bg-red-500/10", border: "border-red-500/20", dot: "bg-red-500", text: "text-red-400" },
            loading: { bg: "bg-yellow-500/10", border: "border-yellow-500/20", dot: "bg-yellow-500 animate-pulse", text: "text-yellow-400" },
            warning: { bg: "bg-orange-500/10", border: "border-orange-500/20", dot: "bg-orange-500", text: "text-orange-400" }
        };
        const current = colors[status] || colors.loading;
        return (
            <div className={`flex items-center gap-3 px-4 py-2 rounded-xl border ${current.bg} ${current.border} transition-all duration-300`} title={tooltip}>
                <div className="relative flex h-2.5 w-2.5">
                    <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${current.dot}`}></span>
                    <span className={`relative inline-flex rounded-full h-2.5 w-2.5 ${current.dot}`}></span>
                </div>
                <div>
                    <div className="text-[10px] uppercase font-bold tracking-wider text-gray-500">{label}</div>
                    <div className={`text-xs font-black ${current.text} uppercase tracking-tight`}>
                        {status === "healthy" ? "AKTIF" : status === "unhealthy" ? "KESINTI" : status === "loading" ? "BAGLANIYOR" : "UYARI"}
                    </div>
                </div>
            </div>
        );
    };

    const BanStatusIndicator = () => {
        const isBanned = banStatus.is_banned;
        const colors = isBanned
            ? { bg: "bg-red-500/10", border: "border-red-500/20", dot: "bg-red-500", text: "text-red-400" }
            : { bg: "bg-green-500/10", border: "border-green-500/20", dot: "bg-green-500", text: "text-green-400" };
        let timeDisplay = "";
        if (isBanned && banStatus.ban_end_local) {
            timeDisplay = `BAN → ${banStatus.ban_end_local}`;
        } else if (banStatus.last_ban_end) {
            timeDisplay = `${banStatus.last_ban_end} → ∞`;
        } else {
            timeDisplay = "∞";
        }
        return (
            <div className={`flex items-center gap-3 px-4 py-2 rounded-xl border ${colors.bg} ${colors.border} transition-all duration-300 min-w-[140px]`} title={banStatus.message || (isBanned ? "IP Banned by Binance" : "No active ban")}>
                <div className="relative flex h-2.5 w-2.5">
                    <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${colors.dot}`}></span>
                    <span className={`relative inline-flex rounded-full h-2.5 w-2.5 ${colors.dot}`}></span>
                </div>
                <div>
                    <div className="text-[10px] uppercase font-bold tracking-wider text-gray-500">IP BAN</div>
                    <div className={`text-xs font-black ${colors.text} uppercase tracking-tight font-mono`}>
                        {isBanned ? "BANLANDI" : timeDisplay}
                    </div>
                    {isBanned && banStatus.remaining_seconds && (
                        <div className="text-[9px] text-gray-500 font-mono">
                            {Math.floor(banStatus.remaining_seconds / 60)}dk {banStatus.remaining_seconds % 60}sn kaldi
                        </div>
                    )}
                </div>
            </div>
        );
    };

    if (authLoading) {
        return (
            <div className="min-h-screen bg-[#0B0E11] flex items-center justify-center">
                <Loader2 className="w-12 h-12 text-binance-yellow animate-spin" />
            </div>
        );
    }

    return (
        <div className="flex-1 flex flex-col h-screen overflow-hidden">
            <header className="sticky top-0 z-30 bg-[#0B0E11]/80 backdrop-blur-xl border-b border-white/5 h-20 flex items-center justify-between px-8 shrink-0">
                <div className="flex items-center gap-4">
                    <button onClick={toggleSidebar} className="lg:hidden p-2 hover:bg-white/5 rounded-lg transition-colors text-white">
                        <Menu size={24} />
                    </button>
                    <h2 className="text-sm font-black uppercase tracking-[0.2em] text-gray-500 hidden sm:block">Gorev Kontrol Merkezi</h2>
                </div>
                <div className="flex items-center gap-6">
                    <div className="hidden lg:flex items-center gap-2 px-3 py-1.5 rounded-full border bg-binance-yellow/10 border-binance-yellow/20">
                        <Crown size={14} className="text-binance-yellow" />
                        <span className="text-[10px] font-bold tracking-wider uppercase text-binance-yellow">CANLI MOD</span>
                    </div>
                    <button onClick={handleBotToggle} disabled={isBotLoading}
                        className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-black tracking-widest uppercase transition-all shadow-lg border hover:scale-105 active:scale-95 ${botRunning ? "bg-trade-red/10 text-trade-red border-trade-red/20 hover:bg-trade-red/20" : "bg-trade-green/10 text-trade-green border-trade-green/20 hover:bg-trade-green/20"}`}>
                        {isBotLoading ? <RefreshCw size={14} className="animate-spin" /> : botRunning ? <Square size={14} /> : <Play size={14} />}
                        {botRunning ? "Bot Durdur" : "Bot Baslat"}
                    </button>
                    <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full border ${systemHealth.scheduler === 'healthy' ? "bg-green-500/10 border-green-500/20" : "bg-red-500/10 border-red-500/20"}`} title="Backend Autonomous Mind Status">
                        <div className="relative flex h-2 w-2">
                            <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${systemHealth.scheduler === 'healthy' ? "bg-green-500" : "bg-red-500"}`}></span>
                            <span className={`relative inline-flex rounded-full h-2 w-2 ${systemHealth.scheduler === 'healthy' ? "bg-green-500" : "bg-red-500"}`}></span>
                        </div>
                        <span className={`text-[9px] font-black tracking-widest uppercase ${systemHealth.scheduler === 'healthy' ? "text-green-400" : "text-red-400"}`}>OTONOM AG</span>
                    </div>
                    <div className="flex items-center gap-3 pl-6 border-l border-white/5">
                        {isAuthenticated ? (
                            <>
                                <div className="text-right hidden md:block">
                                    <div className="text-xs font-black text-white uppercase tracking-tight">{user?.name || "Operator"}</div>
                                    <div className="text-[10px] text-gray-600 font-bold uppercase tracking-widest">{user?.role} Erisimi</div>
                                </div>
                                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#1F2329] to-[#0B0E11] border border-white/10 flex items-center justify-center">
                                    <span className="text-xs font-black text-binance-yellow">{(user?.name?.[0] || "U").toUpperCase()}</span>
                                </div>
                            </>
                        ) : (
                            <button onClick={() => router.push("/login")}
                                className="flex items-center gap-2 px-4 py-2 bg-binance-yellow/10 text-binance-yellow border border-binance-yellow/20 rounded-xl text-xs font-black tracking-widest uppercase hover:bg-binance-yellow/20 transition-all">
                                <LogIn size={14} /> Giris Yap
                            </button>
                        )}
                    </div>
                </div>
            </header>

            <main className="flex-1 p-8 lg:p-12 overflow-y-auto custom-scrollbar">
                <div className="max-w-7xl mx-auto space-y-8 pb-12">
                    <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-4">
                        <StatusIndicator label="API Sunucusu" status={systemHealth.api} />
                        <StatusIndicator label="WebSocket Agi" status={isConnected ? "healthy" : "unhealthy"} tooltip="Canli Veri Akisi" />
                        <StatusIndicator label="Veritabani" status={systemHealth.database} tooltip="PostgreSQL" />
                        <StatusIndicator label="Redis Onbellek" status={systemHealth.redis} />
                        <StatusIndicator label="Analiz Motoru" status={systemHealth.analysis} tooltip="AI Sinyal Uretici" />
                        <StatusIndicator label="Binance API" status={systemHealth.binance} tooltip={binanceConnected ? "Binance Bagli" : "Baglanti Kontrol Ediliyor"} />
                        <BanStatusIndicator />
                    </div>

                    <div className="mt-8">
                        <ActiveTradesWidget />
                    </div>

                    <div className="mt-8">
                        <WalletWidget />
                    </div>
                </div>
            </main>
        </div>
    );
}
