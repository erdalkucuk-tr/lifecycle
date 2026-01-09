"use client";

import { useAuth } from "@/providers/AuthProvider";
import { useRouter } from "next/navigation";
import { useEffect, useState, useCallback } from "react";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    Users, Shield, Activity, Database, Server, Settings,
    TrendingUp, TrendingDown, AlertTriangle, CheckCircle,
    Zap, Globe, Cpu, Radio, LogOut, BarChart3, Wallet,
    Clock, RefreshCw, Eye, Ban, UserCheck, Crown,
    DollarSign, PieChart, Layers, Terminal
} from "lucide-react";
import { API_BASE_URL } from "@/utils/endpoints";
import { toNumber } from "../../../utils/decimal";

interface SystemStats {
    total_users: number;
    active_users: number;
    pending_approvals: number;
    total_trades_24h: number;
    total_volume_24h: number;
    active_bots: number;
    cpu_usage: number;
    memory_usage: number;
    uptime: string;
}

interface UserInfo {
    id: number;
    email: string;
    name: string;
    role: string;
    is_approved: boolean;
    subscription: string;
    created_at: string;
    last_login: string;
}

interface ServiceHealth {
    name: string;
    status: "online" | "offline" | "degraded";
    latency: string;
}

export default function SuperAdminDashboard() {
    const { user, isLoading, isAuthenticated, logout, token } = useAuth();
    const router = useRouter();
    const { sendCommand, connected } = useBackendWebSocket();
    const [stats, setStats] = useState<SystemStats | null>(null);
    const [users, setUsers] = useState<UserInfo[]>([]);
    const [pendingUsers, setPendingUsers] = useState<UserInfo[]>([]);
    const [activeTab, setActiveTab] = useState<"overview" | "users" | "subscriptions" | "portfolios" | "accounting" | "rewards" | "bots" | "system">("overview");
    const [refreshing, setRefreshing] = useState(false);
    const [subscriptions, setSubscriptions] = useState<any[]>([]);
    const [portfolios, setPortfolios] = useState<any[]>([]);
    const [revenue, setRevenue] = useState<any>(null);
    const [rewardStats, setRewardStats] = useState<any>(null);
    const [referralCodes, setReferralCodes] = useState<any[]>([]);
    const [allRewards, setAllRewards] = useState<any[]>([]);
    const [services, setServices] = useState<ServiceHealth[]>([]);
    const [botStats, setBotStats] = useState<any>(null);

    // Auth check - only admin
    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        } else if (!isLoading && user?.role !== "admin") {
            router.push("/dashboard");
        }
    }, [isLoading, isAuthenticated, user, router]);

    // Fetch admin data
    const fetchAdminData = useCallback(async () => {
        if (!isAuthenticated || user?.role !== "admin" || !connected || !token) return;
        setRefreshing(true);
        try {
            // Fetch real system health from backend
            const apiBase = API_BASE_URL;

            const [statusRes, usersRes, subsRes, portfoliosRes, revenueRes, rewardStatsRes, codesRes, rewardsRes, healthRes, executorRes] = await Promise.all([
                sendCommand("GET_SYSTEM_HEALTH", {}).catch(() => ({})),
                sendCommand("ADMIN_GET_ALL_USERS", {}).catch(() => ({ users: [] })),
                sendCommand("ADMIN_GET_SUBSCRIPTIONS", {}).catch(() => ({ subscriptions: [] })),
                sendCommand("ADMIN_GET_PORTFOLIOS", {}).catch(() => ({ portfolios: [] })),
                sendCommand("ADMIN_GET_REVENUE_STATS", {}).catch(() => ({})),
                sendCommand("ADMIN_GET_REWARDS_STATS", {}).catch(() => ({})),
                sendCommand("ADMIN_GET_REFERRAL_CODES", {}).catch(() => ({ codes: [] })),
                sendCommand("ADMIN_GET_ALL_REWARDS", { limit: 50 }).catch(() => ({ rewards: [] })),
                fetch(`${apiBase}/health/detailed`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                }).then(r => r.json()).catch(() => null),
                sendCommand("GET_EXECUTOR_STATUS", {}).catch(() => ({ available: false }))
            ]);

            // Get real trade count from bot stats
            const botStatsRes = await sendCommand("GET_AI_STATS", {}).catch(() => ({}));
            const activeBots = await sendCommand("ADMIN_GET_ACTIVE_BOTS", {}).catch(() => ({ count: 0, details: {} }));

            setBotStats(activeBots.details || {});

            setStats({
                total_users: usersRes.users?.length || 0,
                active_users: usersRes.users?.filter((u: any) => u.is_approved).length || 0,
                pending_approvals: usersRes.users?.filter((u: any) => !u.is_approved).length || 0,
                total_trades_24h: botStatsRes.trades_24h || 0,
                total_volume_24h: botStatsRes.volume_24h || 0,
                active_bots: activeBots.count || 0,
                cpu_usage: healthRes?.system?.cpu_percent || statusRes?.cpu_percent || 0,
                memory_usage: healthRes?.system?.memory_percent || statusRes?.memory_percent || 0,
                uptime: healthRes?.uptime?.human || statusRes?.uptime_human || "N/A"
            });

            // Build real service status from health check
            const serviceList: ServiceHealth[] = [
                {
                    name: "Core API",
                    status: healthRes?.status === "healthy" ? "online" : "offline",
                    latency: `${healthRes?.dependencies?.database?.latency_ms || 0}ms`
                },
                {
                    name: "WebSocket Server",
                    status: connected ? "online" : "offline",
                    latency: "<10ms"
                },
                {
                    name: "Redis Cache",
                    status: healthRes?.dependencies?.redis?.status === "healthy" ? "online" : "offline",
                    latency: `${healthRes?.dependencies?.redis?.latency_ms || 0}ms`
                },
                {
                    name: "PostgreSQL",
                    status: healthRes?.dependencies?.database?.status === "healthy" ? "online" : "offline",
                    latency: `${healthRes?.dependencies?.database?.latency_ms || 0}ms`
                },
                {
                    name: "Rust Executor",
                    status: executorRes.available ? "online" : "offline",
                    latency: `${executorRes.avg_latency_ms || 0}ms`
                },
                {
                    name: "TimescaleDB",
                    status: healthRes?.dependencies?.timescaledb?.status?.includes("healthy") ? "online" : "offline",
                    latency: "N/A"
                }
            ];
            setServices(serviceList);

            setUsers(usersRes.users || []);
            setPendingUsers(usersRes.users?.filter((u: any) => !u.is_approved) || []);
            setSubscriptions(subsRes.subscriptions || []);
            setPortfolios(portfoliosRes.portfolios || []);
            setRevenue(revenueRes);
            setRewardStats(rewardStatsRes);
            setReferralCodes(codesRes.codes || []);
            setAllRewards(rewardsRes.rewards || []);
        } catch (e) {
            // console.error("Admin data fetch error:", e);

        } finally {
            setRefreshing(false);
        }
    }, [isAuthenticated, user?.role, sendCommand, connected, token]);

    // Fetch on connect
    useEffect(() => {
        fetchAdminData();
    }, [fetchAdminData]);


    const approveUser = async (userId: number) => {
        try {
            await sendCommand("ADMIN_APPROVE_USER", { user_id: userId });
            fetchAdminData();
        } catch (e) {
            // console.error("Approve error:", e);

        }
    };

    if (isLoading || !isAuthenticated || user?.role !== "admin") {
        return (
            <div className="h-screen bg-[#0a0a0f] flex items-center justify-center">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-yellow-500"></div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-[#0a0a0f] text-white">
            {/* Header */}
            <header className="fixed top-0 w-full z-50 bg-[#0a0a0f]/90 backdrop-blur-xl border-b border-yellow-500/20">
                <div className="max-w-7xl mx-auto px-6 py-4 flex justify-between items-center">
                    <div className="flex items-center gap-4">
                        <div className="flex items-center gap-2">
                            <div className="w-10 h-10 bg-gradient-to-br from-yellow-400 to-amber-600 rounded-xl flex items-center justify-center">
                                <Crown className="w-6 h-6 text-black" />
                            </div>
                            <div>
                                <span className="text-xl font-bold text-yellow-400">YÖNETİM PANELİ</span>
                                <p className="text-xs text-gray-500">Lifecycle Kontrol Merkezi</p>
                            </div>
                        </div>
                    </div>

                    <div className="flex items-center gap-4">
                        <button
                            onClick={fetchAdminData}
                            className={`p-2 rounded-lg bg-white/5 hover:bg-white/10 transition-colors ${refreshing ? 'animate-spin' : ''}`}
                        >
                            <RefreshCw className="w-5 h-5 text-gray-400" />
                        </button>
                        <div className="text-right">
                            <p className="text-sm font-bold text-white">{user?.name}</p>
                            <p className="text-xs text-yellow-400">{user?.email}</p>
                        </div>
                        <button
                            onClick={logout}
                            className="p-2 rounded-lg bg-red-500/10 hover:bg-red-500/20 transition-colors"
                        >
                            <LogOut className="w-5 h-5 text-red-400" />
                        </button>
                    </div>
                </div>
            </header>

            {/* Main Content */}
            <main className="pt-24 pb-8 px-6">
                <div className="max-w-7xl mx-auto">

                    {/* Tab Navigation */}
                    <div className="flex gap-2 mb-8 overflow-x-auto pb-2">
                        {[
                            { id: "overview", label: "Genel Bakış", icon: PieChart },
                            { id: "users", label: "Users", icon: Users },
                            { id: "subscriptions", label: "Abonelikler", icon: DollarSign },
                            { id: "portfolios", label: "Portföyler", icon: Wallet },
                            { id: "accounting", label: "Muhasebe", icon: BarChart3 },
                            { id: "rewards", label: "Ödüller", icon: Crown },
                            { id: "bots", label: "Bot Yönetimi", icon: Zap },
                            { id: "system", label: "Sistem", icon: Server }
                        ].map((tab, idx) => (
                            <button key={tab.id}
                                onClick={() => setActiveTab(tab.id as any)}
                                className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all whitespace-nowrap ${activeTab === tab.id
                                    ? 'bg-yellow-500 text-black'
                                    : 'bg-white/5 text-gray-400 hover:bg-white/10'
                                    }`}
                            >
                                <tab.icon className="w-4 h-4" />
                                {tab.label}
                            </button>
                        ))}
                    </div>

                    {/* Overview Tab */}
                    {activeTab === "overview" && (
                        <div className="space-y-6">
                            {/* Stats Grid */}
                            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                                <StatCard
                                    icon={Users}
                                    label="Toplam Kullanıcı"
                                    value={stats?.total_users || 0}
                                    color="blue"
                                />
                                <StatCard
                                    icon={UserCheck}
                                    label="Aktif Kullanıcı"
                                    value={stats?.active_users || 0}
                                    color="green"
                                />
                                <StatCard
                                    icon={Clock}
                                    label="Onay Bekleyen"
                                    value={stats?.pending_approvals || 0}
                                    color="yellow"
                                    alert={stats?.pending_approvals ? stats.pending_approvals > 0 : false}
                                />
                                <StatCard
                                    icon={Zap}
                                    label="Aktif Bot"
                                    value={stats?.active_bots || 0}
                                    color="purple"
                                />
                            </div>

                            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                                <StatCard
                                    icon={BarChart3}
                                    label="24s İşlem"
                                    value={stats?.total_trades_24h || 0}
                                    color="cyan"
                                />
                                <StatCard
                                    icon={DollarSign}
                                    label="24s Hacim"
                                    value={`$${((stats?.total_volume_24h || 0) / 1000000).toFixed(1)}M`}
                                    color="green"
                                />
                                <StatCard
                                    icon={Cpu}
                                    label="CPU"
                                    value={`${stats?.cpu_usage || 0}%`}
                                    color="orange"
                                />
                                <StatCard
                                    icon={Database}
                                    label="Bellek"
                                    value={`${stats?.memory_usage || 0}%`}
                                    color="red"
                                />
                            </div>

                            {/* Pending Approvals */}
                            {pendingUsers.length > 0 && (
                                <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-2xl p-6">
                                    <div className="flex items-center gap-2 mb-4">
                                        <AlertTriangle className="w-5 h-5 text-yellow-400" />
                                        <h3 className="text-lg font-bold text-yellow-400">Onay Bekleyen Kullanıcılar</h3>
                                    </div>
                                    <div className="space-y-3">
                                        {pendingUsers.slice(0, 5).map(u => (
                                            <div key={u.id} className="flex items-center justify-between bg-black/30 rounded-xl p-4">
                                                <div>
                                                    <p className="font-bold text-white">{u.name || u.email}</p>
                                                    <p className="text-sm text-gray-400">{u.email}</p>
                                                </div>
                                                <div className="flex gap-2">
                                                    <button
                                                        onClick={() => approveUser(u.id)}
                                                        className="px-4 py-2 bg-green-500 text-white rounded-lg font-medium hover:bg-green-600 transition-colors"
                                                    >
                                                        Onayla
                                                    </button>
                                                    <button className="px-4 py-2 bg-red-500/20 text-red-400 rounded-lg font-medium hover:bg-red-500/30 transition-colors">
                                                        Reddet
                                                    </button>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}

                            {/* Quick Actions */}
                            <div className="grid md:grid-cols-3 gap-4">
                                <QuickAction icon={Terminal} label="API Logs" onClick={() => { }} />
                                <QuickAction icon={Shield} label="Güvenlik Raporu" onClick={() => { }} />
                                <QuickAction icon={Settings} label="Sistem Ayarları" onClick={() => router.push("/admin")} />
                            </div>
                        </div>
                    )}

                    {/* Users Tab */}
                    {activeTab === "users" && (
                        <div className="bg-white/5 border border-white/10 rounded-2xl overflow-hidden">
                            <div className="p-4 border-b border-white/10 flex justify-between items-center">
                                <h3 className="font-bold">Tüm Kullanıcılar ({users.length})</h3>
                                <input
                                    type="text"
                                    placeholder="Kullanıcı ara..."
                                    className="bg-black/30 border border-white/10 rounded-lg px-4 py-2 text-sm focus:border-yellow-500 focus:outline-none"
                                />
                            </div>
                            <div className="overflow-x-auto">
                                <table className="w-full">
                                    <thead className="bg-black/30">
                                        <tr>
                                            <th className="text-left p-4 text-sm text-gray-400">Kullanıcı</th>
                                            <th className="text-left p-4 text-sm text-gray-400">Rol</th>
                                            <th className="text-left p-4 text-sm text-gray-400">Abonelik</th>
                                            <th className="text-left p-4 text-sm text-gray-400">Durum</th>
                                            <th className="text-right p-4 text-sm text-gray-400">İşlemler</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {users.map(u => (
                                            <tr key={u.id} className="border-t border-white/5 hover:bg-white/5">
                                                <td className="p-4">
                                                    <div className="flex items-center gap-3">
                                                        <div className="w-10 h-10 bg-gradient-to-br from-yellow-400 to-amber-600 rounded-full flex items-center justify-center font-bold text-black">
                                                            {(u.name || u.email)[0].toUpperCase()}
                                                        </div>
                                                        <div>
                                                            <p className="font-bold text-white">{u.name || "İsimsiz"}</p>
                                                            <p className="text-sm text-gray-500">{u.email}</p>
                                                        </div>
                                                    </div>
                                                </td>
                                                <td className="p-4">
                                                    <span className={`px-2 py-1 rounded text-xs font-bold ${u.role === "SUPER_ADMIN" ? "bg-yellow-500/20 text-yellow-400" :
                                                        u.role === "ADMIN" ? "bg-purple-500/20 text-purple-400" :
                                                            "bg-gray-500/20 text-gray-400"
                                                        }`}>
                                                        {u.role}
                                                    </span>
                                                </td>
                                                <td className="p-4">
                                                    <span className="text-sm text-gray-300">{u.subscription || "FREE"}</span>
                                                </td>
                                                <td className="p-4">
                                                    {u.is_approved ? (
                                                        <span className="flex items-center gap-1 text-green-400 text-sm">
                                                            <CheckCircle className="w-4 h-4" /> Aktif
                                                        </span>
                                                    ) : (
                                                        <span className="flex items-center gap-1 text-yellow-400 text-sm">
                                                            <Clock className="w-4 h-4" /> Bekliyor
                                                        </span>
                                                    )}
                                                </td>
                                                <td className="p-4 text-right">
                                                    <div className="flex justify-end gap-2">
                                                        <button className="p-2 bg-white/5 rounded-lg hover:bg-white/10">
                                                            <Eye className="w-4 h-4 text-gray-400" />
                                                        </button>
                                                        {!u.is_approved && (
                                                            <button
                                                                onClick={() => approveUser(u.id)}
                                                                className="p-2 bg-green-500/20 rounded-lg hover:bg-green-500/30"
                                                            >
                                                                <UserCheck className="w-4 h-4 text-green-400" />
                                                            </button>
                                                        )}
                                                        <button className="p-2 bg-red-500/20 rounded-lg hover:bg-red-500/30">
                                                            <Ban className="w-4 h-4 text-red-400" />
                                                        </button>
                                                    </div>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    )}

                    {/* Subscriptions Tab */}
                    {activeTab === "subscriptions" && (
                        <div className="space-y-6">
                            {/* Revenue Stats */}
                            <div className="grid md:grid-cols-4 gap-4">
                                <div className="bg-gradient-to-br from-green-500/20 to-green-600/10 border border-green-500/30 rounded-2xl p-5">
                                    <DollarSign className="w-8 h-8 text-green-400 mb-3" />
                                    <p className="text-3xl font-bold text-white">${revenue?.monthly_recurring_revenue || "0"}</p>
                                    <p className="text-sm text-gray-400 mt-1">Aylık Gelir</p>
                                </div>
                                <div className="bg-gradient-to-br from-blue-500/20 to-blue-600/10 border border-blue-500/30 rounded-2xl p-5">
                                    <TrendingUp className="w-8 h-8 text-blue-400 mb-3" />
                                    <p className="text-3xl font-bold text-white">${revenue?.annual_projected || "0"}</p>
                                    <p className="text-sm text-gray-400 mt-1">Yıllık Projeksiyon</p>
                                </div>
                                <div className="bg-gradient-to-br from-purple-500/20 to-purple-600/10 border border-purple-500/30 rounded-2xl p-5">
                                    <Users className="w-8 h-8 text-purple-400 mb-3" />
                                    <p className="text-3xl font-bold text-white">{revenue?.total_subscribers || 0}</p>
                                    <p className="text-sm text-gray-400 mt-1">Toplam Abone</p>
                                </div>
                                <div className="bg-gradient-to-br from-yellow-500/20 to-yellow-600/10 border border-yellow-500/30 rounded-2xl p-5">
                                    <Crown className="w-8 h-8 text-yellow-400 mb-3" />
                                    <p className="text-3xl font-bold text-white">{revenue?.active_subscriptions?.PRO || 0}</p>
                                    <p className="text-sm text-gray-400 mt-1">Pro Abone</p>
                                </div>
                            </div>

                            {/* Subscriptions Table */}
                            <div className="bg-white/5 border border-white/10 rounded-2xl overflow-hidden">
                                <div className="p-4 border-b border-white/10">
                                    <h3 className="font-bold">Tüm Abonelikler ({subscriptions.length})</h3>
                                </div>
                                <div className="overflow-x-auto">
                                    <table className="w-full">
                                        <thead className="bg-black/30">
                                            <tr>
                                                <th className="text-left p-4 text-sm text-gray-400">Kullanıcı</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Plan</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Döngü</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Durum</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Bitiş Tarihi</th>
                                                <th className="text-right p-4 text-sm text-gray-400">İşlemler</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {subscriptions.map((sub: any) => (
                                                <tr key={sub.subscription_id} className="border-t border-white/5 hover:bg-white/5">
                                                    <td className="p-4 text-white">{sub.user_email || `User #${sub.user_id}`}</td>
                                                    <td className="p-4">
                                                        <span className={`px-2 py-1 rounded text-xs font-bold ${sub.plan === "ENTERPRISE" ? "bg-purple-500/20 text-purple-400" :
                                                            sub.plan === "PRO" ? "bg-yellow-500/20 text-yellow-400" :
                                                                "bg-gray-500/20 text-gray-400"
                                                            }`}>{sub.plan}</span>
                                                    </td>
                                                    <td className="p-4 text-gray-300">{sub.billing_cycle}</td>
                                                    <td className="p-4">
                                                        <span className={`px-2 py-1 rounded text-xs ${sub.status === "ACTIVE" ? "bg-green-500/20 text-green-400" :
                                                            sub.status === "TRIAL" ? "bg-blue-500/20 text-blue-400" :
                                                                "bg-red-500/20 text-red-400"
                                                            }`}>{sub.status}</span>
                                                    </td>
                                                    <td className="p-4 text-gray-400 text-sm">{new Date(sub.current_period_end).toLocaleDateString("tr-TR")}</td>
                                                    <td className="p-4 text-right">
                                                        <button className="px-3 py-1 bg-white/5 rounded text-xs hover:bg-white/10">Düzenle</button>
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Portfolios Tab */}
                    {activeTab === "portfolios" && (
                        <div className="space-y-6">
                            <div className="bg-white/5 border border-white/10 rounded-2xl overflow-hidden">
                                <div className="p-4 border-b border-white/10">
                                    <h3 className="font-bold">Tüm Portföyler ({portfolios.length})</h3>
                                </div>
                                <div className="overflow-x-auto">
                                    <table className="w-full">
                                        <thead className="bg-black/30">
                                            <tr>
                                                <th className="text-left p-4 text-sm text-gray-400">Kullanıcı</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Varlık Sayısı</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Tahmini Değer</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Gerçekleşmiş K/Z</th>
                                                <th className="text-right p-4 text-sm text-gray-400">İşlemler</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {portfolios.map((p: any) => (
                                                <tr key={p.user_id} className="border-t border-white/5 hover:bg-white/5">
                                                    <td className="p-4">
                                                        <div className="flex items-center gap-3">
                                                            <div className="w-8 h-8 bg-gradient-to-br from-yellow-400 to-amber-600 rounded-full flex items-center justify-center font-bold text-black text-xs">
                                                                {(p.user_email || "U")[0].toUpperCase()}
                                                            </div>
                                                            <span className="text-white">{p.user_email || `User #${p.user_id}`}</span>
                                                        </div>
                                                    </td>
                                                    <td className="p-4 text-gray-300">{p.assets} varlık</td>
                                                    <td className="p-4 text-white font-mono">${p.estimated_value}</td>
                                                    <td className="p-4">
                                                        <span className={toNumber(p.realized_pnl) >= 0 ? "text-green-400" : "text-red-400"}>
                                                            {toNumber(p.realized_pnl) >= 0 ? "+" : ""}${p.realized_pnl}
                                                        </span>
                                                    </td>
                                                    <td className="p-4 text-right">
                                                        <button className="px-3 py-1 bg-white/5 rounded text-xs hover:bg-white/10 mr-2">Detay</button>
                                                        <button className="px-3 py-1 bg-yellow-500/20 text-yellow-400 rounded text-xs hover:bg-yellow-500/30">Düzenle</button>
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Accounting Tab */}
                    {activeTab === "accounting" && (
                        <div className="space-y-6">
                            <div className="grid md:grid-cols-3 gap-4">
                                <div className="bg-white/5 border border-white/10 rounded-2xl p-6">
                                    <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
                                        <Database className="w-5 h-5 text-yellow-400" />
                                        Ledger Özeti
                                    </h3>
                                    <div className="space-y-3">
                                        <div className="flex justify-between">
                                            <span className="text-gray-400">Toplam Kayıt</span>
                                            <span className="text-white font-mono">0</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-400">Toplam Kullanıcı</span>
                                            <span className="text-white font-mono">{users.length}</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-400">Son Güncelleme</span>
                                            <span className="text-white text-sm">{new Date().toLocaleString("tr-TR")}</span>
                                        </div>
                                    </div>
                                </div>

                                <div className="bg-white/5 border border-white/10 rounded-2xl p-6">
                                    <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
                                        <TrendingUp className="w-5 h-5 text-green-400" />
                                        Gelir Raporu
                                    </h3>
                                    <div className="space-y-3">
                                        <div className="flex justify-between">
                                            <span className="text-gray-400">Abonelik Geliri</span>
                                            <span className="text-green-400 font-mono">${revenue?.monthly_recurring_revenue || "0"}/ay</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-400">İşlem Komisyonu</span>
                                            <span className="text-green-400 font-mono">$0.00</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-gray-400">Bot Ücretleri</span>
                                            <span className="text-green-400 font-mono">$0.00</span>
                                        </div>
                                    </div>
                                </div>

                                <div className="bg-white/5 border border-white/10 rounded-2xl p-6">
                                    <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
                                        <BarChart3 className="w-5 h-5 text-blue-400" />
                                        Hızlı İşlemler
                                    </h3>
                                    <div className="space-y-2">
                                        <button className="w-full p-2 bg-white/5 rounded-lg text-left hover:bg-white/10 transition-colors text-sm">
                                            📊 Ledger Raporunu İndir
                                        </button>
                                        <button className="w-full p-2 bg-white/5 rounded-lg text-left hover:bg-white/10 transition-colors text-sm">
                                            ➕ Manuel Kayıt Ekle
                                        </button>
                                        <button className="w-full p-2 bg-white/5 rounded-lg text-left hover:bg-white/10 transition-colors text-sm">
                                            🔄 Bakiyeleri Senkronize Et
                                        </button>
                                    </div>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Rewards Tab */}
                    {activeTab === "rewards" && (
                        <div className="space-y-6">
                            {/* Reward Stats */}
                            <div className="grid md:grid-cols-4 gap-4">
                                <div className="bg-gradient-to-br from-yellow-500/20 to-yellow-600/10 border border-yellow-500/30 rounded-2xl p-5">
                                    <Zap className="w-8 h-8 text-yellow-400 mb-3" />
                                    <p className="text-3xl font-bold text-white">{rewardStats?.rewards?.total || 0}</p>
                                    <p className="text-sm text-gray-400 mt-1">Toplam Ödül</p>
                                </div>
                                <div className="bg-gradient-to-br from-green-500/20 to-green-600/10 border border-green-500/30 rounded-2xl p-5">
                                    <CheckCircle className="w-8 h-8 text-green-400 mb-3" />
                                    <p className="text-3xl font-bold text-white">{rewardStats?.rewards?.claimed || 0}</p>
                                    <p className="text-sm text-gray-400 mt-1">Alınan Ödül</p>
                                </div>
                                <div className="bg-gradient-to-br from-blue-500/20 to-blue-600/10 border border-blue-500/30 rounded-2xl p-5">
                                    <Users className="w-8 h-8 text-blue-400 mb-3" />
                                    <p className="text-3xl font-bold text-white">{rewardStats?.referrals?.total || 0}</p>
                                    <p className="text-sm text-gray-400 mt-1">Toplam Referans</p>
                                </div>
                                <div className="bg-gradient-to-br from-purple-500/20 to-purple-600/10 border border-purple-500/30 rounded-2xl p-5">
                                    <TrendingUp className="w-8 h-8 text-purple-400 mb-3" />
                                    <p className="text-3xl font-bold text-white">{rewardStats?.referrals?.conversion_rate || "0%"}</p>
                                    <p className="text-sm text-gray-400 mt-1">Dönüşüm Oranı</p>
                                </div>
                            </div>

                            {/* Config Card */}
                            <div className="bg-white/5 border border-white/10 rounded-2xl p-6">
                                <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
                                    <Settings className="w-5 h-5 text-yellow-400" />
                                    Ödül Ayarları
                                </h3>
                                <div className="grid md:grid-cols-3 gap-4">
                                    <div className="bg-black/30 p-4 rounded-xl">
                                        <p className="text-sm text-gray-400">Yeni Kullanıcı İndirimi</p>
                                        <p className="text-2xl font-bold text-green-400">{rewardStats?.config?.referee_discount || "%20"}</p>
                                    </div>
                                    <div className="bg-black/30 p-4 rounded-xl">
                                        <p className="text-sm text-gray-400">Referans Bonusu</p>
                                        <p className="text-2xl font-bold text-yellow-400">{rewardStats?.config?.referrer_bonus || "7 gün"}</p>
                                    </div>
                                    <div className="bg-black/30 p-4 rounded-xl">
                                        <p className="text-sm text-gray-400">Aktif Referans Kodları</p>
                                        <p className="text-2xl font-bold text-blue-400">{rewardStats?.active_codes || 0}</p>
                                    </div>
                                </div>
                            </div>

                            {/* Referral Codes Table */}
                            <div className="bg-white/5 border border-white/10 rounded-2xl overflow-hidden">
                                <div className="p-4 border-b border-white/10">
                                    <h3 className="font-bold">Referans Kodları ({referralCodes.length})</h3>
                                </div>
                                <div className="overflow-x-auto">
                                    <table className="w-full">
                                        <thead className="bg-black/30">
                                            <tr>
                                                <th className="text-left p-4 text-sm text-gray-400">Kod</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Kullanıcı</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Referanslar</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Abonelik</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Kazanılan</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Durum</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {referralCodes.map((code: any) => (
                                                <tr key={code.code} className="border-t border-white/5 hover:bg-white/5">
                                                    <td className="p-4">
                                                        <span className="font-mono text-yellow-400">{code.code}</span>
                                                    </td>
                                                    <td className="p-4 text-gray-300">User #{code.user_id}</td>
                                                    <td className="p-4 text-white">{code.total_referrals}</td>
                                                    <td className="p-4 text-green-400">{code.successful_subscriptions}</td>
                                                    <td className="p-4 text-yellow-400">{code.total_rewards_earned} gün</td>
                                                    <td className="p-4">
                                                        <span className={`px-2 py-1 rounded text-xs ${code.is_active ? "bg-green-500/20 text-green-400" : "bg-red-500/20 text-red-400"}`}>
                                                            {code.is_active ? "Aktif" : "Pasif"}
                                                        </span>
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </div>

                            {/* Recent Rewards Table */}
                            <div className="bg-white/5 border border-white/10 rounded-2xl overflow-hidden">
                                <div className="p-4 border-b border-white/10 flex justify-between items-center">
                                    <h3 className="font-bold">Son Ödüller</h3>
                                    <button className="px-4 py-2 bg-yellow-500 text-black rounded-lg font-medium hover:bg-yellow-400 transition-colors text-sm">
                                        + Ödül Oluştur
                                    </button>
                                </div>
                                <div className="overflow-x-auto">
                                    <table className="w-full">
                                        <thead className="bg-black/30">
                                            <tr>
                                                <th className="text-left p-4 text-sm text-gray-400">ID</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Kullanıcı</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Tür</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Açıklama</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Değer</th>
                                                <th className="text-left p-4 text-sm text-gray-400">Durum</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {allRewards.map((reward: any) => (
                                                <tr key={reward.id} className="border-t border-white/5 hover:bg-white/5">
                                                    <td className="p-4 font-mono text-xs text-gray-400">{reward.id}</td>
                                                    <td className="p-4 text-white">User #{reward.user_id}</td>
                                                    <td className="p-4">
                                                        <span className="px-2 py-1 bg-purple-500/20 text-purple-400 rounded text-xs">
                                                            {reward.type}
                                                        </span>
                                                    </td>
                                                    <td className="p-4 text-gray-300 text-sm">{reward.description}</td>
                                                    <td className="p-4 text-yellow-400 font-bold">{reward.value} {reward.value_type}</td>
                                                    <td className="p-4">
                                                        <span className={`px-2 py-1 rounded text-xs ${reward.status === "CLAIMED" ? "bg-green-500/20 text-green-400" :
                                                            reward.status === "PENDING" ? "bg-yellow-500/20 text-yellow-400" :
                                                                "bg-red-500/20 text-red-400"
                                                            }`}>
                                                            {reward.status}
                                                        </span>
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Bots Tab */}
                    {activeTab === "bots" && (
                        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                            <BotCard name="Grid Bot" count={botStats?.grid || 0} status={botStats?.grid > 0 ? "active" : "standby"} profit="---" />
                            <BotCard name="DCA Bot" count={botStats?.dca || 0} status={botStats?.dca > 0 ? "active" : "standby"} profit="---" />
                            <BotCard name="Snowball Bot" count={botStats?.snowball || 0} status={botStats?.snowball > 0 ? "active" : "standby"} profit="---" />
                            <BotCard name="Arbitrage Engine" count={botStats?.arbitrage || 0} status="paused" profit="---" />
                            <BotCard name="Copy Trading" count={botStats?.copy_trading || 0} status="paused" profit="---" />
                            <BotCard name="Auto-Invest" count={botStats?.auto_invest || 0} status="paused" profit="---" />
                        </div>
                    )}

                    {/* System Tab */}
                    {activeTab === "system" && (
                        <div className="grid md:grid-cols-2 gap-6">
                            <div className="bg-white/5 border border-white/10 rounded-2xl p-6">
                                <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
                                    <Server className="w-5 h-5 text-yellow-400" />
                                    Sistem Durumu
                                </h3>
                                <div className="space-y-4">
                                    <SystemMetric label="CPU Kullanımı" value={stats?.cpu_usage || 0} max={100} color="yellow" />
                                    <SystemMetric label="Bellek Kullanımı" value={stats?.memory_usage || 0} max={100} color="purple" />
                                    <SystemMetric label="Disk Kullanımı" value={45} max={100} color="blue" />
                                    <SystemMetric label="Network I/O" value={30} max={100} color="green" />
                                </div>
                            </div>

                            <div className="bg-white/5 border border-white/10 rounded-2xl p-6">
                                <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
                                    <Activity className="w-5 h-5 text-green-400" />
                                    Servis Durumu
                                </h3>
                                <div className="space-y-3">
                                    {services.length > 0 ? (
                                        services.map((svc, idx) => (
                                            <ServiceStatus key={svc.name}
                                                name={svc.name}
                                                status={svc.status}
                                                latency={svc.latency}
                                            />
                                        ))
                                    ) : (
                                        <p className="text-gray-500 text-sm">Servis durumu yükleniyor...</p>
                                    )}
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            </main>
        </div>
    );
}

// Components
function StatCard({ icon: Icon, label, value, color, alert }: { icon: any; label: string; value: number | string; color: string; alert?: boolean }) {
    const colors: Record<string, string> = {
        blue: "from-blue-500/20 to-blue-600/10 border-blue-500/30 text-blue-400",
        green: "from-green-500/20 to-green-600/10 border-green-500/30 text-green-400",
        yellow: "from-yellow-500/20 to-yellow-600/10 border-yellow-500/30 text-yellow-400",
        purple: "from-purple-500/20 to-purple-600/10 border-purple-500/30 text-purple-400",
        cyan: "from-cyan-500/20 to-cyan-600/10 border-cyan-500/30 text-cyan-400",
        orange: "from-orange-500/20 to-orange-600/10 border-orange-500/30 text-orange-400",
        red: "from-red-500/20 to-red-600/10 border-red-500/30 text-red-400",
    };

    return (
        <div className={`bg-gradient-to-br ${colors[color]} border rounded-2xl p-5 relative overflow-hidden`}>
            {alert && <div className="absolute top-2 right-2 w-3 h-3 bg-yellow-400 rounded-full animate-pulse"></div>}
            <Icon className="w-8 h-8 mb-3 opacity-80" />
            <p className="text-3xl font-bold text-white">{value}</p>
            <p className="text-sm text-gray-400 mt-1">{label}</p>
        </div>
    );
}

function QuickAction({ icon: Icon, label, onClick }: { icon: any; label: string; onClick: () => void }) {
    return (
        <button
            onClick={onClick}
            className="flex items-center gap-3 p-4 bg-white/5 border border-white/10 rounded-xl hover:bg-white/10 transition-all group"
        >
            <div className="w-10 h-10 bg-yellow-500/20 rounded-lg flex items-center justify-center group-hover:scale-110 transition-transform">
                <Icon className="w-5 h-5 text-yellow-400" />
            </div>
            <span className="font-medium">{label}</span>
        </button>
    );
}

function BotCard({ name, count, status, profit }: { name: string; count: number; status: string; profit: string }) {
    return (
        <div className="bg-white/5 border border-white/10 rounded-2xl p-6 hover:border-yellow-500/30 transition-colors">
            <div className="flex justify-between items-start mb-4">
                <div className="w-12 h-12 bg-yellow-500/20 rounded-xl flex items-center justify-center">
                    <Zap className="w-6 h-6 text-yellow-400" />
                </div>
                <span className={`px-2 py-1 rounded text-xs font-bold ${status === 'active' ? 'bg-green-500/20 text-green-400' : 'bg-gray-500/20 text-gray-400'}`}>
                    {status === 'active' ? 'Aktif' : 'Duraklatıldı'}
                </span>
            </div>
            <h3 className="text-lg font-bold text-white mb-1">{name}</h3>
            <p className="text-sm text-gray-400 mb-4">{count} aktif instance</p>
            <div className="flex justify-between items-center pt-4 border-t border-white/5">
                <span className="text-sm text-gray-400">Toplam Kar</span>
                <span className="text-lg font-bold text-green-400">{profit}</span>
            </div>
        </div>
    );
}

function SystemMetric({ label, value, max, color }: { label: string; value: number; max: number; color: string }) {
    const colors: Record<string, string> = {
        yellow: "bg-yellow-500",
        purple: "bg-purple-500",
        blue: "bg-blue-500",
        green: "bg-green-500",
    };

    return (
        <div>
            <div className="flex justify-between text-sm mb-1">
                <span className="text-gray-400">{label}</span>
                <span className="text-white font-mono">{value}%</span>
            </div>
            <div className="w-full h-2 bg-white/10 rounded-full overflow-hidden">
                <div className={`h-full ${colors[color]} transition-all`} style={{ width: `${(value / max) * 100}%` }}></div>
            </div>
        </div>
    );
}

function ServiceStatus({ name, status, latency }: { name: string; status: string; latency: string }) {
    return (
        <div className="flex items-center justify-between p-3 bg-black/30 rounded-lg">
            <div className="flex items-center gap-3">
                <div className={`w-2 h-2 rounded-full ${status === 'online' ? 'bg-green-400' : 'bg-red-400'} animate-pulse`}></div>
                <span className="text-sm font-medium text-white">{name}</span>
            </div>
            <span className="text-xs text-gray-400">{latency}</span>
        </div>
    );
}
