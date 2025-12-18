"use client";
import { useState, useEffect, useCallback } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { useStore } from "@/store/useStore";
import { useRouter } from "next/navigation";
import { ScrollText, RefreshCw, ArrowLeft, Bot, Activity, Clock, X, CheckCircle, XCircle, AlertCircle, Trash2, Calendar as CalendarIcon, AlertTriangle } from "lucide-react";

interface LogEntry {
    timestamp: string;
    level: string;
    symbol?: string;
    score?: number;
    signal?: string;
    message: string;
    log_type?: "SYSTEM" | "USER_ACTION" | "ACCOUNTING";
}

// Log category definition - matches backend LogCategory enum
const LOG_CATEGORIES = {
    SYSTEM: { label: "Sistem Logları", color: "text-blue-400", bgColor: "bg-blue-500/20", borderColor: "border-blue-500/30", deleteCommand: "DELETE_SYSTEM_LOGS" },
    USER_ACTIVITY: { label: "Kullanıcı İşlemleri", color: "text-purple-400", bgColor: "bg-purple-500/20", borderColor: "border-purple-500/30", deleteCommand: "DELETE_USER_LOGS" },
    ACCOUNTING: { label: "Muhasebe Logları", color: "text-green-400", bgColor: "bg-green-500/20", borderColor: "border-green-500/30", deleteCommand: "DELETE_ACCOUNTING_LOGS" },
} as const;

type LogCategoryKey = keyof typeof LOG_CATEGORIES;

// Legacy alias for backward compatibility
const LOG_TYPES = LOG_CATEGORIES;
type LogTypeKey = LogCategoryKey;

// Date Range Modal Component with Category Selection
function DateRangeOverviewModal({
    onClose,
    onConfirm,
    selectedCategory
}: {
    onClose: () => void,
    onConfirm: (start: string, end: string, category?: LogCategoryKey) => void,
    selectedCategory?: LogCategoryKey | null
}) {
    const [startDate, setStartDate] = useState(new Date().toISOString().split('T')[0]);
    const [endDate, setEndDate] = useState(new Date().toISOString().split('T')[0]);
    const [category, setCategory] = useState<LogCategoryKey | "ALL">(selectedCategory || "ALL");

    return (
        <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4" onClick={onClose}>
            <div className="bg-binance-gray border border-gray-700 rounded-xl max-w-sm w-full p-6 shadow-2xl" onClick={e => e.stopPropagation()}>
                <h3 className="text-xl font-bold mb-4 flex items-center gap-2">
                    <CalendarIcon size={24} className="text-binance-yellow" />
                    Tarih Aralığına Göre Sil
                </h3>

                <div className="space-y-4">
                    {/* Category Selection */}
                    <div>
                        <label className="block text-xs text-gray-500 mb-1">Kategori</label>
                        <select
                            value={category}
                            onChange={e => setCategory(e.target.value as LogCategoryKey | "ALL")}
                            className="w-full bg-binance-black border border-gray-700 rounded-lg p-2 text-white outline-none focus:border-binance-yellow"
                        >
                            <option value="ALL">Tüm Kategoriler</option>
                            {(Object.keys(LOG_CATEGORIES) as LogCategoryKey[]).map(cat => (
                                <option key={cat} value={cat}>{LOG_CATEGORIES[cat].label}</option>
                            ))}
                        </select>
                    </div>
                    <div>
                        <label className="block text-xs text-gray-500 mb-1">Başlangıç Tarihi</label>
                        <input
                            type="date"
                            value={startDate}
                            onChange={e => setStartDate(e.target.value)}
                            className="w-full bg-binance-black border border-gray-700 rounded-lg p-2 text-white outline-none focus:border-binance-yellow"
                        />
                    </div>
                    <div>
                        <label className="block text-xs text-gray-500 mb-1">Bitiş Tarihi</label>
                        <input
                            type="date"
                            value={endDate}
                            onChange={e => setEndDate(e.target.value)}
                            className="w-full bg-binance-black border border-gray-700 rounded-lg p-2 text-white outline-none focus:border-binance-yellow"
                        />
                    </div>
                </div>

                <div className="flex gap-3 mt-6">
                    <button onClick={onClose} className="flex-1 py-2 bg-gray-800 rounded-lg text-gray-400 hover:bg-gray-700">İptal</button>
                    <button
                        onClick={() => onConfirm(startDate, endDate, category === "ALL" ? undefined : category)}
                        className="flex-1 py-2 bg-red-500/20 text-red-500 border border-red-500/50 rounded-lg hover:bg-red-500/30 font-bold"
                    >
                        Sil
                    </button>
                </div>
            </div>
        </div>
    );
}

// Filter detail modal component
function FilterDetailModal({ symbol, logs, onClose }: { symbol: string; logs: LogEntry[]; onClose: () => void }) {
    // Get all logs for this symbol
    const symbolLogs = logs.filter(l => l.symbol === symbol);

    // Parse filter statuses from latest log message
    const latestLog = symbolLogs[0];
    const message = latestLog?.message || "";

    // Filter definitions
    const filterDefinitions = [
        { key: "Vol3h", name: "🟢 Son 3 Saatlik Hareket", desc: "Son 3 saatte %0.15+ hareket eden coinlerle işlem" },
        { key: "Güven", name: "🟢 Güven Skoru Filtresi", desc: "Minimum %70 güven skoru gerekli" },
        { key: "Piyasa", name: "🟡 Piyasa Durumu", desc: "LOW_VOLATILITY atlanır, RANGING'de trend filtresi uygulanmaz" },
        { key: "RSI", name: "🟢 RSI Kontrolü", desc: "Aşırı alım/satım bölgelerinden kaçınma" },
        { key: "Backtest", name: "🟣 3 Aylık Backtest", desc: "3 aylık backtest (Pozitif getiri şartı)" },
        { key: "AI", name: "🔵 AI Duygu Analizi", desc: "Google Gemini ile haber sentiment analizi" },
        { key: "Takvim", name: "🟠 Takvim Etkinlikleri", desc: "Token unlock, listing vb. etkinlik kontrolü" },
        { key: "Trend", name: "🩷 Çoklu Zaman Trend", desc: "15m-1h-4h-1d trend uyumu analizi" },
    ];

    // Extract filter results from message
    const extractFilterResults = (msg: string) => {
        const results: { [key: string]: { passed: boolean; value: string } } = {};

        filterDefinitions.forEach(f => {
            const regex = new RegExp(`([✅❌])${f.key}:([^|→]+)`);
            const match = msg.match(regex);
            if (match) {
                results[f.key] = {
                    passed: match[1] === "✅",
                    value: match[2].trim()
                };
            }
        });

        return results;
    };

    const filterResults = extractFilterResults(message);
    const isYes = latestLog?.signal?.includes("YES");

    return (
        <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4" onClick={onClose}>
            <div className="bg-binance-gray border border-binance-yellow/30 rounded-2xl max-w-2xl w-full max-h-[80vh] overflow-hidden shadow-2xl" onClick={e => e.stopPropagation()}>
                {/* Header */}
                <div className="bg-gradient-to-r from-binance-yellow/20 to-orange-500/20 border-b border-binance-gray px-6 py-4 flex items-center justify-between">
                    <div>
                        <h2 className="text-xl font-bold text-white">{symbol}</h2>
                        <p className="text-xs text-gray-400">Filtre Detayları</p>
                    </div>
                    <div className="flex items-center gap-3">
                        <div className={`px-4 py-2 rounded-full font-bold ${isYes ? 'bg-trade-green/20 text-trade-green border border-trade-green/30' : 'bg-trade-red/20 text-trade-red border border-trade-red/30'}`}>
                            {isYes ? '✅ YES - İşlem Açıldı' : '❌ NO - İşlem Yok'}
                        </div>
                        <button onClick={onClose} className="p-2 hover:bg-binance-black/50 rounded-lg">
                            <X size={20} />
                        </button>
                    </div>
                </div>

                {/* Score & Info */}
                <div className="px-6 py-4 bg-binance-black/50 border-b border-binance-gray flex items-center justify-between">
                    <div className="flex items-center gap-4">
                        <div>
                            <div className="text-xs text-gray-500 uppercase">Güven Skoru</div>
                            <div className={`text-2xl font-bold ${Math.abs(latestLog?.score || 0) >= 0.7 ? 'text-trade-green' : 'text-yellow-400'}`}>
                                %{Math.abs((latestLog?.score || 0) * 100).toFixed(0)}
                            </div>
                        </div>
                        <div>
                            <div className="text-xs text-gray-500 uppercase">Son Güncelleme</div>
                            <div className="text-sm text-gray-300 font-mono">{latestLog?.timestamp}</div>
                        </div>
                    </div>
                </div>

                {/* Filter Results */}
                <div className="p-6 overflow-y-auto max-h-[400px]">
                    <h3 className="text-sm font-bold text-gray-400 uppercase mb-4">Filtre Sonuçları</h3>
                    <div className="space-y-3">
                        {filterDefinitions.map((filter, idx) => {
                            const result = filterResults[filter.key];
                            const passed = result?.passed ?? null;
                            const value = result?.value || "-";

                            return (
                                <div key={idx} className={`p-4 rounded-xl border transition-all ${passed === true ? 'bg-trade-green/10 border-trade-green/30' : passed === false ? 'bg-trade-red/10 border-trade-red/30' : 'bg-gray-800/50 border-gray-700'}`}>
                                    <div className="flex items-center justify-between">
                                        <div className="flex items-center gap-3">
                                            {passed === true ? (
                                                <CheckCircle size={20} className="text-trade-green" />
                                            ) : passed === false ? (
                                                <XCircle size={20} className="text-trade-red" />
                                            ) : (
                                                <AlertCircle size={20} className="text-gray-500" />
                                            )}
                                            <div>
                                                <div className="font-bold text-white">{filter.name}</div>
                                                <div className="text-xs text-gray-400">{filter.desc}</div>
                                            </div>
                                        </div>
                                        <div className={`px-3 py-1 rounded-lg text-sm font-mono ${passed === true ? 'bg-trade-green/20 text-trade-green' : passed === false ? 'bg-trade-red/20 text-trade-red' : 'bg-gray-700 text-gray-400'}`}>
                                            {value}
                                        </div>
                                    </div>
                                </div>
                            );
                        })}
                    </div>

                    {/* Additional Info */}
                    <div className="mt-6 p-4 bg-binance-black/50 rounded-xl border border-gray-800">
                        <h4 className="text-xs font-bold text-gray-500 uppercase mb-2">Strateji Bilgisi</h4>
                        <div className="grid grid-cols-2 gap-4 text-sm">
                            <div>
                                <span className="text-gray-500">Take Profit:</span>
                                <span className="text-trade-green font-bold ml-2">%0.5</span>
                            </div>
                            <div>
                                <span className="text-gray-500">Stop Loss:</span>
                                <span className="text-trade-red font-bold ml-2">%30</span>
                            </div>
                            <div>
                                <span className="text-gray-500">İşlem Oranı:</span>
                                <span className="text-white font-bold ml-2">Bakiyenin 2/3'ü</span>
                            </div>
                            <div>
                                <span className="text-gray-500">Rezerv:</span>
                                <span className="text-white font-bold ml-2">1/3</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

export default function LogsPage() {
    const router = useRouter();
    const { isAuthenticated, isLoading } = useAuth();
    const { sendCommand, connected, lastMessage } = useBackendWebSocket();
    const { botRunning } = useStore();
    const [logs, setLogs] = useState<LogEntry[]>([]);
    const [stats, setStats] = useState<any>({ total_symbols: 0, scanned_symbols: 0 });
    const [loading, setLoading] = useState(false);
    const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null);
    const [showRangeModal, setShowRangeModal] = useState(false);
    const [activeLogType, setActiveLogType] = useState<LogTypeKey | "ALL">("ALL");
    const [deletingType, setDeletingType] = useState<LogTypeKey | null>(null);
    const [logCounts, setLogCounts] = useState<Record<string, number>>({});

    // Filter logs by type
    const filteredLogs = activeLogType === "ALL"
        ? logs
        : logs.filter(l => (l.log_type || "SYSTEM") === activeLogType);

    const handleDeleteAll = async () => {
        if (!confirm("Tüm logları silmek istediğinize emin misiniz?")) return;

        try {
            setLoading(true);
            const res = await sendCommand("ADMIN_CLEAR_LOGS", {});
            if (res.success) {
                setLogs([]);
                setStats({ total_symbols: 0, scanned_symbols: 0 });
            }
        } catch (e) {
            console.error("Failed to delete logs", e);
        } finally {
            setLoading(false);
            fetchLogs();
        }
    };

    const handleDeleteByType = async (logType: LogCategoryKey, startDate?: string, endDate?: string) => {
        const typeName = LOG_CATEGORIES[logType].label;
        const dateRangeText = startDate && endDate ? ` (${startDate} - ${endDate})` : "";
        if (!confirm(`"${typeName}"${dateRangeText} kategorisindeki logları silmek istediğinize emin misiniz?`)) return;

        try {
            setDeletingType(logType);
            // Use the new categorized delete commands
            const command = LOG_CATEGORIES[logType].deleteCommand;
            const res = await sendCommand(command, {
                start_date: startDate || null,
                end_date: endDate || null
            });
            if (res.success) {
                // Filter out deleted logs locally
                setLogs(prev => prev.filter(l => {
                    const logCategory = l.log_type || "SYSTEM";
                    // Map legacy USER_ACTION to USER_ACTIVITY
                    const normalizedCategory = logCategory === "USER_ACTION" ? "USER_ACTIVITY" : logCategory;
                    return normalizedCategory !== logType;
                }));
                // Refresh logs to get accurate counts
                setTimeout(fetchLogs, 500);
            }
        } catch (e) {
            console.error(`Failed to delete ${logType} logs`, e);
        } finally {
            setDeletingType(null);
        }
    };

    const handleDeleteRange = async (start: string, end: string, category?: LogCategoryKey) => {
        try {
            setLoading(true);
            setShowRangeModal(false);

            if (category) {
                // Use category-specific delete command with date range
                const command = LOG_CATEGORIES[category].deleteCommand;
                const res = await sendCommand(command, {
                    start_date: start,
                    end_date: end
                });
                if (res.success) {
                    setTimeout(fetchLogs, 500);
                }
            } else {
                // Delete all categories in range (legacy behavior)
                const res = await sendCommand("ADMIN_DELETE_LOGS_RANGE", {
                    start_date: start,
                    end_date: end
                });
                if (res.success) {
                    setTimeout(fetchLogs, 500);
                }
            }
        } catch (e) {
            console.error("Failed to delete logs range", e);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        if (!isLoading && !isAuthenticated) router.push("/login");
    }, [isAuthenticated, isLoading, router]);

    const fetchLogs = useCallback(async () => {
        if (!connected) return;
        setLoading(true);
        try {
            // Fetch logs via WebSocket
            // sendCommand returns the data directly (not wrapped in {success, data})
            const logsResult = await sendCommand<{ logs: LogEntry[] }>("GET_AI_LOGS", {});
            console.log("[Logs] GET_AI_LOGS result:", logsResult);
            if (logsResult?.logs) {
                setLogs(logsResult.logs);
            } else if (Array.isArray(logsResult)) {
                // Handle case where logs array is returned directly
                setLogs(logsResult);
            }

            // Fetch stats via WebSocket
            const statsResult = await sendCommand("GET_AI_STATS", {});
            console.log("[Logs] GET_AI_STATS result:", statsResult);
            if (statsResult) {
                setStats(statsResult);
            }

            // Fetch categorized log counts
            try {
                const countsResult = await sendCommand<{ counts?: Record<string, number> }>("GET_LOG_COUNTS", {});
                console.log("[Logs] GET_LOG_COUNTS result:", countsResult);
                if (countsResult?.counts) {
                    setLogCounts(countsResult.counts);
                }
            } catch (e) {
                // Ignore if command not available
            }
        } catch (e) {
            console.error("Logs fetch error:", e);
        } finally {
            setLoading(false);
        }
    }, [sendCommand, connected]);

    // Fetch on connect
    useEffect(() => {
        fetchLogs();
    }, [fetchLogs]);

    // Listen for Real-Time Log Events (Requirements: User Report Fix)
    useEffect(() => {
        if (!lastMessage || !lastMessage.data) return;

        try {
            const data = JSON.parse(lastMessage.data);
            // Handle new LOG event
            if (data.type === "LOG" && data.data) {
                const newLog = data.data as LogEntry;
                setLogs(prev => [newLog, ...prev].slice(0, 500)); // Keep max 500 in UI

                // Update stats if needed (simple local increment)
                setStats((prev: any) => ({
                    ...prev,
                    scanned_symbols: (prev?.scanned_symbols || 0) + 1
                }));
            }
        } catch (e) {
            console.error("Log parse error", e);
        }
    }, [lastMessage]);

    // Handle LOG_DELETED WebSocket events
    useEffect(() => {
        // This would be handled by the WebSocket provider broadcasting events
        // For now, we rely on the refresh after delete operations
    }, []);

    if (isLoading) return <div className="min-h-screen bg-binance-black flex items-center justify-center"><RefreshCw className="animate-spin text-binance-yellow" size={40} /></div>;

    // Bot not running - show warning
    if (!botRunning) {
        return (
            <div className="min-h-screen bg-binance-black text-white">
                <header className="fixed top-0 left-0 right-0 z-50 bg-binance-black/95 border-b border-binance-gray">
                    <div className="flex items-center justify-between px-4 py-3">
                        <div className="flex items-center gap-4">
                            <button onClick={() => router.push("/dashboard")} className="p-2 hover:bg-binance-gray rounded-lg"><ArrowLeft size={20} /></button>
                            <div className="flex items-center gap-2"><ScrollText className="text-binance-yellow" size={24} /><h1 className="text-xl font-bold">AI Analiz Logları</h1></div>
                        </div>
                    </div>
                </header>
                <main className="pt-20 px-4 pb-8">
                    <div className="flex flex-col items-center justify-center min-h-[400px] bg-binance-gray/30 border border-binance-gray rounded-xl p-8">
                        <div className="w-20 h-20 rounded-full bg-orange-500/10 flex items-center justify-center mb-6">
                            <AlertTriangle size={40} className="text-orange-500" />
                        </div>
                        <h2 className="text-2xl font-bold mb-2">Bot Başlatılmalı</h2>
                        <p className="text-gray-400 text-center max-w-md mb-6">
                            AI analiz loglarını görüntüleyebilmek için önce trading botunu başlatmanız gerekmektedir.
                        </p>
                        <button
                            onClick={() => router.push("/dashboard")}
                            className="flex items-center gap-2 px-6 py-3 bg-binance-yellow hover:bg-binance-yellow/90 text-black font-bold rounded-lg transition-all"
                        >
                            <Bot size={18} />
                            Dashboard'a Git ve Botu Başlat
                        </button>
                    </div>
                </main>
            </div>
        );
    }

    // Count YES and NO decisions
    const yesCount = logs.filter(l => l.signal?.includes('YES')).length;
    const noCount = logs.filter(l => l.signal?.includes('NO') || l.signal?.includes('FAILED')).length;

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {showRangeModal && (
                <DateRangeOverviewModal
                    onClose={() => setShowRangeModal(false)}
                    onConfirm={handleDeleteRange}
                    selectedCategory={activeLogType !== "ALL" ? activeLogType : null}
                />
            )}

            {/* Filter Detail Modal */}
            {selectedSymbol && (
                <FilterDetailModal
                    symbol={selectedSymbol}
                    logs={logs}
                    onClose={() => setSelectedSymbol(null)}
                />
            )}

            <header className="fixed top-0 left-0 right-0 z-50 bg-binance-black/95 border-b border-binance-gray">
                <div className="flex items-center justify-between px-4 py-3">
                    <div className="flex items-center gap-4">
                        <button onClick={() => router.push("/dashboard")} className="p-2 hover:bg-binance-gray rounded-lg"><ArrowLeft size={20} /></button>
                        <div className="flex items-center gap-2"><ScrollText className="text-binance-yellow" size={24} /><h1 className="text-xl font-bold">AI Analiz Loglari</h1></div>
                    </div>
                    <div className="flex items-center gap-3">
                        <span className="bg-trade-green/20 text-trade-green px-3 py-2 rounded-lg text-sm font-bold"><Activity size={14} className="inline mr-1" />Canlı</span>

                        <button
                            onClick={() => setShowRangeModal(true)}
                            className="flex items-center gap-2 px-3 py-2 bg-binance-gray hover:bg-gray-700 text-gray-400 hover:text-white rounded-lg transition-colors border border-transparent hover:border-gray-600"
                            title="Tarih Aralığı Temizle"
                        >
                            <CalendarIcon size={16} />
                            <span className="text-xs font-bold">Aralığı Sil</span>
                        </button>

                        <button
                            onClick={handleDeleteAll}
                            className="flex items-center gap-2 px-3 py-2 bg-binance-gray hover:bg-red-500/20 text-gray-400 hover:text-red-500 rounded-lg transition-colors border border-transparent hover:border-red-500/30"
                            title="Tüm Logları Temizle"
                        >
                            <Trash2 size={16} />
                            <span className="text-xs font-bold">Tümünü Sil</span>
                        </button>
                        <button onClick={fetchLogs} className="p-2 bg-binance-gray rounded-lg"><RefreshCw size={18} className={loading ? "animate-spin" : ""} /></button>
                    </div>
                </div>
            </header>
            <main className="pt-20 px-4 pb-8">
                <div className="w-full mx-auto">
                    {/* Log Type Tabs with Delete Buttons */}
                    <div className="flex items-center justify-between mb-4 p-3 bg-binance-gray/30 rounded-xl border border-binance-gray">
                        <div className="flex items-center gap-2">
                            <button
                                onClick={() => setActiveLogType("ALL")}
                                className={`px-4 py-2 rounded-lg text-sm font-bold transition-colors ${activeLogType === "ALL" ? "bg-binance-yellow text-black" : "bg-binance-gray text-gray-400 hover:text-white"}`}
                            >
                                Tümü ({logs.length})
                            </button>
                            {(Object.keys(LOG_TYPES) as LogTypeKey[]).map(type => {
                                const config = LOG_TYPES[type];
                                const count = logs.filter(l => (l.log_type || "SYSTEM") === type).length;
                                return (
                                    <button
                                        key={type}
                                        onClick={() => setActiveLogType(type)}
                                        className={`px-4 py-2 rounded-lg text-sm font-bold transition-colors ${activeLogType === type ? `${config.bgColor} ${config.color} border ${config.borderColor}` : "bg-binance-gray text-gray-400 hover:text-white"}`}
                                    >
                                        {config.label} ({count})
                                    </button>
                                );
                            })}
                        </div>
                        <div className="flex items-center gap-2">
                            {(Object.keys(LOG_TYPES) as LogTypeKey[]).map(type => {
                                const config = LOG_TYPES[type];
                                return (
                                    <button
                                        key={`delete-${type}`}
                                        onClick={() => handleDeleteByType(type)}
                                        disabled={deletingType === type}
                                        className={`flex items-center gap-1 px-2 py-1 rounded text-xs font-bold transition-colors ${config.bgColor} ${config.color} border ${config.borderColor} hover:opacity-80 disabled:opacity-50`}
                                        title={`${config.label} Sil`}
                                    >
                                        <Trash2 size={12} />
                                        {deletingType === type ? <RefreshCw size={12} className="animate-spin" /> : config.label.split(' ')[0]}
                                    </button>
                                );
                            })}
                        </div>
                    </div>

                    <div className="grid grid-cols-4 gap-4 mb-6">
                        <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-4">
                            <div className="text-gray-400 text-xs mb-1">Toplam Analiz</div>
                            <div className="text-2xl font-bold">{stats.scanned_symbols || filteredLogs.length}</div>
                        </div>
                        <div className="bg-trade-green/10 border border-trade-green/30 rounded-xl p-4">
                            <div className="text-trade-green text-xs mb-1">✅ YES (İşlem Açıldı)</div>
                            <div className="text-2xl font-bold text-trade-green">{filteredLogs.filter(l => l.signal?.includes('YES')).length}</div>
                        </div>
                        <div className="bg-trade-red/10 border border-trade-red/30 rounded-xl p-4">
                            <div className="text-trade-red text-xs mb-1">❌ NO (İşlem Yok)</div>
                            <div className="text-2xl font-bold text-trade-red">{filteredLogs.filter(l => l.signal?.includes('NO') || l.signal?.includes('FAILED')).length}</div>
                        </div>
                        <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-4">
                            <div className="text-gray-400 text-xs mb-1">Hata</div>
                            <div className="text-2xl font-bold text-trade-red">{filteredLogs.filter((l) => l.level === "ERROR").length}</div>
                        </div>
                    </div>
                    <div className="bg-binance-gray/30 border border-binance-gray rounded-xl overflow-hidden max-h-[600px] overflow-y-auto">
                        <table className="w-full">
                            <thead className="bg-binance-black sticky top-0">
                                <tr className="text-left text-xs text-gray-500 uppercase">
                                    <th className="px-4 py-3">Zaman</th>
                                    <th className="px-4 py-3">Sembol</th>
                                    <th className="px-4 py-3">Güven</th>
                                    <th className="px-4 py-3">Karar</th>
                                    <th className="px-4 py-3">Özet</th>
                                </tr>
                            </thead>
                            <tbody>
                                {logs.length === 0 ? (
                                    <tr>
                                        <td colSpan={5} className="text-center py-12 text-gray-500">
                                            <Bot size={48} className="mx-auto mb-4 opacity-30" />
                                            <p>Henuz log yok</p>
                                        </td>
                                    </tr>
                                ) : (
                                    logs.map((log, idx) => (
                                        <tr
                                            key={`${log.timestamp}-${log.symbol || 'g'}-${idx}`}
                                            className={`border-t border-binance-gray/50 hover:bg-binance-gray/30 cursor-pointer transition-colors ${log.signal?.includes('YES') ? 'bg-trade-green/5' : ''}`}
                                            onClick={() => log.symbol && setSelectedSymbol(log.symbol)}
                                        >
                                            <td className="px-4 py-3 text-xs text-gray-400 font-mono">
                                                <Clock size={12} className="inline mr-1" />{log.timestamp}
                                            </td>
                                            <td className="px-4 py-3">
                                                <span className="font-bold text-binance-yellow hover:underline">{log.symbol || "-"}</span>
                                                {log.symbol && <span className="text-xs text-gray-500 ml-2">🔍 tıkla</span>}
                                            </td>
                                            <td className="px-4 py-3 font-mono text-center">
                                                {log.score !== undefined ? (
                                                    <span className={`px-2 py-1 rounded ${Math.abs(log.score) >= 0.7 ? 'bg-trade-green/20 text-trade-green' : Math.abs(log.score) >= 0.5 ? 'bg-yellow-500/20 text-yellow-400' : 'bg-gray-500/20 text-gray-400'}`}>
                                                        %{Math.min(100, Math.abs(log.score * 100)).toFixed(0)}
                                                    </span>
                                                ) : "-"}
                                            </td>
                                            <td className="px-4 py-3">
                                                {log.signal?.includes('YES') ? (
                                                    <span className="px-3 py-1 rounded-full text-xs font-bold bg-trade-green/20 text-trade-green border border-trade-green/30">
                                                        ✅ YES
                                                    </span>
                                                ) : log.signal?.includes('NO') || log.signal?.includes('FAILED') ? (
                                                    <span className="px-3 py-1 rounded-full text-xs font-bold bg-trade-red/20 text-trade-red border border-trade-red/30">
                                                        ❌ NO
                                                    </span>
                                                ) : (
                                                    <span className="px-3 py-1 rounded-full text-xs font-bold bg-gray-500/20 text-gray-400 border border-gray-500/30">
                                                        {log.signal || "-"}
                                                    </span>
                                                )}
                                            </td>
                                            <td className="px-4 py-3 text-xs text-gray-300 max-w-md truncate">{log.message}</td>
                                        </tr>
                                    ))
                                )}
                            </tbody>
                        </table>
                    </div>

                    {/* Legend */}
                    <div className="mt-4 p-4 bg-binance-gray/20 rounded-xl border border-binance-gray">
                        <div className="text-xs text-gray-500 mb-2 font-bold uppercase">Filtre Renk Kodları</div>
                        <div className="flex flex-wrap gap-4 text-xs">
                            <span>🟢 Temel Filtreler (Vol, Güven, RSI)</span>
                            <span>🟡 Piyasa Durumu</span>
                            <span>🟣 Backtest</span>
                            <span>🔵 AI Duygu Analizi</span>
                            <span>🟠 Takvim</span>
                            <span>🩷 Trend</span>
                        </div>
                        <div className="text-xs text-gray-500 mt-2">💡 Detayları görmek için sembol üzerine tıklayın</div>
                    </div>
                </div>
            </main>
        </div>
    );
}
