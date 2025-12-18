"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import {
    Shield, Database, Activity, BarChart3,
    Settings, LogOut, ChevronLeft, AlertTriangle,
    Users, UserCheck, UserX, RefreshCw, Crown,
    LayoutDashboard, Wallet, Server, Search, Edit2, Ban, CheckCircle,
    Play, Pause, Save, X, Key, Plug, Trash2, TestTube, ToggleLeft, ToggleRight
} from "lucide-react";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import PerformanceWidget from "@/components/PerformanceWidget";
import BacktestWidget from "@/components/BacktestWidget";
import TimescaleStatsWidget from "@/components/TimescaleStatsWidget";
import SystemStatusWidget from "@/components/SystemStatusWidget";

interface PendingUser {
    id: number;
    email: string;
    name?: string;
    role: string;
    is_active: boolean;
    is_approved: boolean;
    created_at: string;
    binance_id?: string;
    // Profile information
    portfolio_size?: string;
    trading_experience?: string;
    application_reason?: string;
    referred_by?: string;
}

interface AdminUser {
    id: number;
    email: string;
    name?: string;
    role: string;
    is_active: boolean;
    is_approved: boolean;
    created_at: string;
    binance_id?: string;
    subscription?: {
        plan: string;
        status: string;
        expires: string | null;
    };
}

interface SystemConfig {
    maintenance_mode: boolean;
    trading_enabled: boolean;
    new_registrations_enabled: boolean;
    api_rate_limit: number;
}

interface ExchangeApiKey {
    id: number;
    exchange: string;
    api_key_masked: string;
    is_testnet: boolean;
    is_active: boolean;
    permissions: string[];
    label: string;
    connection_status: string;
    last_used?: string;
}

const EXCHANGES = [
    { id: "BINANCE", name: "Binance", color: "text-binance-yellow", logo: "🟡" },
    { id: "BYBIT", name: "Bybit", color: "text-orange-400", logo: "🟠" },
    { id: "OKX", name: "OKX", color: "text-white", logo: "⚪" },
    { id: "KUCOIN", name: "Kucoin", color: "text-green-400", logo: "🟢" },
    { id: "GATE", name: "Gate.io", color: "text-blue-400", logo: "🔵" },
    { id: "MEXC", name: "MEXC", color: "text-cyan-400", logo: "🔷" },
];



export default function AdminPage() {
    const router = useRouter();
    const { user, token, isAuthenticated, isLoading, isApproved, logout } = useAuth();
    const { dataVersion } = useStore();
    const { sendCommand } = useBackendWebSocket();

    // State
    const [activeTab, setActiveTab] = useState("dashboard");
    const [pendingUsers, setPendingUsers] = useState<PendingUser[]>([]);
    const [allUsers, setAllUsers] = useState<AdminUser[]>([]);
    const [filteredUsers, setFilteredUsers] = useState<AdminUser[]>([]);
    const [searchQuery, setSearchQuery] = useState("");
    const [systemConfig, setSystemConfig] = useState<SystemConfig | null>(null);
    const [revenueStats, setRevenueStats] = useState<any>(null);

    // Exchange Keys State
    const [exchangeKeys, setExchangeKeys] = useState<ExchangeApiKey[]>([]);
    const [newKeyForm, setNewKeyForm] = useState({
        exchange: "BINANCE",
        api_key: "",
        api_secret: "",
        passphrase: "",
        is_testnet: false,
        label: "Default"
    });
    const [showAddForm, setShowAddForm] = useState(false);
    const [testingKey, setTestingKey] = useState<string | null>(null);

    // Loading States
    const [isLoadingData, setIsLoadingData] = useState(false);
    const [actionLoading, setActionLoading] = useState<number | string | null>(null);

    // Editing State
    const [editingUser, setEditingUser] = useState<number | null>(null);
    const [editForm, setEditForm] = useState<Partial<AdminUser>>({});

    // Pending User Detail State
    const [selectedPendingUser, setSelectedPendingUser] = useState<PendingUser | null>(null);
    const [showRejectDialog, setShowRejectDialog] = useState(false);
    const [rejectionReason, setRejectionReason] = useState("");
    const [rejectingUserId, setRejectingUserId] = useState<number | null>(null);

    // Auth check
    useEffect(() => {
        if (!isLoading) {
            if (!isAuthenticated) router.push("/login");
            else if (!isApproved) router.push("/pending");
            else if (!["ADMIN", "SUPER_ADMIN"].includes(user?.role || "")) router.push("/");
        }
    }, [isAuthenticated, isLoading, isApproved, user, router]);

    // Data Fetching
    const fetchData = async () => {
        if (!token || !user) return;
        setIsLoadingData(true);
        try {
            // Pending Users (Super Admin)
            if (user.role === "SUPER_ADMIN") {
                try {
                    const pendRes = await sendCommand<PendingUser[]>("ADMIN_GET_PENDING_USERS", {});
                    if (pendRes) setPendingUsers(pendRes);
                } catch (e) {
                    console.error("Failed fetching pending users", e);
                }

                // Exchange Keys
                try {
                    const keysRes = await sendCommand<ExchangeApiKey[]>("ADMIN_GET_EXCHANGE_KEYS", {});
                    if (keysRes) setExchangeKeys(keysRes);
                } catch (e) {
                    console.error("Failed fetching exchange keys", e);
                }
            }

            // All Users
            try {
                const usersRes = await sendCommand<{ users: AdminUser[] }>("ADMIN_GET_ALL_USERS", {});
                if (usersRes) {
                    setAllUsers(usersRes.users);
                    setFilteredUsers(usersRes.users);
                }
            } catch (e) {
                console.error("Failed fetching users", e);
            }

            // System Config
            try {
                const configRes = await sendCommand<SystemConfig>("ADMIN_GET_SYSTEM_CONFIG", {});
                if (configRes) setSystemConfig(configRes);
            } catch (e) {
                console.error("Failed fetching system config", e);
            }

            // Revenue
            try {
                const revRes = await sendCommand("ADMIN_GET_REVENUE_STATS", {});
                if (revRes) setRevenueStats(revRes);
            } catch (e) {
                console.error("Failed fetching revenue", e);
            }

        } catch (e) {
            console.error("Fetch error:", e);
        } finally {
            setIsLoadingData(false);
        }
    };

    // Exchange Key Management Functions
    const addExchangeKey = async () => {
        if (!token || !newKeyForm.api_key || !newKeyForm.api_secret) {
            alert("API Key ve Secret zorunludur!");
            return;
        }
        setActionLoading("add_key");
        try {
            await sendCommand("ADMIN_ADD_EXCHANGE_KEY", newKeyForm);
            alert("✅ API Key başarıyla eklendi!");
            setNewKeyForm({ exchange: "BINANCE", api_key: "", api_secret: "", passphrase: "", is_testnet: false, label: "Default" });
            setShowAddForm(false);
            fetchData();
        } catch (e: any) {
            alert(`❌ Hata: ${e.message || "Eklenemedi"}`);
        } finally {
            setActionLoading(null);
        }
    };

    const testExchangeKey = async (keyId: string) => {
        if (!token) return;
        setTestingKey(keyId);
        try {
            const result = await sendCommand<{ status: string; message: string }>("ADMIN_TEST_EXCHANGE_KEY", { key_id: keyId });
            // Note: sendCommand throws if success=False
            alert(`✅ ${result.message}`);
            fetchData();
        } catch (e: any) {
            alert(`❌ Hata: ${e.message || "Bağlantı başarısız"}`);
        } finally {
            setTestingKey(null);
        }
    };

    const deleteExchangeKey = async (keyId: string) => {
        if (!token || !confirm("Bu API key'i silmek istediğinize emin misiniz?")) return;
        setActionLoading(`delete_${keyId}`);
        try {
            await sendCommand("ADMIN_DELETE_EXCHANGE_KEY", { key_id: keyId });
            alert("✅ API Key silindi");
            fetchData();
        } catch (e) {
            alert("Silinemedi");
        } finally {
            setActionLoading(null);
        }
    };

    const toggleExchangeKey = async (keyId: string) => {
        if (!token) return;
        setActionLoading(`toggle_${keyId}`);
        try {
            await sendCommand("ADMIN_TOGGLE_EXCHANGE_KEY", { key_id: keyId });
            fetchData();
        } catch (e) {
            alert("Güncellenemedi");
        } finally {
            setActionLoading(null);
        }
    };

    useEffect(() => {
        fetchData();
        // Polling removed in favor of socket events
    }, [user, token, dataVersion]);

    // Filtering
    useEffect(() => {
        if (!searchQuery) {
            setFilteredUsers(allUsers);
        } else {
            const lower = searchQuery.toLowerCase();
            setFilteredUsers(allUsers.filter(u =>
                u.email.toLowerCase().includes(lower) ||
                u.name?.toLowerCase().includes(lower) ||
                u.binance_id?.includes(lower)
            ));
        }
    }, [searchQuery, allUsers]);

    // Actions
    const approveUser = async (userId: number) => {
        if (!token) return;
        setActionLoading(userId);
        try {
            await sendCommand("ADMIN_APPROVE_USER", { user_id: userId });
            fetchData(); // Refresh everything
        } catch (e) {
            alert("Onaylanamadı");
        } finally {
            setActionLoading(null);
        }
    };

    const rejectUser = async (userId: number, reason?: string) => {
        if (!token) return;
        setActionLoading(userId);
        try {
            await sendCommand("ADMIN_REJECT_USER", { user_id: userId, reason });
            setShowRejectDialog(false);
            setRejectionReason("");
            setRejectingUserId(null);
            fetchData();
        } catch (e) {
            alert("Reddedilemedi");
        } finally {
            setActionLoading(null);
        }
    };

    const openRejectDialog = (userId: number) => {
        setRejectingUserId(userId);
        setShowRejectDialog(true);
    };

    const handleRejectWithReason = () => {
        if (rejectingUserId) {
            rejectUser(rejectingUserId, rejectionReason);
        }
    };

    const handleUpdateUser = async () => {
        if (!token || !editingUser) return;
        setActionLoading("update_user");
        try {
            await sendCommand("ADMIN_UPDATE_USER", { user_id: editingUser, updates: editForm });
            setEditingUser(null);
            setEditForm({});
            fetchData();
        } catch (e) {
            alert("Güncellenemedi");
        } finally {
            setActionLoading(null);
        }
    };

    const toggleSystemSetting = async (key: keyof SystemConfig) => {
        if (!token || !systemConfig) return;
        const newValue = !systemConfig[key];
        setActionLoading(key);
        try {
            await sendCommand("ADMIN_UPDATE_SYSTEM_CONFIG", { updates: { [key]: newValue } });
            setSystemConfig(prev => prev ? ({ ...prev, [key]: newValue }) : null);
        } catch (e) {
            alert("Ayar güncellenemedi");
        } finally {
            setActionLoading(null);
        }
    };


    if (isLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <div className="animate-pulse">
                    <Shield size={48} className="text-binance-yellow" />
                </div>
            </div>
        );
    }

    const isSuperAdmin = user?.role === "SUPER_ADMIN";

    return (
        <div className="min-h-screen bg-binance-black text-white font-sans">
            {/* Header */}
            <header className="bg-binance-gray/50 border-b border-binance-gray sticky top-0 z-50 backdrop-blur-md">
                <div className="max-w-7xl mx-auto px-4 py-3">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-4">
                            <button
                                onClick={() => router.push("/")}
                                className="p-2 hover:bg-binance-gray rounded-lg transition-colors flex items-center space-x-2"
                            >
                                <ChevronLeft size={20} />
                                <span className="hidden md:inline text-sm font-medium">Terminal</span>
                            </button>
                            <div className="flex items-center space-x-3 border-l border-gray-700 pl-4">
                                {isSuperAdmin ? (
                                    <Crown size={24} className="text-purple-400" />
                                ) : (
                                    <Shield size={24} className="text-binance-yellow" />
                                )}
                                <div>
                                    <h1 className="text-lg font-bold leading-none">
                                        {isSuperAdmin ? "Super Admin" : "Admin Panel"}
                                    </h1>
                                    <p className="text-[10px] text-gray-400 mt-1 uppercase tracking-wider">
                                        System Control Center
                                    </p>
                                </div>
                            </div>
                        </div>

                        <div className="flex items-center space-x-6">
                            {/* Stats Ticker */}
                            {revenueStats && (
                                <div className="hidden md:flex items-center space-x-4 text-xs">
                                    <div className="flex flex-col items-end">
                                        <span className="text-gray-500">Aylık Gelir</span>
                                        <span className="text-trade-green font-mono">${parseFloat(revenueStats.monthly_recurring_revenue).toFixed(2)}</span>
                                    </div>
                                    <div className="flex flex-col items-end">
                                        <span className="text-gray-500">Aktif Üye</span>
                                        <span className="text-binance-yellow font-mono">{revenueStats.total_subscribers}</span>
                                    </div>
                                </div>
                            )}

                            <div className="flex items-center space-x-3">
                                <div className="text-right">
                                    <p className="text-sm font-bold text-white">{user?.name || user?.email}</p>
                                    <p className={`text-[10px] ${isSuperAdmin ? 'text-purple-400' : 'text-binance-yellow'}`}>
                                        {user?.role}
                                    </p>
                                </div>
                                <button
                                    onClick={logout}
                                    className="p-2 bg-trade-red/10 hover:bg-trade-red/20 rounded-lg transition-colors group"
                                >
                                    <LogOut size={18} className="text-trade-red" />
                                </button>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Navigation Tabs */}
                <div className="max-w-7xl mx-auto px-4 mt-2 -mb-px">
                    <div className="flex space-x-6 overflow-x-auto no-scrollbar">
                        <button
                            onClick={() => setActiveTab("dashboard")}
                            className={`flex items-center space-x-2 py-3 border-b-2 px-2 transition-colors whitespace-nowrap ${activeTab === 'dashboard' ? 'border-binance-yellow text-binance-yellow' : 'border-transparent text-gray-400 hover:text-white'}`}
                        >
                            <LayoutDashboard size={16} />
                            <span>Genel Bakış</span>
                        </button>
                        <button
                            onClick={() => setActiveTab("users")}
                            className={`flex items-center space-x-2 py-3 border-b-2 px-2 transition-colors whitespace-nowrap ${activeTab === 'users' ? 'border-purple-400 text-purple-400' : 'border-transparent text-gray-400 hover:text-white'}`}
                        >
                            <Users size={16} />
                            <span>Kullanıcılar</span>
                        </button>
                        {isSuperAdmin && (
                            <>
                                <button
                                    onClick={() => setActiveTab("exchanges")}
                                    className={`flex items-center space-x-2 py-3 border-b-2 px-2 transition-colors whitespace-nowrap ${activeTab === 'exchanges' ? 'border-orange-400 text-orange-400' : 'border-transparent text-gray-400 hover:text-white'}`}
                                >
                                    <Key size={16} />
                                    <span>Borsa API</span>
                                </button>
                                <button
                                    onClick={() => setActiveTab("referrals")}
                                    className={`flex items-center space-x-2 py-3 border-b-2 px-2 transition-colors whitespace-nowrap ${activeTab === 'referrals' ? 'border-pink-400 text-pink-400' : 'border-transparent text-gray-400 hover:text-white'}`}
                                >
                                    <Users size={16} />
                                    <span>Referanslar</span>
                                </button>
                                <button
                                    onClick={() => setActiveTab("finance")}
                                    className={`flex items-center space-x-2 py-3 border-b-2 px-2 transition-colors whitespace-nowrap ${activeTab === 'finance' ? 'border-trade-green text-trade-green' : 'border-transparent text-gray-400 hover:text-white'}`}
                                >
                                    <Wallet size={16} />
                                    <span>Finans & Gelir</span>
                                </button>
                                <button
                                    onClick={() => setActiveTab("audit")}
                                    className={`flex items-center space-x-2 py-3 border-b-2 px-2 transition-colors whitespace-nowrap ${activeTab === 'audit' ? 'border-cyan-400 text-cyan-400' : 'border-transparent text-gray-400 hover:text-white'}`}
                                >
                                    <Activity size={16} />
                                    <span>Audit Log</span>
                                </button>
                                <button
                                    onClick={() => setActiveTab("system")}
                                    className={`flex items-center space-x-2 py-3 border-b-2 px-2 transition-colors whitespace-nowrap ${activeTab === 'system' ? 'border-blue-400 text-blue-400' : 'border-transparent text-gray-400 hover:text-white'}`}
                                >
                                    <Server size={16} />
                                    <span>Sistem Ayarları</span>
                                </button>
                            </>
                        )}
                    </div>
                </div>
            </header>

            {/* Main Content */}
            <main className="max-w-7xl mx-auto px-4 py-8">

                {/* 1. DASHBOARD TAB */}
                {activeTab === "dashboard" && (
                    <div className="space-y-6">
                        {/* Pending Users Widget */}
                        {isSuperAdmin && pendingUsers.length > 0 && (
                            <div className="bg-purple-500/10 border border-purple-500/30 rounded-xl p-6">
                                <div className="flex items-center justify-between mb-4">
                                    <h2 className="text-lg font-bold flex items-center text-white">
                                        <Users size={20} className="mr-2 text-purple-400" />
                                        Onay Bekleyenler ({pendingUsers.length})
                                    </h2>
                                </div>
                                <div className="grid grid-cols-1 gap-4">
                                    {pendingUsers.map((u) => (
                                        <div key={u.id} className="bg-binance-black p-5 rounded-lg border border-gray-800 hover:border-purple-500/50 transition-all">
                                            <div className="flex justify-between items-start mb-3">
                                                <div className="flex-1">
                                                    <div className="flex items-center gap-3 mb-2">
                                                        <div className="font-bold text-base text-white">{u.email}</div>
                                                        {u.name && <div className="text-sm text-gray-400">({u.name})</div>}
                                                    </div>
                                                    <div className="text-xs text-gray-500">
                                                        Başvuru: {new Date(u.created_at).toLocaleString('tr-TR')}
                                                    </div>
                                                </div>
                                                <div className="flex space-x-2">
                                                    <button
                                                        onClick={() => approveUser(u.id)}
                                                        disabled={actionLoading === u.id}
                                                        className="px-4 py-2 bg-trade-green/20 hover:bg-trade-green/40 text-trade-green rounded-lg font-bold disabled:opacity-50 flex items-center gap-2"
                                                    >
                                                        <CheckCircle size={16} />
                                                        Onayla
                                                    </button>
                                                    <button
                                                        onClick={() => openRejectDialog(u.id)}
                                                        disabled={actionLoading === u.id}
                                                        className="px-4 py-2 bg-trade-red/20 hover:bg-trade-red/40 text-trade-red rounded-lg font-bold disabled:opacity-50 flex items-center gap-2"
                                                    >
                                                        <X size={16} />
                                                        Reddet
                                                    </button>
                                                </div>
                                            </div>

                                            {/* Application Details */}
                                            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4 pt-4 border-t border-gray-800">
                                                <div className="bg-white/5 p-3 rounded-lg">
                                                    <div className="text-xs text-gray-500 mb-1">Portföy Büyüklüğü</div>
                                                    <div className="text-sm font-bold text-binance-yellow">
                                                        {u.portfolio_size === "0-10k" && "$0 - $10,000"}
                                                        {u.portfolio_size === "10k-50k" && "$10,000 - $50,000"}
                                                        {u.portfolio_size === "50k-250k" && "$50,000 - $250,000"}
                                                        {u.portfolio_size === "250k+" && "$250,000+"}
                                                        {!u.portfolio_size && "Belirtilmemiş"}
                                                    </div>
                                                </div>
                                                <div className="bg-white/5 p-3 rounded-lg">
                                                    <div className="text-xs text-gray-500 mb-1">Trading Deneyimi</div>
                                                    <div className="text-sm font-bold text-blue-400">
                                                        {u.trading_experience === "beginner" && "Yeni Başlayan (0-1 Yıl)"}
                                                        {u.trading_experience === "intermediate" && "Orta Seviye (1-3 Yıl)"}
                                                        {u.trading_experience === "advanced" && "Profesyonel (3+ Yıl)"}
                                                        {u.trading_experience === "institutional" && "Kurumsal / Fon Yönetimi"}
                                                        {!u.trading_experience && "Belirtilmemiş"}
                                                    </div>
                                                </div>
                                                <div className="bg-white/5 p-3 rounded-lg">
                                                    <div className="text-xs text-gray-500 mb-1">Referans</div>
                                                    <div className="text-sm font-bold text-green-400">
                                                        {u.referred_by || "Yok"}
                                                    </div>
                                                </div>
                                            </div>

                                            {/* Application Reason */}
                                            {u.application_reason && (
                                                <div className="mt-4 pt-4 border-t border-gray-800">
                                                    <div className="text-xs text-gray-500 mb-2">Başvuru Nedeni:</div>
                                                    <div className="text-sm text-gray-300 bg-white/5 p-3 rounded-lg italic">
                                                        "{u.application_reason}"
                                                    </div>
                                                </div>
                                            )}

                                            {u.binance_id && (
                                                <div className="mt-3 text-xs">
                                                    <span className="text-gray-500">Binance ID: </span>
                                                    <span className="text-binance-yellow font-mono">{u.binance_id}</span>
                                                </div>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Rejection Dialog */}
                        {showRejectDialog && (
                            <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4">
                                <div className="bg-binance-gray border border-trade-red/30 rounded-xl p-6 max-w-md w-full">
                                    <h3 className="text-xl font-bold text-trade-red mb-4 flex items-center gap-2">
                                        <AlertTriangle size={24} />
                                        Başvuruyu Reddet
                                    </h3>
                                    <p className="text-gray-400 mb-4">
                                        Kullanıcıya gönderilecek ret nedenini belirtin (opsiyonel):
                                    </p>
                                    <textarea
                                        value={rejectionReason}
                                        onChange={(e) => setRejectionReason(e.target.value)}
                                        placeholder="Örn: Portföy büyüklüğü minimum gereksinimleri karşılamıyor..."
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 text-white placeholder-gray-600 focus:border-trade-red focus:outline-none resize-none"
                                        rows={4}
                                    />
                                    <div className="flex gap-3 mt-6">
                                        <button
                                            onClick={() => {
                                                setShowRejectDialog(false);
                                                setRejectionReason("");
                                                setRejectingUserId(null);
                                            }}
                                            className="flex-1 bg-gray-700 hover:bg-gray-600 text-white py-3 rounded-lg font-bold"
                                        >
                                            İptal
                                        </button>
                                        <button
                                            onClick={handleRejectWithReason}
                                            disabled={actionLoading === rejectingUserId}
                                            className="flex-1 bg-trade-red hover:bg-trade-red/80 text-white py-3 rounded-lg font-bold disabled:opacity-50"
                                        >
                                            {actionLoading === rejectingUserId ? "Reddediliyor..." : "Reddet"}
                                        </button>
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* Status Widgets */}
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                            <div className="bg-binance-gray/50 p-4 rounded-xl border border-binance-gray">
                                <div className="text-gray-400 text-xs mb-1">Total Users</div>
                                <div className="text-2xl font-bold text-white">{allUsers.length}</div>
                            </div>
                            <div className="bg-binance-gray/50 p-4 rounded-xl border border-binance-gray">
                                <div className="text-gray-400 text-xs mb-1">Active Subs</div>
                                <div className="text-2xl font-bold text-binance-yellow">{revenueStats?.total_subscribers || 0}</div>
                            </div>
                            <div className="bg-binance-gray/50 p-4 rounded-xl border border-binance-gray">
                                <div className="text-gray-400 text-xs mb-1">System Load</div>
                                <div className="text-2xl font-bold text-blue-400">Normal</div>
                            </div>
                            <div className="bg-binance-gray/50 p-4 rounded-xl border border-binance-gray">
                                <div className="text-gray-400 text-xs mb-1">Trading Engine</div>
                                <div className="text-2xl font-bold text-trade-green">Active</div>
                            </div>
                        </div>

                        {/* Main Charts area */}
                        <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-4 gap-6">
                            <div className="lg:col-span-1"><SystemStatusWidget /></div>
                            <div className="lg:col-span-1"><PerformanceWidget /></div>
                            <div className="lg:col-span-1"><BacktestWidget /></div>
                            <div className="lg:col-span-1"><TimescaleStatsWidget /></div>
                        </div>
                    </div>
                )}


                {/* 2. USERS TAB */}
                {activeTab === "users" && (
                    <div className="space-y-4">
                        <div className="flex justify-between items-center bg-binance-gray/30 p-4 rounded-xl">
                            <div className="relative w-full max-w-md">
                                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" size={18} />
                                <input
                                    type="text"
                                    placeholder="Kullanıcı ara (Email, İsim, Binance ID)..."
                                    className="w-full bg-binance-black border border-gray-700 rounded-lg pl-10 pr-4 py-2 focus:ring-1 focus:ring-binance-yellow outline-none text-white placeholder-gray-600"
                                    value={searchQuery}
                                    onChange={(e) => setSearchQuery(e.target.value)}
                                />
                            </div>
                            <button onClick={fetchData} className="p-2 bg-binance-gray hover:bg-gray-700 rounded-lg text-white">
                                <RefreshCw size={18} className={isLoadingData ? "animate-spin" : ""} />
                            </button>
                        </div>

                        <div className="overflow-x-auto bg-binance-gray/30 rounded-xl border border-binance-gray">
                            <table className="w-full text-left text-sm">
                                <thead className="bg-binance-black/50 text-gray-400 uppercase text-xs">
                                    <tr>
                                        <th className="px-6 py-4">User</th>
                                        <th className="px-6 py-4">Role</th>
                                        <th className="px-6 py-4">Binance ID</th>
                                        <th className="px-6 py-4">Plan</th>
                                        <th className="px-6 py-4">Status</th>
                                        <th className="px-6 py-4 text-right">Actions</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-gray-800">
                                    {filteredUsers.map(u => (
                                        <tr key={u.id} className="hover:bg-binance-black/30 transition-colors">
                                            <td className="px-6 py-4">
                                                <div className="font-medium text-white">{u.email}</div>
                                                <div className="text-xs text-gray-500">{u.name || "-"}</div>
                                            </td>
                                            <td className="px-6 py-4">
                                                {editingUser === u.id ? (
                                                    <select
                                                        className="bg-binance-black border border-gray-600 rounded px-2 py-1 text-xs"
                                                        value={editForm.role || u.role}
                                                        onChange={(e) => setEditForm({ ...editForm, role: e.target.value })}
                                                    >
                                                        <option value="USER">USER</option>
                                                        <option value="ADMIN">ADMIN</option>
                                                        <option value="VIEWER">VIEWER</option>
                                                    </select>
                                                ) : (
                                                    <span className={`px-2 py-1 rounded text-xs font-bold ${u.role === 'SUPER_ADMIN' ? 'bg-purple-900/50 text-purple-400' : u.role === 'ADMIN' ? 'bg-binance-yellow/20 text-binance-yellow' : 'bg-gray-800 text-gray-400'}`}>
                                                        {u.role}
                                                    </span>
                                                )}
                                            </td>
                                            <td className="px-6 py-4 font-mono text-gray-400">
                                                {editingUser === u.id ? (
                                                    <input
                                                        type="text"
                                                        className="bg-binance-black border border-gray-600 rounded px-2 py-1 w-24 text-xs"
                                                        value={editForm.binance_id || u.binance_id || ""}
                                                        onChange={(e) => setEditForm({ ...editForm, binance_id: e.target.value })}
                                                    />
                                                ) : (
                                                    u.binance_id || "-"
                                                )}
                                            </td>
                                            <td className="px-6 py-4">
                                                {u.subscription?.plan === "FREE" ?
                                                    <span className="text-gray-500">Free</span> :
                                                    <span className="text-trade-green font-bold">{u.subscription?.plan}</span>
                                                }
                                            </td>
                                            <td className="px-6 py-4">
                                                {u.is_active ?
                                                    <span className="text-trade-green flex items-center"><CheckCircle size={12} className="mr-1" /> Active</span> :
                                                    <span className="text-trade-red flex items-center"><Ban size={12} className="mr-1" /> Inactive</span>
                                                }
                                            </td>
                                            <td className="px-6 py-4 text-right space-x-2">
                                                {editingUser === u.id ? (
                                                    <>
                                                        <button disabled={actionLoading === "update_user"} onClick={handleUpdateUser} className="text-trade-green hover:bg-trade-green/10 p-1 rounded"><Save size={16} /></button>
                                                        <button onClick={() => { setEditingUser(null); setEditForm({}); }} className="text-gray-400 hover:bg-gray-800 p-1 rounded"><X size={16} /></button>
                                                    </>
                                                ) : (
                                                    <button
                                                        disabled={u.role === "SUPER_ADMIN"}
                                                        onClick={() => {
                                                            setEditingUser(u.id);
                                                            setEditForm({ role: u.role, binance_id: u.binance_id });
                                                        }}
                                                        className="text-blue-400 hover:bg-blue-400/10 p-1 rounded disabled:opacity-30"
                                                    >
                                                        <Edit2 size={16} />
                                                    </button>
                                                )}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                )}


                {/* 3. FINANCE TAB */}
                {activeTab === "finance" && revenueStats && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div className="bg-binance-gray/30 p-6 rounded-xl border border-binance-gray">
                            <h3 className="text-lg font-bold mb-4 text-trade-green flex items-center">
                                <Wallet className="mr-2" size={20} /> Gelir Özeti
                            </h3>
                            <div className="space-y-4">
                                <div className="flex justify-between items-center p-4 bg-binance-black/50 rounded-lg">
                                    <span className="text-gray-400">Aylık Tekrarlayan (MRR)</span>
                                    <span className="text-2xl font-mono text-white">${parseFloat(revenueStats.monthly_recurring_revenue).toFixed(2)}</span>
                                </div>
                                <div className="flex justify-between items-center p-4 bg-binance-black/50 rounded-lg">
                                    <span className="text-gray-400">Yıllık Tahmini (ARR)</span>
                                    <span className="text-2xl font-mono text-gray-300">${parseFloat(revenueStats.annual_projected).toFixed(2)}</span>
                                </div>
                            </div>
                        </div>

                        <div className="bg-binance-gray/30 p-6 rounded-xl border border-binance-gray">
                            <h3 className="text-lg font-bold mb-4 text-binance-yellow flex items-center">
                                <Users className="mr-2" size={20} /> Abonelik Dağılımı
                            </h3>
                            <div className="grid grid-cols-2 gap-4">
                                {Object.entries(revenueStats.active_subscriptions || {}).map(([plan, count]) => (
                                    <div key={plan} className="bg-binance-black/50 p-4 rounded-lg text-center">
                                        <div className="text-gray-400 text-xs uppercase mb-1">{plan}</div>
                                        <div className="text-xl font-bold">{count as number}</div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                )}

                {/* 4. EXCHANGES TAB */}
                {activeTab === "exchanges" && (
                    <div className="space-y-6">
                        {/* Header */}
                        <div className="flex justify-between items-center">
                            <div>
                                <h2 className="text-xl font-bold text-orange-400 flex items-center">
                                    <Key size={24} className="mr-2" /> Borsa API Yönetimi
                                </h2>
                                <p className="text-sm text-gray-400 mt-1">
                                    Arbitraj ve çoklu borsa işlemleri için API bağlantılarını yönetin.
                                </p>
                            </div>
                            <button
                                onClick={() => setShowAddForm(!showAddForm)}
                                className="px-4 py-2 bg-orange-500 hover:bg-orange-600 text-white font-bold rounded-lg flex items-center gap-2"
                            >
                                <Plug size={16} />
                                {showAddForm ? "İptal" : "Yeni Bağlantı"}
                            </button>
                        </div>

                        {/* Add New Key Form */}
                        {showAddForm && (
                            <div className="bg-orange-500/10 border border-orange-500/30 rounded-xl p-6">
                                <h3 className="font-bold mb-4 text-orange-400">Yeni Borsa API Ekle</h3>
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                    <div>
                                        <label className="block text-sm text-gray-400 mb-2">Borsa</label>
                                        <select
                                            value={newKeyForm.exchange}
                                            onChange={(e) => setNewKeyForm({ ...newKeyForm, exchange: e.target.value })}
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-orange-400 outline-none"
                                        >
                                            {EXCHANGES.map(ex => (
                                                <option key={ex.id} value={ex.id}>{ex.logo} {ex.name}</option>
                                            ))}
                                        </select>
                                    </div>
                                    <div>
                                        <label className="block text-sm text-gray-400 mb-2">Etiket</label>
                                        <input
                                            type="text"
                                            value={newKeyForm.label}
                                            onChange={(e) => setNewKeyForm({ ...newKeyForm, label: e.target.value })}
                                            placeholder="Ana Hesap, Test, Arbitraj..."
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-orange-400 outline-none"
                                        />
                                    </div>
                                    <div>
                                        <label className="block text-sm text-gray-400 mb-2">API Key</label>
                                        <input
                                            type="text"
                                            value={newKeyForm.api_key}
                                            onChange={(e) => setNewKeyForm({ ...newKeyForm, api_key: e.target.value })}
                                            placeholder="vmPU..."
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 font-mono focus:border-orange-400 outline-none"
                                        />
                                    </div>
                                    <div>
                                        <label className="block text-sm text-gray-400 mb-2">API Secret</label>
                                        <input
                                            type="password"
                                            value={newKeyForm.api_secret}
                                            onChange={(e) => setNewKeyForm({ ...newKeyForm, api_secret: e.target.value })}
                                            placeholder="••••••••"
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 font-mono focus:border-orange-400 outline-none"
                                        />
                                    </div>
                                    {(newKeyForm.exchange === "OKX" || newKeyForm.exchange === "KUCOIN") && (
                                        <div className="md:col-span-2">
                                            <label className="block text-sm text-gray-400 mb-2">Passphrase (OKX/Kucoin için zorunlu)</label>
                                            <input
                                                type="password"
                                                value={newKeyForm.passphrase}
                                                onChange={(e) => setNewKeyForm({ ...newKeyForm, passphrase: e.target.value })}
                                                placeholder="••••••••"
                                                className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 font-mono focus:border-orange-400 outline-none"
                                            />
                                        </div>
                                    )}
                                    <div className="md:col-span-2 flex items-center gap-4">
                                        <label className="flex items-center gap-2 text-sm text-gray-400 cursor-pointer">
                                            <input
                                                type="checkbox"
                                                checked={newKeyForm.is_testnet}
                                                onChange={(e) => setNewKeyForm({ ...newKeyForm, is_testnet: e.target.checked })}
                                                className="w-4 h-4 rounded"
                                            />
                                            Testnet API (Demo mod)
                                        </label>
                                    </div>
                                </div>
                                <div className="flex gap-4 mt-6">
                                    <button
                                        onClick={addExchangeKey}
                                        disabled={actionLoading === "add_key"}
                                        className="flex-1 bg-orange-500 hover:bg-orange-600 text-white py-3 rounded-lg font-bold disabled:opacity-50"
                                    >
                                        {actionLoading === "add_key" ? "Ekleniyor..." : "API Kaydet"}
                                    </button>
                                    <button
                                        onClick={() => setShowAddForm(false)}
                                        className="px-6 bg-gray-700 hover:bg-gray-600 text-white py-3 rounded-lg font-bold"
                                    >
                                        İptal
                                    </button>
                                </div>
                            </div>
                        )}

                        {/* Existing Keys */}
                        <div className="bg-binance-gray/30 rounded-xl border border-binance-gray overflow-hidden">
                            <div className="p-4 border-b border-binance-gray bg-binance-black/50">
                                <h3 className="font-bold text-white">Kayıtlı Borsalar ({exchangeKeys.length})</h3>
                            </div>
                            {exchangeKeys.length === 0 ? (
                                <div className="p-12 text-center text-gray-500">
                                    <Key size={48} className="mx-auto mb-4 opacity-30" />
                                    <p>Henüz borsa bağlantısı yok</p>
                                    <p className="text-sm mt-1">Yukarıdaki "Yeni Bağlantı" butonuna tıklayın</p>
                                </div>
                            ) : (
                                <div className="divide-y divide-gray-800">
                                    {exchangeKeys.map(key => {
                                        const exchange = EXCHANGES.find(e => e.id === key.exchange);
                                        return (
                                            <div key={key.id} className="p-4 flex items-center justify-between hover:bg-binance-black/30">
                                                <div className="flex items-center gap-4">
                                                    <div className={`text-2xl ${exchange?.color}`}>{exchange?.logo}</div>
                                                    <div>
                                                        <div className="font-bold text-white flex items-center gap-2">
                                                            {exchange?.name || key.exchange}
                                                            {key.is_testnet && (
                                                                <span className="text-xs bg-yellow-500/20 text-yellow-400 px-2 py-0.5 rounded">TESTNET</span>
                                                            )}
                                                            <span className="text-xs text-gray-500">({key.label})</span>
                                                        </div>
                                                        <div className="text-sm text-gray-400 font-mono">{key.api_key_masked}</div>
                                                    </div>
                                                </div>
                                                <div className="flex items-center gap-3">
                                                    {/* Connection Status */}
                                                    <span className={`px-3 py-1 rounded-full text-xs font-bold ${key.connection_status === "CONNECTED" ? "bg-trade-green/20 text-trade-green" :
                                                        key.connection_status === "FAILED" ? "bg-trade-red/20 text-trade-red" :
                                                            "bg-gray-700 text-gray-400"
                                                        }`}>
                                                        {key.connection_status === "CONNECTED" ? "Bağlı" :
                                                            key.connection_status === "FAILED" ? "Hata" : "Bilinmiyor"}
                                                    </span>

                                                    {/* Test Button */}
                                                    <button
                                                        onClick={() => testExchangeKey(String(key.id))}
                                                        disabled={testingKey === String(key.id)}
                                                        className="p-2 bg-blue-500/20 hover:bg-blue-500/30 text-blue-400 rounded-lg"
                                                        title="Bağlantıyı Test Et"
                                                    >
                                                        {testingKey === String(key.id) ? (
                                                            <RefreshCw size={16} className="animate-spin" />
                                                        ) : (
                                                            <TestTube size={16} />
                                                        )}
                                                    </button>

                                                    {/* Toggle Active */}
                                                    <button
                                                        onClick={() => toggleExchangeKey(String(key.id))}
                                                        className={`p-2 rounded-lg ${key.is_active ? "bg-trade-green/20 text-trade-green" : "bg-gray-700 text-gray-400"}`}
                                                        title={key.is_active ? "Aktif - Tıkla pasif yap" : "Pasif - Tıkla aktif yap"}
                                                    >
                                                        {key.is_active ? <ToggleRight size={16} /> : <ToggleLeft size={16} />}
                                                    </button>

                                                    {/* Delete Button */}
                                                    <button
                                                        onClick={() => deleteExchangeKey(String(key.id))}
                                                        className="p-2 bg-trade-red/20 hover:bg-trade-red/30 text-trade-red rounded-lg"
                                                        title="Sil"
                                                    >
                                                        <Trash2 size={16} />
                                                    </button>
                                                </div>
                                            </div>
                                        );
                                    })}
                                </div>
                            )}
                        </div>

                        {/* Security Warning */}
                        <div className="bg-yellow-500/10 border border-yellow-500/20 p-4 rounded-lg">
                            <div className="flex gap-3">
                                <AlertTriangle className="text-yellow-500 flex-shrink-0" />
                                <div className="text-sm text-yellow-200/80">
                                    <p className="font-bold mb-1">Güvenlik Uyarısı:</p>
                                    <ul className="list-disc pl-4 space-y-1">
                                        <li>API key'lerinize sadece <strong>Spot Trading</strong> izni verin.</li>
                                        <li>Asla <strong>Withdrawal</strong> (Para Çekme) izni VERMEYİN.</li>
                                        <li>IP kısıtlaması kullanmanız şiddetle önerilir.</li>
                                        <li>Her borsa için ayrı API key oluşturun.</li>
                                    </ul>
                                </div>
                            </div>
                        </div>
                    </div>
                )}

                {/* 5. SYSTEM TAB */}
                {activeTab === "system" && systemConfig && (
                    <div className="max-w-2xl mx-auto space-y-6">
                        <div className="bg-binance-gray/30 p-6 rounded-xl border border-binance-gray">
                            <h3 className="text-lg font-bold mb-6 text-blue-400 flex items-center">
                                <Settings className="mr-2" size={20} /> Sistem Kontrolleri
                            </h3>

                            <div className="space-y-6">
                                {/* Maintenance Mode */}
                                <div className="flex items-center justify-between p-4 bg-binance-black/50 rounded-lg border border-gray-800">
                                    <div>
                                        <div className="font-medium text-white">Bakım Modu</div>
                                        <div className="text-xs text-gray-500 mt-1">Sistemi tüm kullanıcılar için kilitler (Admin hariç).</div>
                                    </div>
                                    <button
                                        onClick={() => toggleSystemSetting("maintenance_mode")}
                                        disabled={actionLoading === "maintenance_mode"}
                                        className={`px-4 py-2 rounded-lg font-bold text-sm transition-all ${systemConfig.maintenance_mode ? 'bg-trade-red text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'}`}
                                    >
                                        {systemConfig.maintenance_mode ? "BAKIMDA" : "AKTİF"}
                                    </button>
                                </div>

                                {/* Trading Enabled */}
                                <div className="flex items-center justify-between p-4 bg-binance-black/50 rounded-lg border border-gray-800">
                                    <div>
                                        <div className="font-medium text-white">Alım/Satım Motoru</div>
                                        <div className="text-xs text-gray-500 mt-1">Tüm botların ve kullanıcıların işlem yapmasını durdurur.</div>
                                    </div>
                                    <button
                                        onClick={() => toggleSystemSetting("trading_enabled")}
                                        disabled={actionLoading === "trading_enabled"}
                                        className={`px-4 py-2 rounded-lg font-bold text-sm transition-all ${systemConfig.trading_enabled ? 'bg-trade-green text-black' : 'bg-trade-red text-white'}`}
                                    >
                                        {systemConfig.trading_enabled ? "AÇIK" : "KAPALI"}
                                    </button>
                                </div>

                                {/* New Registrations */}
                                <div className="flex items-center justify-between p-4 bg-binance-black/50 rounded-lg border border-gray-800">
                                    <div>
                                        <div className="font-medium text-white">Yeni Kayıtlar</div>
                                        <div className="text-xs text-gray-500 mt-1">Yeni kullanıcı kaydını açar/kapatır.</div>
                                    </div>
                                    <button
                                        onClick={() => toggleSystemSetting("new_registrations_enabled")}
                                        disabled={actionLoading === "new_registrations_enabled"}
                                        className={`px-4 py-2 rounded-lg font-bold text-sm transition-all ${systemConfig.new_registrations_enabled ? 'bg-blue-500 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'}`}
                                    >
                                        {systemConfig.new_registrations_enabled ? "AÇIK" : "KAPALI"}
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* Telegram Bot Settings */}
                        <div className="bg-binance-gray/30 p-6 rounded-xl border border-binance-gray">
                            <h3 className="text-lg font-bold mb-6 text-cyan-400 flex items-center">
                                <svg className="mr-2 w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
                                    <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69a.2.2 0 00-.05-.18c-.06-.05-.14-.03-.21-.02-.09.02-1.49.95-4.22 2.79-.4.27-.76.41-1.08.4-.36-.01-1.04-.2-1.55-.37-.63-.2-1.12-.31-1.08-.66.02-.18.27-.36.74-.55 2.92-1.27 4.86-2.11 5.83-2.51 2.78-1.16 3.35-1.36 3.73-1.36.08 0 .27.02.39.12.1.08.13.19.14.27-.01.06.01.24 0 .38z" />
                                </svg>
                                Telegram Bot Ayarları
                            </h3>
                            <div className="space-y-4">
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Bot Token</label>
                                    <input
                                        type="password"
                                        placeholder="123456789:ABCdefGHIjklMNO..."
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-cyan-400 outline-none font-mono"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Admin Chat ID</label>
                                    <input
                                        type="text"
                                        placeholder="-1001234567890"
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-cyan-400 outline-none font-mono"
                                    />
                                </div>
                                <button className="w-full bg-cyan-500 text-white py-3 rounded-lg font-bold hover:bg-cyan-600 transition-colors">
                                    Telegram Ayarlarını Kaydet
                                </button>
                            </div>
                        </div>

                        {/* Email SMTP Settings */}
                        <div className="bg-binance-gray/30 p-6 rounded-xl border border-binance-gray">
                            <h3 className="text-lg font-bold mb-6 text-pink-400 flex items-center">
                                <svg className="mr-2 w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                                </svg>
                                E-posta (SMTP) Ayarları
                            </h3>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">SMTP Host</label>
                                    <input
                                        type="text"
                                        placeholder="smtp.gmail.com"
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-pink-400 outline-none"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">SMTP Port</label>
                                    <input
                                        type="number"
                                        placeholder="587"
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-pink-400 outline-none"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">E-posta Adresi</label>
                                    <input
                                        type="email"
                                        placeholder="noreply@lifecycle.tr"
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-pink-400 outline-none"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Şifre / App Password</label>
                                    <input
                                        type="password"
                                        placeholder="••••••••"
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-pink-400 outline-none"
                                    />
                                </div>
                            </div>
                            <button className="w-full mt-4 bg-pink-500 text-white py-3 rounded-lg font-bold hover:bg-pink-600 transition-colors">
                                E-posta Ayarlarını Kaydet
                            </button>
                        </div>

                        {/* AI & Trading Settings */}
                        <div className="bg-binance-gray/30 p-6 rounded-xl border border-binance-gray">
                            <h3 className="text-lg font-bold mb-6 text-purple-400 flex items-center">
                                <svg className="mr-2 w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                                </svg>
                                AI & Trading Parametreleri
                            </h3>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Min. Güven Skoru (%)</label>
                                    <input
                                        type="number"
                                        defaultValue="70"
                                        min="50"
                                        max="95"
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-purple-400 outline-none"
                                    />
                                    <p className="text-xs text-gray-500 mt-1">Sinyalin işleme alınması için gereken minimum güven</p>
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Max. Pozisyon Sayısı</label>
                                    <input
                                        type="number"
                                        defaultValue="10"
                                        min="1"
                                        max="50"
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-purple-400 outline-none"
                                    />
                                    <p className="text-xs text-gray-500 mt-1">Aynı anda maksimum açık pozisyon</p>
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Varsayılan Stop-Loss (%)</label>
                                    <input
                                        type="number"
                                        defaultValue="2"
                                        step="0.5"
                                        min="0.5"
                                        max="10"
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-purple-400 outline-none"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Varsayılan Take-Profit (%)</label>
                                    <input
                                        type="number"
                                        defaultValue="3"
                                        step="0.5"
                                        min="1"
                                        max="20"
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-purple-400 outline-none"
                                    />
                                </div>
                            </div>
                            <button className="w-full mt-4 bg-purple-500 text-white py-3 rounded-lg font-bold hover:bg-purple-600 transition-colors">
                                Trading Parametrelerini Kaydet
                            </button>
                        </div>
                    </div>
                )}

                {/* REFERRALS TAB */}
                {activeTab === "referrals" && (
                    <div className="space-y-6">
                        {/* Stats */}
                        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                            {[
                                { label: "Toplam Referans", value: "247", change: "+12", color: "text-pink-400" },
                                { label: "Aktif Kullanıcılar", value: "189", change: "+8", color: "text-trade-green" },
                                { label: "Toplam Komisyon", value: "$4,350", change: "+$230", color: "text-binance-yellow" },
                                { label: "Bu Ay Kayıt", value: "34", change: "+5", color: "text-blue-400" }
                            ].map((stat, idx) => (
                                <div key={idx} className="bg-binance-gray/30 p-5 rounded-xl border border-binance-gray">
                                    <div className="text-sm text-gray-400">{stat.label}</div>
                                    <div className={`text-2xl font-bold mt-1 ${stat.color}`}>{stat.value}</div>
                                    <div className="text-xs text-trade-green mt-1">{stat.change} bu hafta</div>
                                </div>
                            ))}
                        </div>

                        {/* Top Referrers */}
                        <div className="bg-binance-gray/30 rounded-xl border border-binance-gray p-6">
                            <h3 className="text-lg font-bold mb-4 flex items-center gap-2 text-pink-400">
                                🏆 En İyi Referansçılar
                            </h3>
                            <div className="space-y-3">
                                {[
                                    { rank: 1, name: "Ahmet Y.", code: "REF-001234", referrals: 45, earnings: "$890" },
                                    { rank: 2, name: "Mehmet K.", code: "REF-002341", referrals: 38, earnings: "$720" },
                                    { rank: 3, name: "Ayşe S.", code: "REF-003412", referrals: 32, earnings: "$640" },
                                    { rank: 4, name: "Fatma D.", code: "REF-004123", referrals: 28, earnings: "$560" },
                                    { rank: 5, name: "Ali R.", code: "REF-005234", referrals: 24, earnings: "$480" }
                                ].map(user => (
                                    <div key={user.rank} className="flex items-center justify-between p-4 bg-binance-black/50 rounded-lg">
                                        <div className="flex items-center gap-4">
                                            <div className={`w-8 h-8 rounded-full flex items-center justify-center font-bold ${user.rank === 1 ? "bg-yellow-500 text-black" :
                                                user.rank === 2 ? "bg-gray-400 text-black" :
                                                    user.rank === 3 ? "bg-orange-600 text-white" :
                                                        "bg-binance-gray text-gray-400"
                                                }`}>
                                                {user.rank}
                                            </div>
                                            <div>
                                                <div className="font-medium">{user.name}</div>
                                                <div className="text-xs text-gray-500 font-mono">{user.code}</div>
                                            </div>
                                        </div>
                                        <div className="text-right">
                                            <div className="font-bold text-pink-400">{user.referrals} kişi</div>
                                            <div className="text-xs text-trade-green">{user.earnings}</div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>

                        {/* Recent Referrals */}
                        <div className="bg-binance-gray/30 rounded-xl border border-binance-gray overflow-hidden">
                            <div className="p-4 border-b border-binance-gray">
                                <h3 className="font-bold">Son Referanslar</h3>
                            </div>
                            <table className="w-full">
                                <thead className="bg-binance-black/50">
                                    <tr>
                                        <th className="text-left p-3 text-gray-400 text-sm">Tarih</th>
                                        <th className="text-left p-3 text-gray-400 text-sm">Yeni Üye</th>
                                        <th className="text-left p-3 text-gray-400 text-sm">Referansçı</th>
                                        <th className="text-left p-3 text-gray-400 text-sm">Plan</th>
                                        <th className="text-left p-3 text-gray-400 text-sm">Komisyon</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {[
                                        { date: "14.12.2024", newUser: "yeni@email.com", referrer: "Ahmet Y.", plan: "Pro", commission: "$15.80" },
                                        { date: "14.12.2024", newUser: "user2@email.com", referrer: "Mehmet K.", plan: "Starter", commission: "$5.80" },
                                        { date: "13.12.2024", newUser: "trader@email.com", referrer: "Ayşe S.", plan: "Enterprise", commission: "$39.80" }
                                    ].map((ref, idx) => (
                                        <tr key={idx} className="border-t border-gray-800">
                                            <td className="p-3 text-sm">{ref.date}</td>
                                            <td className="p-3 text-sm">{ref.newUser}</td>
                                            <td className="p-3 text-sm text-pink-400">{ref.referrer}</td>
                                            <td className="p-3"><span className="px-2 py-1 bg-purple-500/20 text-purple-400 rounded text-xs">{ref.plan}</span></td>
                                            <td className="p-3 text-sm text-trade-green font-medium">{ref.commission}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                )}

                {/* AUDIT LOG TAB */}
                {activeTab === "audit" && (
                    <div className="space-y-6">
                        {/* Filters */}
                        <div className="flex flex-wrap gap-4 items-center">
                            <select className="bg-binance-gray border border-binance-gray rounded-lg px-4 py-2">
                                <option>Tüm İşlemler</option>
                                <option>Kullanıcı İşlemleri</option>
                                <option>Admin İşlemleri</option>
                                <option>Sistem İşlemleri</option>
                                <option>Güvenlik</option>
                            </select>
                            <select className="bg-binance-gray border border-binance-gray rounded-lg px-4 py-2">
                                <option>Son 24 Saat</option>
                                <option>Son 7 Gün</option>
                                <option>Son 30 Gün</option>
                                <option>Tüm Zamanlar</option>
                            </select>
                            <button className="ml-auto px-4 py-2 bg-binance-gray rounded-lg flex items-center gap-2 hover:bg-gray-700">
                                📥 Dışa Aktar
                            </button>
                        </div>

                        {/* Log Table */}
                        <div className="bg-binance-gray/30 rounded-xl border border-binance-gray overflow-hidden">
                            <table className="w-full">
                                <thead className="bg-binance-black/50">
                                    <tr>
                                        <th className="text-left p-4 text-gray-400 text-sm">Zaman</th>
                                        <th className="text-left p-4 text-gray-400 text-sm">Kullanıcı</th>
                                        <th className="text-left p-4 text-gray-400 text-sm">İşlem</th>
                                        <th className="text-left p-4 text-gray-400 text-sm hidden md:table-cell">Detay</th>
                                        <th className="text-left p-4 text-gray-400 text-sm hidden lg:table-cell">IP</th>
                                        <th className="text-left p-4 text-gray-400 text-sm">Sonuç</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {[
                                        { time: "14:32:15", user: "superadmin@lifecycle.tr", action: "Kullanıcı Onaylandı", detail: "user@email.com onaylandı", ip: "88.xxx.xxx.123", result: "success" },
                                        { time: "14:28:00", user: "admin@lifecycle.tr", action: "Sistem Ayarı Değişti", detail: "maintenance_mode: false -> true", ip: "88.xxx.xxx.124", result: "success" },
                                        { time: "14:15:22", user: "trader@email.com", action: "API Key Eklendi", detail: "Binance SPOT API", ip: "185.xxx.xxx.45", result: "success" },
                                        { time: "14:10:00", user: "user@email.com", action: "Başarısız Giriş", detail: "Yanlış şifre (2. deneme)", ip: "91.xxx.xxx.78", result: "failed" },
                                        { time: "13:55:30", user: "superadmin@lifecycle.tr", action: "Exchange API Test", detail: "Binance bağlantı testi", ip: "88.xxx.xxx.123", result: "success" },
                                        { time: "13:45:00", user: "System", action: "Otomatik Backup", detail: "Veritabanı yedeği alındı", ip: "127.0.0.1", result: "success" },
                                        { time: "13:30:00", user: "trader@email.com", action: "Bot Başlatıldı", detail: "Otomatik mod, SPOT", ip: "185.xxx.xxx.45", result: "success" }
                                    ].map((log, idx) => (
                                        <tr key={idx} className="border-t border-gray-800 hover:bg-binance-black/30">
                                            <td className="p-4 font-mono text-sm text-gray-400">{log.time}</td>
                                            <td className="p-4 text-sm">
                                                <span className={log.user.includes("admin") ? "text-purple-400" : log.user === "System" ? "text-cyan-400" : "text-white"}>
                                                    {log.user}
                                                </span>
                                            </td>
                                            <td className="p-4 text-sm font-medium">{log.action}</td>
                                            <td className="p-4 text-sm text-gray-400 hidden md:table-cell">{log.detail}</td>
                                            <td className="p-4 text-sm font-mono text-gray-500 hidden lg:table-cell">{log.ip}</td>
                                            <td className="p-4">
                                                <span className={`px-2 py-1 rounded-full text-xs ${log.result === "success" ? "bg-trade-green/20 text-trade-green" : "bg-trade-red/20 text-trade-red"
                                                    }`}>
                                                    {log.result === "success" ? "Başarılı" : "Başarısız"}
                                                </span>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>

                        {/* Pagination */}
                        <div className="flex items-center justify-between">
                            <span className="text-sm text-gray-400">Toplam 1,234 kayıt</span>
                            <div className="flex gap-2">
                                <button className="px-3 py-1 bg-binance-gray rounded hover:bg-gray-700">←</button>
                                <button className="px-3 py-1 bg-binance-yellow text-black rounded font-bold">1</button>
                                <button className="px-3 py-1 bg-binance-gray rounded hover:bg-gray-700">2</button>
                                <button className="px-3 py-1 bg-binance-gray rounded hover:bg-gray-700">3</button>
                                <button className="px-3 py-1 bg-binance-gray rounded hover:bg-gray-700">→</button>
                            </div>
                        </div>
                    </div>
                )}
            </main>
        </div>
    );
}
