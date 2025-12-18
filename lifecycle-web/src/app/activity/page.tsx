"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    FileText, ChevronLeft, Download, Filter, Calendar,
    Search, ChevronDown, TrendingUp, TrendingDown, Activity
} from "lucide-react";

interface AuditLogEntry {
    id: string;
    timestamp: string;
    action: string;
    category: string;
    details: string;
    ip: string;
    result: "success" | "failed";
}

export default function ActivityPage() {
    const router = useRouter();
    const { user, token, isAuthenticated, isLoading } = useAuth();
    const { sendCommand, connected } = useBackendWebSocket();

    const [logs, setLogs] = useState<AuditLogEntry[]>([]);
    const [filter, setFilter] = useState("all");
    const [dateRange, setDateRange] = useState("7d");
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [isAuthenticated, isLoading, router]);

    const fetchLogs = useCallback(async () => {
        if (!connected) return;
        setLoading(true);
        try {
            const result = await sendCommand("GET_USER_ACTIVITY", { range: dateRange });
            if (result.success && Array.isArray(result.data)) {
                setLogs(result.data);
            } else {
                // Fallback demo data
                setLogs([
                    {
                        id: "1",
                        timestamp: new Date().toISOString().replace("T", " ").slice(0, 19),
                        action: "Oturum Açma",
                        category: "auth",
                        details: "Chrome, Windows",
                        ip: "88.xxx.xxx.123",
                        result: "success"
                    }
                ]);
            }
        } catch (e) {
            console.error("Activity fetch error:", e);
        } finally {
            setLoading(false);
        }
    }, [sendCommand, connected, dateRange]);

    // Fetch logs on connect and dateRange change
    useEffect(() => {
        fetchLogs();
    }, [fetchLogs]);

    const filteredLogs = logs.filter(log => {
        if (filter === "all") return true;
        return log.category === filter;
    });

    const getCategoryIcon = (category: string) => {
        switch (category) {
            case "trading": return <TrendingUp size={16} className="text-trade-green" />;
            case "auth": return <Activity size={16} className="text-blue-400" />;
            case "settings": return <Activity size={16} className="text-purple-400" />;
            case "security": return <Activity size={16} className="text-yellow-500" />;
            default: return <Activity size={16} className="text-gray-400" />;
        }
    };

    if (isLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <FileText size={48} className="text-binance-yellow animate-pulse" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {/* Header */}
            <header className="bg-binance-gray/50 border-b border-binance-gray sticky top-0 z-50">
                <div className="max-w-5xl mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-4">
                            <button
                                onClick={() => router.back()}
                                className="p-2 hover:bg-binance-gray rounded-lg transition-colors"
                            >
                                <ChevronLeft size={20} />
                            </button>
                            <div className="flex items-center space-x-3">
                                <FileText size={24} className="text-binance-yellow" />
                                <div>
                                    <h1 className="text-lg font-bold">Aktivite Geçmişi</h1>
                                    <p className="text-xs text-gray-400">Hesap hareketleriniz</p>
                                </div>
                            </div>
                        </div>
                        <button className="flex items-center gap-2 px-4 py-2 bg-binance-gray rounded-lg hover:bg-gray-700">
                            <Download size={16} />
                            Dışa Aktar
                        </button>
                    </div>
                </div>
            </header>

            <main className="max-w-5xl mx-auto px-4 py-6">
                {/* Filters */}
                <div className="flex flex-wrap gap-4 mb-6">
                    <div className="flex gap-2">
                        {[
                            { id: "all", label: "Tümü" },
                            { id: "trading", label: "Trading" },
                            { id: "auth", label: "Oturum" },
                            { id: "settings", label: "Ayarlar" },
                            { id: "security", label: "Güvenlik" }
                        ].map(f => (
                            <button
                                key={f.id}
                                onClick={() => setFilter(f.id)}
                                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${filter === f.id
                                    ? "bg-binance-yellow text-black"
                                    : "bg-binance-gray/50 text-gray-400 hover:text-white"
                                    }`}
                            >
                                {f.label}
                            </button>
                        ))}
                    </div>
                    <div className="flex items-center gap-2 ml-auto">
                        <Calendar size={16} className="text-gray-500" />
                        <select
                            value={dateRange}
                            onChange={(e) => setDateRange(e.target.value)}
                            className="bg-binance-gray/50 border border-binance-gray rounded-lg px-3 py-2 text-sm"
                        >
                            <option value="1d">Son 24 Saat</option>
                            <option value="7d">Son 7 Gün</option>
                            <option value="30d">Son 30 Gün</option>
                            <option value="90d">Son 3 Ay</option>
                        </select>
                    </div>
                </div>

                {/* Stats Summary */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                    {[
                        { label: "Toplam İşlem", value: logs.filter(l => l.category === "trading").length, color: "text-trade-green" },
                        { label: "Oturum Açma", value: logs.filter(l => l.action.includes("Oturum")).length, color: "text-blue-400" },
                        { label: "Ayar Değişikliği", value: logs.filter(l => l.category === "settings").length, color: "text-purple-400" },
                        { label: "Başarısız", value: logs.filter(l => l.result === "failed").length, color: "text-trade-red" }
                    ].map((stat, idx) => (
                        <div key={idx} className="bg-binance-gray/30 rounded-xl p-4 border border-binance-gray">
                            <div className="text-sm text-gray-400">{stat.label}</div>
                            <div className={`text-2xl font-bold ${stat.color}`}>{stat.value}</div>
                        </div>
                    ))}
                </div>

                {/* Activity Log Table */}
                {loading ? (
                    <div className="text-center py-12 text-gray-500">Yükleniyor...</div>
                ) : (
                    <div className="bg-binance-gray/30 rounded-xl border border-binance-gray overflow-hidden">
                        <table className="w-full">
                            <thead className="bg-binance-black/50">
                                <tr>
                                    <th className="text-left p-4 text-gray-400 font-medium">Tarih/Saat</th>
                                    <th className="text-left p-4 text-gray-400 font-medium">İşlem</th>
                                    <th className="text-left p-4 text-gray-400 font-medium hidden md:table-cell">Detay</th>
                                    <th className="text-left p-4 text-gray-400 font-medium hidden lg:table-cell">IP</th>
                                    <th className="text-left p-4 text-gray-400 font-medium">Sonuç</th>
                                </tr>
                            </thead>
                            <tbody>
                                {filteredLogs.map(log => (
                                    <tr key={log.id} className="border-t border-gray-800 hover:bg-binance-black/30">
                                        <td className="p-4 text-sm text-gray-400 font-mono whitespace-nowrap">
                                            {log.timestamp}
                                        </td>
                                        <td className="p-4">
                                            <div className="flex items-center gap-2">
                                                {getCategoryIcon(log.category)}
                                                <span className="font-medium">{log.action}</span>
                                            </div>
                                        </td>
                                        <td className="p-4 text-sm text-gray-400 hidden md:table-cell">
                                            {log.details}
                                        </td>
                                        <td className="p-4 text-sm text-gray-500 font-mono hidden lg:table-cell">
                                            {log.ip}
                                        </td>
                                        <td className="p-4">
                                            <span className={`px-2 py-1 rounded-full text-xs font-medium ${log.result === "success"
                                                ? "bg-trade-green/20 text-trade-green"
                                                : "bg-trade-red/20 text-trade-red"
                                                }`}>
                                                {log.result === "success" ? "Başarılı" : "Başarısız"}
                                            </span>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </main>
        </div>
    );
}
