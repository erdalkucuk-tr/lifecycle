"use client";

import { useState, useEffect } from "react";
// import { useStore } from "@/store/useStore"; // Removed
import {
    Activity, Server, Database, Wifi,
    RefreshCw, CheckCircle, XCircle, AlertTriangle,
    Cpu, HardDrive, MemoryStick
} from "lucide-react";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

interface HealthData {
    status: string;
    service: {
        name: string;
        version: string;
        environment: string;
    };
    uptime: {
        seconds: number;
        human: string;
    };
    system: {
        cpu_percent: number;
        memory_percent: number;
        memory_used_gb: number;
        memory_total_gb: number;
        disk_percent: number;
        disk_used_gb: number;
        disk_total_gb: number;
    };
    dependencies: {
        database: {
            status: string;
            latency_ms: number | null;
            type: string;
        };
        redis: {
            status: string;
            latency_ms: number | null;
        };
        timescaledb: {
            status: string;
        };
    };
}

interface SystemStatusWidgetProps {
    className?: string;
    compact?: boolean;
}


export default function SystemStatusWidget({ className = "", compact = false }: SystemStatusWidgetProps) {
    // const { dataVersion } = useStore();
    const [health, setHealth] = useState<HealthData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [lastUpdate, setLastUpdate] = useState<Date | null>(null);
    const { sendCommand } = useBackendWebSocket();

    const fetchHealth = async () => {
        try {
            // Refactored to WebSocket
            const data = await sendCommand<HealthData>("GET_SYSTEM_HEALTH", {});

            setHealth(data);
            setError(null);
            setLastUpdate(new Date());
        } catch (e: any) {
            setError(e.message);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchHealth();
        const interval = setInterval(fetchHealth, 10000);
        return () => clearInterval(interval);
    }, []);

    const getStatusIcon = (status: string) => {
        if (status === "healthy" || status.startsWith("healthy")) {
            return <CheckCircle size={14} className="text-trade-green" />;
        } else if (status === "degraded") {
            return <AlertTriangle size={14} className="text-binance-yellow" />;
        }
        return <XCircle size={14} className="text-trade-red" />;
    };

    const getStatusColor = (percent: number) => {
        if (percent < 60) return "text-trade-green";
        if (percent < 80) return "text-binance-yellow";
        return "text-trade-red";
    };

    const getProgressColor = (percent: number) => {
        if (percent < 60) return "bg-trade-green";
        if (percent < 80) return "bg-binance-yellow";
        return "bg-trade-red";
    };

    if (compact) {
        return (
            <div className={`flex items-center space-x-3 ${className}`}>
                <div className="flex items-center space-x-1">
                    <Server size={14} className={health?.status === "healthy" ? "text-trade-green" : "text-trade-red"} />
                    <span className="text-xs text-gray-400">
                        {health?.status || "..."}
                    </span>
                </div>
                <div className="text-xs text-gray-500">
                    {health?.uptime?.human || "..."}
                </div>
            </div>
        );
    }

    return (
        <div className={`bg-binance-gray/50 rounded-xl p-4 border border-binance-gray ${className}`}>
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm text-gray-400 font-medium flex items-center">
                    <Activity size={14} className="mr-2 text-trade-green" />
                    Sistem Durumu
                </h2>
                <button
                    onClick={fetchHealth}
                    disabled={loading}
                    className="p-1.5 hover:bg-binance-gray rounded transition-colors"
                >
                    <RefreshCw size={12} className={`text-gray-400 ${loading ? 'animate-spin' : ''}`} />
                </button>
            </div>

            {/* Loading */}
            {loading && !health && (
                <div className="flex items-center justify-center py-6">
                    <RefreshCw size={20} className="animate-spin text-binance-yellow" />
                </div>
            )}

            {/* Error */}
            {error && !health && (
                <div className="text-xs text-trade-red bg-trade-red/10 p-3 rounded-lg">
                    <XCircle size={14} className="inline mr-1" />
                    {error}
                </div>
            )}

            {/* Health Data */}
            {health && (
                <div className="space-y-4">
                    {/* Overall Status */}
                    <div className={`p-3 rounded-lg flex items-center justify-between ${health.status === "healthy"
                        ? "bg-trade-green/10 border border-trade-green/20"
                        : "bg-binance-yellow/10 border border-binance-yellow/20"
                        }`}>
                        <div className="flex items-center space-x-2">
                            {getStatusIcon(health.status)}
                            <span className="text-sm font-medium text-white capitalize">
                                {health.status === 'healthy' ? 'Sağlıklı' : health.status === 'degraded' ? 'Riskli' : 'Hata'}
                            </span>
                        </div>
                        <span className="text-xs text-gray-400">
                            Uptime: {health.uptime.human}
                        </span>
                    </div>

                    {/* System Resources */}
                    <div className="space-y-3">
                        <div className="text-xs text-gray-500 uppercase tracking-wider">Sistem Kaynakları</div>

                        {/* CPU */}
                        <div className="space-y-1">
                            <div className="flex items-center justify-between text-xs">
                                <span className="flex items-center text-gray-400">
                                    <Cpu size={12} className="mr-1" />
                                    CPU
                                </span>
                                <span className={getStatusColor(health?.system?.cpu_percent || 0)}>
                                    {(health?.system?.cpu_percent || 0).toFixed(1)}%
                                </span>
                            </div>
                            <div className="h-1.5 bg-binance-black rounded-full overflow-hidden">
                                <div
                                    className={`h-full ${getProgressColor(health?.system?.cpu_percent || 0)} rounded-full transition-all`}
                                    style={{ width: `${health?.system?.cpu_percent || 0}%` }}
                                />
                            </div>
                        </div>

                        {/* Memory */}
                        <div className="space-y-1">
                            <div className="flex items-center justify-between text-xs">
                                <span className="flex items-center text-gray-400">
                                    <MemoryStick size={12} className="mr-1" />
                                    RAM
                                </span>
                                <span className={getStatusColor(health?.system?.memory_percent || 0)}>
                                    {(health?.system?.memory_used_gb || 0).toFixed(1)} / {(health?.system?.memory_total_gb || 0).toFixed(1)} GB
                                </span>
                            </div>
                            <div className="h-1.5 bg-binance-black rounded-full overflow-hidden">
                                <div
                                    className={`h-full ${getProgressColor(health?.system?.memory_percent || 0)} rounded-full transition-all`}
                                    style={{ width: `${health?.system?.memory_percent || 0}%` }}
                                />
                            </div>
                        </div>

                        {/* Disk */}
                        <div className="space-y-1">
                            <div className="flex items-center justify-between text-xs">
                                <span className="flex items-center text-gray-400">
                                    <HardDrive size={12} className="mr-1" />
                                    Disk
                                </span>
                                <span className={getStatusColor(health?.system?.disk_percent || 0)}>
                                    {(health?.system?.disk_used_gb || 0).toFixed(0)} / {(health?.system?.disk_total_gb || 0).toFixed(0)} GB
                                </span>
                            </div>
                            <div className="h-1.5 bg-binance-black rounded-full overflow-hidden">
                                <div
                                    className={`h-full ${getProgressColor(health?.system?.disk_percent || 0)} rounded-full transition-all`}
                                    style={{ width: `${health?.system?.disk_percent || 0}%` }}
                                />
                            </div>
                        </div>
                    </div>

                    {/* Dependencies */}
                    <div className="space-y-2">
                        <div className="text-xs text-gray-500 uppercase tracking-wider">Servisler</div>

                        <div className="grid grid-cols-3 gap-2">
                            {/* Database */}
                            <div className="bg-binance-black/50 p-2 rounded-lg">
                                <div className="flex items-center space-x-1 mb-1">
                                    {getStatusIcon(health?.dependencies?.database?.status || "unknown")}
                                    <span className="text-[10px] text-gray-400">Veritabanı</span>
                                </div>
                                {health?.dependencies?.database?.latency_ms && (
                                    <p className="text-xs font-mono text-gray-300">
                                        {health.dependencies.database.latency_ms}ms
                                    </p>
                                )}
                            </div>

                            {/* Redis */}
                            <div className="bg-binance-black/50 p-2 rounded-lg">
                                <div className="flex items-center space-x-1 mb-1">
                                    {getStatusIcon(health?.dependencies?.redis?.status || "unknown")}
                                    <span className="text-[10px] text-gray-400">Önbellek</span>
                                </div>
                                {health?.dependencies?.redis?.latency_ms && (
                                    <p className="text-xs font-mono text-gray-300">
                                        {health.dependencies.redis.latency_ms}ms
                                    </p>
                                )}
                            </div>

                            {/* TimescaleDB */}
                            <div className="bg-binance-black/50 p-2 rounded-lg">
                                <div className="flex items-center space-x-1 mb-1">
                                    {getStatusIcon(health?.dependencies?.timescaledb?.status || "unknown")}
                                    <span className="text-[10px] text-gray-400">Zaman Serisi</span>
                                </div>
                                <p className="text-[10px] text-gray-500 truncate">
                                    {(health?.dependencies?.timescaledb?.status || "").replace("healthy ", "")}
                                </p>
                            </div>
                        </div>
                    </div>

                    {/* Footer */}
                    {lastUpdate && (
                        <div className="text-[10px] text-gray-600 text-right">
                            Son güncelleme: {lastUpdate.toLocaleTimeString('tr-TR')}
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}
