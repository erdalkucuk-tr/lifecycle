"use client";

import { useState, useEffect } from "react";
import { useStore } from "@/store/useStore";
import { Database, HardDrive, Zap, RefreshCw, Package, Clock } from "lucide-react";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

interface HypertableSize {
    table: string;
    total_size: string;
    index_size: string;
    table_size: string;
    toast_size: string;
}

interface CompressionStats {
    table: string;
    total_chunks: number;
    compressed_chunks: number;
    compression_pct: number;
    before_size: string;
    after_size: string;
}

interface TimescaleStatsProps {
    className?: string;
}


export default function TimescaleStatsWidget({ className = "" }: TimescaleStatsProps) {
    const { dataVersion } = useStore();
    const [hypertables, setHypertables] = useState<HypertableSize[]>([]);
    const [compression, setCompression] = useState<CompressionStats[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const { sendCommand } = useBackendWebSocket();

    const fetchStats = async () => {
        setLoading(true);
        setError(null);

        try {
            // Refactored to WebSocket
            const data = await sendCommand<{ hypertables: HypertableSize[], compression: CompressionStats[], error?: string, note?: string }>("GET_TIMESCALE_STATS", {});

            if (data) {
                setHypertables(data.hypertables || []);
                setCompression(data.compression || []);

                if (data.error) {
                    setError(data.note || data.error);
                }
            } else {
                setHypertables([]);
                setCompression([]);
            }
        } catch (e: any) {
            setError(e.message);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchStats();
    }, [dataVersion]);

    const getTableIcon = (tableName: string) => {
        switch (tableName) {
            case 'market_ticks':
                return <Zap size={12} className="text-binance-yellow" />;
            case 'ohlcv_candles':
                return <Clock size={12} className="text-blue-400" />;
            case 'trade_executions':
                return <Package size={12} className="text-green-400" />;
            default:
                return <Database size={12} className="text-gray-400" />;
        }
    };

    return (
        <div className={`bg-binance-gray/50 rounded-xl p-4 border border-binance-gray ${className}`}>
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm text-gray-400 font-medium flex items-center">
                    <Database size={14} className="mr-2 text-purple-400" />
                    TimescaleDB İstatistikleri
                </h2>
                <button
                    onClick={fetchStats}
                    disabled={loading}
                    className="p-1.5 hover:bg-binance-gray rounded transition-colors"
                >
                    <RefreshCw size={12} className={`text-gray-400 ${loading ? 'animate-spin' : ''}`} />
                </button>
            </div>

            {/* Loading State */}
            {loading && hypertables.length === 0 && (
                <div className="flex items-center justify-center py-6">
                    <RefreshCw size={20} className="animate-spin text-purple-400" />
                </div>
            )}

            {/* Error State */}
            {error && hypertables.length === 0 && (
                <div className="text-xs text-gray-400 bg-binance-black/30 p-3 rounded-lg text-center">
                    <Database size={20} className="mx-auto mb-2 opacity-50" />
                    <p>{error}</p>
                </div>
            )}

            {/* Hypertables */}
            {hypertables.length > 0 && (
                <div className="space-y-3">
                    <div className="text-xs text-gray-500 uppercase tracking-wider">Zaman Serisi Tabloları</div>

                    {hypertables.map((table) => (
                        <div key={table.table} className="bg-binance-black/50 p-3 rounded-lg">
                            <div className="flex items-center justify-between mb-2">
                                <div className="flex items-center space-x-2">
                                    {getTableIcon(table.table)}
                                    <span className="text-sm font-medium text-white">{table.table}</span>
                                </div>
                                <span className="text-xs text-binance-yellow font-mono">{table.total_size}</span>
                            </div>
                            <div className="grid grid-cols-3 gap-2 text-[10px]">
                                <div>
                                    <span className="text-gray-500">Veri:</span>
                                    <span className="text-gray-300 ml-1">{table.table_size}</span>
                                </div>
                                <div>
                                    <span className="text-gray-500">İndeks:</span>
                                    <span className="text-gray-300 ml-1">{table.index_size}</span>
                                </div>
                                <div>
                                    <span className="text-gray-500">Toast:</span>
                                    <span className="text-gray-300 ml-1">{table.toast_size}</span>
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Compression Stats */}
            {compression.length > 0 && (
                <div className="mt-4 space-y-3">
                    <div className="text-xs text-gray-500 uppercase tracking-wider">Sıkıştırma</div>

                    {compression.map((comp) => (
                        <div key={comp.table} className="bg-binance-black/50 p-3 rounded-lg">
                            <div className="flex items-center justify-between mb-2">
                                <span className="text-xs text-gray-300">{comp.table}</span>
                                <span className={`text-xs font-mono ${comp.compression_pct > 50 ? 'text-trade-green' : 'text-gray-400'
                                    }`}>
                                    {comp.compression_pct.toFixed(0)}% sıkıştırılmış
                                </span>
                            </div>

                            {/* Compression Progress Bar */}
                            <div className="h-1.5 bg-binance-black rounded-full overflow-hidden mb-2">
                                <div
                                    className="h-full bg-gradient-to-r from-purple-500 to-purple-400 rounded-full transition-all"
                                    style={{ width: `${comp.compression_pct}%` }}
                                />
                            </div>

                            <div className="flex items-center justify-between text-[10px] text-gray-500">
                                <span>Parça: {comp.compressed_chunks}/{comp.total_chunks}</span>
                                <span>
                                    {comp.before_size} → {comp.after_size}
                                </span>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Empty State */}
            {!loading && !error && hypertables.length === 0 && (
                <div className="text-center py-6 text-gray-500">
                    <HardDrive size={24} className="mx-auto mb-2 opacity-50" />
                    <p className="text-xs">Henüz veri yok</p>
                    <p className="text-[10px] mt-1">TimescaleDB başlatıldığında görünecek</p>
                </div>
            )}
        </div>
    );
}
