"use client";

import { useState, useEffect } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { useRouter } from "next/navigation";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { Shield, Filter, Search, Download, AlertCircle, Loader2, Eye, Calendar, User, Activity } from "lucide-react";



interface AuditLog {
    id: number;
    user_id: number | null;
    admin_id: number | null;
    action: string;
    resource_type: string | null;
    resource_id: string | null;
    details: any;
    ip_address: string | null;
    user_agent: string | null;
    status: string;
    error_message: string | null;
    timestamp: string;
}

export default function AuditLogsPage() {
    const { user, token, isAuthenticated } = useAuth();
    const router = useRouter();
    const { sendCommand } = useBackendWebSocket();
    const { dataVersion } = useStore();

    const [logs, setLogs] = useState<AuditLog[]>([]);
    const [stats, setStats] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    // Filters
    const [filterUserId, setFilterUserId] = useState("");
    const [filterAction, setFilterAction] = useState("");
    const [filterStatus, setFilterStatus] = useState("");
    const [searchQuery, setSearchQuery] = useState("");
    const [limit, setLimit] = useState(50);

    // Selected log for details
    const [selectedLog, setSelectedLog] = useState<AuditLog | null>(null);

    useEffect(() => {
        if (!isAuthenticated) {
            router.push("/login");
            return;
        }
        fetchLogs();
        fetchStats();
    }, [isAuthenticated, filterUserId, filterAction, filterStatus, limit, dataVersion]);

    const fetchLogs = async () => {
        setLoading(true);
        try {
            // Note: Filters (params) are not fully implemented in sendCommand/backend yet in this simple refactor.
            // Assuming basic fetch for now or we would need to pass filter args.
            // Backend "ADMIN_GET_AUDIT_LOGS" currently ignores args in my implementation.
            // But we should pass them anyway for future proofing if extended.
            const filterParams = {
                user_id: filterUserId,
                action: filterAction,
                limit: limit
            };
            const data = await sendCommand<{ logs: AuditLog[], total: number }>("ADMIN_GET_AUDIT_LOGS", filterParams);

            if (data && data.logs) {
                setLogs(data.logs);
            } else {
                setLogs([]);
            }
        } catch (err: any) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    const fetchStats = async () => {
        try {
            const data = await sendCommand("ADMIN_GET_AUDIT_STATS", {});
            if (data) setStats(data);
        } catch (err) {
            // console.error("Failed to fetch stats:", err);

        }
    };

    const getStatusColor = (status: string) => {
        switch (status) {
            case "SUCCESS":
                return "text-green-500 bg-green-500/10";
            case "FAILED":
                return "text-red-500 bg-red-500/10";
            case "PENDING":
                return "text-yellow-500 bg-yellow-500/10";
            default:
                return "text-gray-500 bg-gray-500/10";
        }
    };

    const getActionIcon = (action: string) => {
        if (action.includes("LOGIN")) return "🔐";
        if (action.includes("REGISTER")) return "📝";
        if (action.includes("APPROVED")) return "✅";
        if (action.includes("REJECTED")) return "❌";
        if (action.includes("2FA")) return "🛡️";
        if (action.includes("SESSION")) return "💻";
        return "📋";
    };

    const filteredLogs = logs.filter(log => {
        if (filterStatus && log.status !== filterStatus) return false;
        if (searchQuery) {
            const query = searchQuery.toLowerCase();
            return (
                log.action.toLowerCase().includes(query) ||
                log.ip_address?.toLowerCase().includes(query) ||
                log.resource_type?.toLowerCase().includes(query)
            );
        }
        return true;
    });

    return (
        <div className="min-h-screen bg-gradient-to-br from-[#0B0E11] via-[#1a1d29] to-[#0B0E11] text-white p-6">
            <div className="max-w-7xl mx-auto">
                {/* Header */}
                <div className="mb-8">
                    <button
                        onClick={() => router.back()}
                        className="text-gray-400 hover:text-white mb-4"
                    >
                        ← Geri
                    </button>
                    <div className="flex items-center justify-between">
                        <div>
                            <h1 className="text-3xl font-bold flex items-center gap-3">
                                <Shield className="w-8 h-8 text-binance-yellow" />
                                Denetim Günlükleri
                            </h1>
                            <p className="text-gray-400 mt-2">
                                Güvenlik ve uyumluluk denetim izi
                            </p>
                        </div>
                    </div>
                </div>

                {/* Stats Cards */}
                {stats && (
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
                        <div className="bg-[#1a1d29] p-6 rounded-xl border border-gray-800">
                            <div className="text-gray-400 text-sm mb-1">Toplam Log</div>
                            <div className="text-2xl font-bold">{stats.total_logs?.toLocaleString()}</div>
                        </div>
                        <div className="bg-green-500/10 border border-green-500/30 p-6 rounded-xl">
                            <div className="text-gray-400 text-sm mb-1">Başarılı</div>
                            <div className="text-2xl font-bold text-green-500">{stats.successful_actions?.toLocaleString()}</div>
                        </div>
                        <div className="bg-red-500/10 border border-red-500/30 p-6 rounded-xl">
                            <div className="text-gray-400 text-sm mb-1">Başarısız</div>
                            <div className="text-2xl font-bold text-red-500">{stats.failed_actions?.toLocaleString()}</div>
                        </div>
                        <div className="bg-blue-500/10 border border-blue-500/30 p-6 rounded-xl">
                            <div className="text-gray-400 text-sm mb-1">Başarı Oranı</div>
                            <div className="text-2xl font-bold text-blue-500">{stats.success_rate}</div>
                        </div>
                    </div>
                )}

                {/* Filters */}
                <div className="bg-[#1a1d29] p-6 rounded-xl border border-gray-800 mb-6">
                    <div className="flex items-center gap-2 mb-4">
                        <Filter className="w-5 h-5 text-binance-yellow" />
                        <h3 className="font-semibold">Filtreler</h3>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
                        <div className="relative">
                            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                            <input
                                type="text"
                                placeholder="Ara..."
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                className="w-full bg-[#0B0E11] border border-gray-800 rounded-lg pl-10 pr-4 py-2 focus:outline-none focus:border-binance-yellow"
                            />
                        </div>

                        <input
                            type="text"
                            placeholder="Kullanıcı ID"
                            value={filterUserId}
                            onChange={(e) => setFilterUserId(e.target.value)}
                            className="w-full bg-[#0B0E11] border border-gray-800 rounded-lg px-4 py-2 focus:outline-none focus:border-binance-yellow"
                        />

                        <select
                            value={filterAction}
                            onChange={(e) => setFilterAction(e.target.value)}
                            className="w-full bg-[#0B0E11] border border-gray-800 rounded-lg px-4 py-2 focus:outline-none focus:border-binance-yellow"
                        >
                            <option value="">Tüm İşlemler</option>
                            <option value="USER_LOGIN_SUCCESS">Giriş Başarılı</option>
                            <option value="USER_LOGIN_FAILED">Giriş Başarısız</option>
                            <option value="USER_REGISTERED">Kullanıcı Kaydı</option>
                            <option value="USER_APPROVED">Kullanıcı Onayı</option>
                            <option value="USER_REJECTED">Kullanıcı Reddi</option>
                        </select>

                        <select
                            value={filterStatus}
                            onChange={(e) => setFilterStatus(e.target.value)}
                            className="w-full bg-[#0B0E11] border border-gray-800 rounded-lg px-4 py-2 focus:outline-none focus:border-binance-yellow"
                        >
                            <option value="">Tüm Durumlar</option>
                            <option value="SUCCESS">Başarılı</option>
                            <option value="FAILED">Başarısız</option>
                            <option value="PENDING">Bekliyor</option>
                        </select>

                        <select
                            value={limit}
                            onChange={(e) => setLimit(Number(e.target.value))}
                            className="w-full bg-[#0B0E11] border border-gray-800 rounded-lg px-4 py-2 focus:outline-none focus:border-binance-yellow"
                        >
                            <option value="50">50 log</option>
                            <option value="100">100 log</option>
                            <option value="200">200 log</option>
                            <option value="500">500 log</option>
                        </select>
                    </div>
                </div>

                {/* Error Message */}
                {error && (
                    <div className="bg-red-500/10 border border-red-500/30 p-4 rounded-xl mb-6 flex items-center gap-3">
                        <AlertCircle className="w-5 h-5 text-red-500" />
                        <p className="text-red-500">{error}</p>
                    </div>
                )}

                {/* Logs Table */}
                {loading ? (
                    <div className="flex items-center justify-center py-20">
                        <Loader2 className="w-8 h-8 animate-spin text-binance-yellow" />
                    </div>
                ) : filteredLogs.length === 0 ? (
                    <div className="bg-[#1a1d29] p-12 rounded-xl border border-gray-800 text-center">
                        <Shield className="w-16 h-16 text-gray-600 mx-auto mb-4" />
                        <p className="text-gray-400">Denetim logu bulunamadı</p>
                    </div>
                ) : (
                    <div className="bg-[#1a1d29] rounded-xl border border-gray-800 overflow-hidden">
                        <div className="overflow-x-auto">
                            <table className="w-full">
                                <thead className="bg-[#0B0E11]">
                                    <tr>
                                        <th className="px-6 py-4 text-left text-sm font-semibold text-gray-400">Zaman</th>
                                        <th className="px-6 py-4 text-left text-sm font-semibold text-gray-400">İşlem</th>
                                        <th className="px-6 py-4 text-left text-sm font-semibold text-gray-400">Kullanıcı</th>
                                        <th className="px-6 py-4 text-left text-sm font-semibold text-gray-400">IP Adresi</th>
                                        <th className="px-6 py-4 text-left text-sm font-semibold text-gray-400">Durum</th>
                                        <th className="px-6 py-4 text-left text-sm font-semibold text-gray-400">Detay</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-gray-800">
                                    {filteredLogs.map((log) => (
                                        <tr key={log.id} className="hover:bg-[#0B0E11]/50 transition-colors">
                                            <td className="px-6 py-4 text-sm text-gray-400">
                                                {new Date(log.timestamp).toLocaleString()}
                                            </td>
                                            <td className="px-6 py-4">
                                                <div className="flex items-center gap-2">
                                                    <span className="text-xl">{getActionIcon(log.action)}</span>
                                                    <span className="text-sm font-medium">{log.action}</span>
                                                </div>
                                            </td>
                                            <td className="px-6 py-4 text-sm">
                                                {log.user_id ? `User #${log.user_id}` : log.admin_id ? `Admin #${log.admin_id}` : "-"}
                                            </td>
                                            <td className="px-6 py-4 text-sm text-gray-400">
                                                {log.ip_address || "-"}
                                            </td>
                                            <td className="px-6 py-4">
                                                <span className={`px-3 py-1 rounded-full text-xs font-semibold ${getStatusColor(log.status)}`}>
                                                    {log.status}
                                                </span>
                                            </td>
                                            <td className="px-6 py-4">
                                                <button
                                                    onClick={() => setSelectedLog(log)}
                                                    className="text-binance-yellow hover:text-yellow-400 transition-colors"
                                                >
                                                    <Eye className="w-5 h-5" />
                                                </button>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                )}

                {/* Details Modal */}
                {selectedLog && (
                    <div className="fixed inset-0 bg-black/80 flex items-center justify-center p-6 z-50" onClick={() => setSelectedLog(null)}>
                        <div className="bg-[#1a1d29] rounded-xl border border-gray-800 max-w-2xl w-full max-h-[80vh] overflow-y-auto p-6" onClick={(e) => e.stopPropagation()}>
                            <h3 className="text-xl font-bold mb-4">Denetim Logu Detayları</h3>

                            <div className="space-y-4">
                                <div>
                                    <div className="text-sm text-gray-400 mb-1">İşlem</div>
                                    <div className="font-semibold">{selectedLog.action}</div>
                                </div>

                                <div className="grid grid-cols-2 gap-4">
                                    <div>
                                        <div className="text-sm text-gray-400 mb-1">Kullanıcı ID</div>
                                        <div>{selectedLog.user_id || "-"}</div>
                                    </div>
                                    <div>
                                        <div className="text-sm text-gray-400 mb-1">Admin ID</div>
                                        <div>{selectedLog.admin_id || "-"}</div>
                                    </div>
                                </div>

                                <div>
                                    <div className="text-sm text-gray-400 mb-1">IP Adresi</div>
                                    <div>{selectedLog.ip_address || "-"}</div>
                                </div>

                                <div>
                                    <div className="text-sm text-gray-400 mb-1">Tarayıcı Bilgisi</div>
                                    <div className="text-sm">{selectedLog.user_agent || "-"}</div>
                                </div>

                                <div>
                                    <div className="text-sm text-gray-400 mb-1">Durum</div>
                                    <span className={`px-3 py-1 rounded-full text-xs font-semibold ${getStatusColor(selectedLog.status)}`}>
                                        {selectedLog.status}
                                    </span>
                                </div>

                                {selectedLog.error_message && (
                                    <div>
                                        <div className="text-sm text-gray-400 mb-1">Hata Mesajı</div>
                                        <div className="text-red-500">{selectedLog.error_message}</div>
                                    </div>
                                )}

                                {selectedLog.details && (
                                    <div>
                                        <div className="text-sm text-gray-400 mb-1">Detaylar</div>
                                        <pre className="bg-[#0B0E11] p-4 rounded-lg text-xs overflow-x-auto">
                                            {JSON.stringify(selectedLog.details, null, 2)}
                                        </pre>
                                    </div>
                                )}

                                <div>
                                    <div className="text-sm text-gray-400 mb-1">Zaman Damgası</div>
                                    <div>{new Date(selectedLog.timestamp).toLocaleString()}</div>
                                </div>
                            </div>

                            <button
                                onClick={() => setSelectedLog(null)}
                                className="mt-6 w-full bg-gray-800 hover:bg-gray-700 text-white py-3 rounded-xl font-semibold transition-all"
                            >
                                Kapat
                            </button>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}
