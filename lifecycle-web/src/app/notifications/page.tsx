"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    Bell, ChevronLeft, Check, Trash2, Settings,
    MessageSquare, TrendingUp, AlertTriangle, Info,
    CheckCircle, Filter, MailOpen, Mail
} from "lucide-react";

interface Notification {
    id: string;
    type: "signal" | "system" | "alert" | "info";
    title: string;
    message: string;
    timestamp: string;
    read: boolean;
    action_url?: string;
}

const TYPE_CONFIG: Record<string, { icon: any; bg: string; text: string }> = {
    signal: { icon: TrendingUp, bg: "bg-trade-green/20", text: "text-trade-green" },
    alert: { icon: AlertTriangle, bg: "bg-yellow-500/20", text: "text-yellow-500" },
    system: { icon: Settings, bg: "bg-blue-500/20", text: "text-blue-400" },
    info: { icon: Info, bg: "bg-purple-500/20", text: "text-purple-400" }
};

export default function NotificationsPage() {
    const router = useRouter();
    const { user, token, isAuthenticated, isLoading } = useAuth();
    const { sendCommand, connected } = useBackendWebSocket();

    const [notifications, setNotifications] = useState<Notification[]>([]);
    const [filter, setFilter] = useState<string>("all");
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [isAuthenticated, isLoading, router]);

    const fetchNotifications = useCallback(async () => {
        if (!connected) return;
        setLoading(true);
        try {
            const result = await sendCommand("GET_NOTIFICATIONS", {});
            if (result.success && Array.isArray(result.data)) {
                setNotifications(result.data);
            } else {
                // Fallback demo data
                setNotifications([
                    {
                        id: "1",
                        type: "signal",
                        title: "🚀 BTCUSDT Alım Sinyali",
                        message: "AI analizi güçlü bir alım fırsatı tespit etti. Güven: %87",
                        timestamp: "5 dakika önce",
                        read: false,
                        action_url: "/dashboard"
                    },
                    {
                        id: "2",
                        type: "system",
                        title: "🔧 Sistem Güncellemesi",
                        message: "Yeni özellikler eklendi",
                        timestamp: "1 saat önce",
                        read: true
                    }
                ]);
            }
        } catch (e) {
            console.error("Notifications fetch error:", e);
        } finally {
            setLoading(false);
        }
    }, [sendCommand, connected]);

    // Fetch on connect
    useEffect(() => {
        fetchNotifications();
    }, [fetchNotifications]);

    const markAsRead = async (id: string) => {
        await sendCommand("MARK_NOTIFICATION_READ", { notification_id: id });
        setNotifications(notifications.map(n =>
            n.id === id ? { ...n, read: true } : n
        ));
    };

    const markAllAsRead = async () => {
        setNotifications(notifications.map(n => ({ ...n, read: true })));
    };

    const deleteNotification = async (id: string) => {
        setNotifications(notifications.filter(n => n.id !== id));
    };

    const clearAll = async () => {
        if (!confirm("Tüm bildirimleri silmek istediğinize emin misiniz?")) return;
        setNotifications([]);
    };

    const filteredNotifications = notifications.filter(n => {
        if (filter === "all") return true;
        if (filter === "unread") return !n.read;
        return n.type === filter;
    });

    const unreadCount = notifications.filter(n => !n.read).length;

    if (isLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <Bell size={48} className="text-binance-yellow animate-pulse" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {/* Header */}
            <header className="bg-binance-gray/50 border-b border-binance-gray sticky top-0 z-50">
                <div className="max-w-3xl mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-4">
                            <button
                                onClick={() => router.push("/dashboard")}
                                className="p-2 hover:bg-binance-gray rounded-lg transition-colors"
                            >
                                <ChevronLeft size={20} />
                            </button>
                            <div className="flex items-center space-x-3">
                                <div className="relative">
                                    <Bell size={24} className="text-binance-yellow" />
                                    {unreadCount > 0 && (
                                        <span className="absolute -top-1 -right-1 w-5 h-5 bg-trade-red text-white text-xs font-bold rounded-full flex items-center justify-center">
                                            {unreadCount}
                                        </span>
                                    )}
                                </div>
                                <div>
                                    <h1 className="text-lg font-bold">Bildirimler</h1>
                                    <p className="text-xs text-gray-400">{unreadCount} okunmamış</p>
                                </div>
                            </div>
                        </div>
                        <div className="flex gap-2">
                            {unreadCount > 0 && (
                                <button
                                    onClick={markAllAsRead}
                                    className="text-sm text-binance-yellow hover:underline"
                                >
                                    Tümünü Okundu İşaretle
                                </button>
                            )}
                        </div>
                    </div>
                </div>
            </header>

            <main className="max-w-3xl mx-auto px-4 py-6">
                {/* Filters */}
                <div className="flex gap-2 mb-6 overflow-x-auto pb-2">
                    {[
                        { id: "all", label: "Tümü" },
                        { id: "unread", label: "Okunmamış" },
                        { id: "signal", label: "Sinyaller" },
                        { id: "alert", label: "Uyarılar" },
                        { id: "system", label: "Sistem" },
                        { id: "info", label: "Bilgi" }
                    ].map(f => (
                        <button
                            key={f.id}
                            onClick={() => setFilter(f.id)}
                            className={`px-4 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition-colors ${filter === f.id
                                ? "bg-binance-yellow text-black"
                                : "bg-binance-gray/50 text-gray-400 hover:text-white"
                                }`}
                        >
                            {f.label}
                        </button>
                    ))}
                </div>

                {/* Notifications List */}
                {loading ? (
                    <div className="text-center py-12 text-gray-500">Yükleniyor...</div>
                ) : filteredNotifications.length === 0 ? (
                    <div className="bg-binance-gray/30 rounded-xl p-12 text-center">
                        <Bell size={48} className="mx-auto mb-4 text-gray-600" />
                        <p className="text-gray-400">Bildirim yok</p>
                    </div>
                ) : (
                    <div className="space-y-3">
                        {filteredNotifications.map(notification => {
                            const config = TYPE_CONFIG[notification.type];
                            const Icon = config.icon;

                            return (
                                <div
                                    key={notification.id}
                                    className={`bg-binance-gray/30 rounded-xl p-4 border transition-all ${notification.read
                                        ? "border-binance-gray"
                                        : "border-binance-yellow/50 bg-binance-yellow/5"
                                        }`}
                                >
                                    <div className="flex gap-4">
                                        <div className={`w-10 h-10 rounded-lg ${config.bg} flex items-center justify-center flex-shrink-0`}>
                                            <Icon size={20} className={config.text} />
                                        </div>
                                        <div className="flex-1 min-w-0">
                                            <div className="flex items-start justify-between gap-2">
                                                <h4 className={`font-medium ${notification.read ? "text-gray-300" : "text-white"}`}>
                                                    {notification.title}
                                                </h4>
                                                <span className="text-xs text-gray-500 whitespace-nowrap">
                                                    {notification.timestamp}
                                                </span>
                                            </div>
                                            <p className="text-sm text-gray-400 mt-1">{notification.message}</p>
                                            <div className="flex items-center gap-3 mt-3">
                                                {notification.action_url && (
                                                    <button
                                                        onClick={() => router.push(notification.action_url!)}
                                                        className="text-sm text-binance-yellow hover:underline"
                                                    >
                                                        Detaylar →
                                                    </button>
                                                )}
                                                {!notification.read && (
                                                    <button
                                                        onClick={() => markAsRead(notification.id)}
                                                        className="text-sm text-gray-500 hover:text-white flex items-center gap-1"
                                                    >
                                                        <Check size={14} />
                                                        Okundu
                                                    </button>
                                                )}
                                                <button
                                                    onClick={() => deleteNotification(notification.id)}
                                                    className="text-sm text-gray-500 hover:text-trade-red flex items-center gap-1"
                                                >
                                                    <Trash2 size={14} />
                                                    Sil
                                                </button>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                )}

                {/* Clear All */}
                {notifications.length > 0 && (
                    <div className="text-center mt-8">
                        <button
                            onClick={clearAll}
                            className="text-sm text-gray-500 hover:text-trade-red"
                        >
                            Tüm Bildirimleri Temizle
                        </button>
                    </div>
                )}
            </main>
        </div>
    );
}
