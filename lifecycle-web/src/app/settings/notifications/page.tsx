"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    Bell, ChevronLeft, Mail, MessageCircle, Smartphone,
    Save, TestTube, Check, X, Loader2, Settings
} from "lucide-react";

interface NotificationSettings {
    telegram_enabled: boolean;
    telegram_chat_id: string | null;
    telegram_trade_open: boolean;
    telegram_trade_close: boolean;
    telegram_stop_loss: boolean;
    telegram_take_profit: boolean;
    telegram_daily_report: boolean;
    telegram_risk_alert: boolean;

    email_enabled: boolean;
    email_address: string | null;
    email_trade_open: boolean;
    email_trade_close: boolean;
    email_daily_report: boolean;
    email_weekly_report: boolean;
    email_risk_alert: boolean;

    push_enabled: boolean;
    push_subscription: string | null;
    push_trade_open: boolean;
    push_trade_close: boolean;
    push_risk_alert: boolean;
}

const defaultSettings: NotificationSettings = {
    telegram_enabled: false,
    telegram_chat_id: null,
    telegram_trade_open: true,
    telegram_trade_close: true,
    telegram_stop_loss: true,
    telegram_take_profit: true,
    telegram_daily_report: true,
    telegram_risk_alert: true,
    email_enabled: false,
    email_address: null,
    email_trade_open: false,
    email_trade_close: true,
    email_daily_report: true,
    email_weekly_report: true,
    email_risk_alert: true,
    push_enabled: false,
    push_subscription: null,
    push_trade_open: true,
    push_trade_close: true,
    push_risk_alert: true,
};

export default function NotificationSettingsPage() {
    const router = useRouter();
    const { token, isAuthenticated, isLoading: authLoading } = useAuth();
    const { sendCommand, connected } = useBackendWebSocket();

    const [settings, setSettings] = useState<NotificationSettings>(defaultSettings);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [testing, setTesting] = useState<string | null>(null);
    const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

    useEffect(() => {
        if (!authLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [isAuthenticated, authLoading, router]);

    const fetchSettings = useCallback(async () => {
        if (!connected) return;
        try {
            const result = await sendCommand("GET_NOTIFICATION_SETTINGS", {});
            if (result.success && result.data) {
                setSettings(result.data);
            }
        } catch (e) {
            // console.error("Failed to fetch settings:", e);

        } finally {
            setLoading(false);
        }
    }, [sendCommand, connected]);

    // Fetch on connect
    useEffect(() => {
        fetchSettings();
    }, [fetchSettings]);

    const handleSave = async () => {
        if (!connected) return;
        setSaving(true);
        setMessage(null);
        try {
            const result = await sendCommand("SAVE_NOTIFICATION_SETTINGS", settings);
            if (result.success) {
                setMessage({ type: "success", text: "Ayarlar kaydedildi!" });
            } else {
                throw new Error("Failed to save");
            }
        } catch (e) {
            setMessage({ type: "error", text: "Ayarlar kaydedilemedi" });
        } finally {
            setSaving(false);
        }
    };

    const handleTest = async (type: "telegram" | "email") => {
        if (!connected) return;
        setTesting(type);
        setMessage(null);
        try {
            const result = await sendCommand("TEST_NOTIFICATION", { type });
            if (result.success) {
                setMessage({ type: "success", text: `${type === "telegram" ? "Telegram" : "E-posta"} test bildirimi gönderildi!` });
            } else {
                throw new Error("Test failed");
            }
        } catch (e) {
            setMessage({ type: "error", text: "Test bildirimi gönderilemedi" });
        } finally {
            setTesting(null);
        }
    };

    const handlePushSubscribe = async () => {
        if (!("serviceWorker" in navigator) || !("PushManager" in window)) {
            setMessage({ type: "error", text: "Tarayıcınız push bildirimlerini desteklemiyor" });
            return;
        }

        try {
            const permission = await Notification.requestPermission();
            if (permission !== "granted") {
                setMessage({ type: "error", text: "Bildirim izni reddedildi" });
                return;
            }

            // Get VAPID key via WebSocket
            const keyResult = await sendCommand("GET_VAPID_KEY", {});
            if (!keyResult.success) throw new Error("VAPID key not available");
            const key = keyResult.data?.key;

            const registration = await navigator.serviceWorker.ready;
            const subscription = await registration.pushManager.subscribe({
                userVisibleOnly: true,
                applicationServerKey: key,
            });

            // Send subscription to server via WebSocket
            const result = await sendCommand("SUBSCRIBE_PUSH", {
                endpoint: subscription.endpoint,
                keys: {
                    p256dh: btoa(String.fromCharCode.apply(null, Array.from(new Uint8Array(subscription.getKey("p256dh")!)))),
                    auth: btoa(String.fromCharCode.apply(null, Array.from(new Uint8Array(subscription.getKey("auth")!)))),
                },
            });

            if (result.success) {
                setSettings({ ...settings, push_enabled: true });
                setMessage({ type: "success", text: "Push bildirimleri etkinleştirildi!" });
            }
        } catch (e) {
            // console.error("Push subscription error:", e);

            setMessage({ type: "error", text: "Push bildirimleri etkinleştirilemedi" });
        }
    };

    const Toggle = ({ checked, onChange }: { checked: boolean; onChange: (v: boolean) => void }) => (
        <button
            onClick={() => onChange(!checked)}
            className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${checked ? "bg-binance-yellow" : "bg-gray-600"
                }`}
        >
            <span
                className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${checked ? "translate-x-6" : "translate-x-1"
                    }`}
            />
        </button>
    );

    if (authLoading || loading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <Loader2 className="w-8 h-8 animate-spin text-binance-yellow" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            <header className="bg-binance-gray/50 border-b border-binance-gray sticky top-0 z-50">
                <div className="max-w-3xl mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-4">
                            <button
                                onClick={() => router.back()}
                                className="p-2 hover:bg-binance-gray rounded-lg"
                            >
                                <ChevronLeft size={20} />
                            </button>
                            <div className="flex items-center gap-3">
                                <Settings className="w-6 h-6 text-binance-yellow" />
                                <h1 className="text-lg font-bold">Bildirim Ayarları</h1>
                            </div>
                        </div>
                        <button
                            onClick={handleSave}
                            disabled={saving}
                            className="flex items-center gap-2 px-4 py-2 bg-binance-yellow text-black rounded-lg font-medium hover:bg-binance-yellow/90 disabled:opacity-50"
                        >
                            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                            Kaydet
                        </button>
                    </div>
                </div>
            </header>

            <main className="max-w-3xl mx-auto px-4 py-6 space-y-6">
                {message && (
                    <div className={`p-4 rounded-lg flex items-center gap-2 ${message.type === "success" ? "bg-green-500/20 text-green-400" : "bg-red-500/20 text-red-400"
                        }`}>
                        {message.type === "success" ? <Check className="w-5 h-5" /> : <X className="w-5 h-5" />}
                        {message.text}
                    </div>
                )}

                {/* Telegram Section */}
                <section className="bg-binance-gray/30 rounded-xl border border-binance-gray p-6">
                    <div className="flex items-center justify-between mb-6">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-lg bg-blue-500/20 flex items-center justify-center">
                                <MessageCircle className="w-5 h-5 text-blue-400" />
                            </div>
                            <div>
                                <h2 className="font-semibold">Telegram Bildirimleri</h2>
                                <p className="text-sm text-gray-400">Anlık bildirimler için Telegram botu</p>
                            </div>
                        </div>
                        <Toggle
                            checked={settings.telegram_enabled}
                            onChange={(v) => setSettings({ ...settings, telegram_enabled: v })}
                        />
                    </div>

                    {settings.telegram_enabled && (
                        <div className="space-y-4 pl-13">
                            <div>
                                <label className="text-sm text-gray-400 mb-1 block">Chat ID</label>
                                <div className="flex gap-2">
                                    <input
                                        type="text"
                                        value={settings.telegram_chat_id || ""}
                                        onChange={(e) => setSettings({ ...settings, telegram_chat_id: e.target.value })}
                                        placeholder="Telegram Chat ID"
                                        className="flex-1 px-4 py-2 bg-binance-gray rounded-lg border border-binance-gray/50 focus:border-binance-yellow outline-none"
                                    />
                                    <button
                                        onClick={() => handleTest("telegram")}
                                        disabled={testing === "telegram" || !settings.telegram_chat_id}
                                        className="px-4 py-2 bg-blue-500/20 text-blue-400 rounded-lg hover:bg-blue-500/30 disabled:opacity-50"
                                    >
                                        {testing === "telegram" ? <Loader2 className="w-4 h-4 animate-spin" /> : <TestTube className="w-4 h-4" />}
                                    </button>
                                </div>
                            </div>

                            <div className="grid grid-cols-2 gap-3 pt-4 border-t border-binance-gray/50">
                                {[
                                    { key: "telegram_trade_open", label: "İşlem Açıldığında" },
                                    { key: "telegram_trade_close", label: "İşlem Kapandığında" },
                                    { key: "telegram_stop_loss", label: "Stop Loss Tetiklendiğinde" },
                                    { key: "telegram_take_profit", label: "Take Profit Tetiklendiğinde" },
                                    { key: "telegram_daily_report", label: "Günlük Rapor" },
                                    { key: "telegram_risk_alert", label: "Risk Uyarıları" },
                                ].map(({ key, label }) => (
                                    <label key={key} className="flex items-center justify-between p-3 bg-binance-gray/30 rounded-lg">
                                        <span className="text-sm">{label}</span>
                                        <Toggle
                                            checked={(settings as any)[key]}
                                            onChange={(v) => setSettings({ ...settings, [key]: v })}
                                        />
                                    </label>
                                ))}
                            </div>
                        </div>
                    )}
                </section>

                {/* Email Section */}
                <section className="bg-binance-gray/30 rounded-xl border border-binance-gray p-6">
                    <div className="flex items-center justify-between mb-6">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-lg bg-purple-500/20 flex items-center justify-center">
                                <Mail className="w-5 h-5 text-purple-400" />
                            </div>
                            <div>
                                <h2 className="font-semibold">E-posta Bildirimleri</h2>
                                <p className="text-sm text-gray-400">Raporlar ve önemli uyarılar</p>
                            </div>
                        </div>
                        <Toggle
                            checked={settings.email_enabled}
                            onChange={(v) => setSettings({ ...settings, email_enabled: v })}
                        />
                    </div>

                    {settings.email_enabled && (
                        <div className="space-y-4">
                            <div>
                                <label className="text-sm text-gray-400 mb-1 block">E-posta Adresi</label>
                                <div className="flex gap-2">
                                    <input
                                        type="email"
                                        value={settings.email_address || ""}
                                        onChange={(e) => setSettings({ ...settings, email_address: e.target.value })}
                                        placeholder="ornek@email.com"
                                        className="flex-1 px-4 py-2 bg-binance-gray rounded-lg border border-binance-gray/50 focus:border-binance-yellow outline-none"
                                    />
                                    <button
                                        onClick={() => handleTest("email")}
                                        disabled={testing === "email" || !settings.email_address}
                                        className="px-4 py-2 bg-purple-500/20 text-purple-400 rounded-lg hover:bg-purple-500/30 disabled:opacity-50"
                                    >
                                        {testing === "email" ? <Loader2 className="w-4 h-4 animate-spin" /> : <TestTube className="w-4 h-4" />}
                                    </button>
                                </div>
                            </div>

                            <div className="grid grid-cols-2 gap-3 pt-4 border-t border-binance-gray/50">
                                {[
                                    { key: "email_trade_open", label: "İşlem Açıldığında" },
                                    { key: "email_trade_close", label: "İşlem Kapandığında" },
                                    { key: "email_daily_report", label: "Günlük Rapor" },
                                    { key: "email_weekly_report", label: "Haftalık Rapor" },
                                    { key: "email_risk_alert", label: "Risk Uyarıları" },
                                ].map(({ key, label }) => (
                                    <label key={key} className="flex items-center justify-between p-3 bg-binance-gray/30 rounded-lg">
                                        <span className="text-sm">{label}</span>
                                        <Toggle
                                            checked={(settings as any)[key]}
                                            onChange={(v) => setSettings({ ...settings, [key]: v })}
                                        />
                                    </label>
                                ))}
                            </div>
                        </div>
                    )}
                </section>

                {/* Push Section */}
                <section className="bg-binance-gray/30 rounded-xl border border-binance-gray p-6">
                    <div className="flex items-center justify-between mb-6">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-lg bg-green-500/20 flex items-center justify-center">
                                <Smartphone className="w-5 h-5 text-green-400" />
                            </div>
                            <div>
                                <h2 className="font-semibold">Tarayıcı Bildirimleri</h2>
                                <p className="text-sm text-gray-400">Push bildirimleri (PWA)</p>
                            </div>
                        </div>
                        {settings.push_enabled ? (
                            <Toggle
                                checked={settings.push_enabled}
                                onChange={(v) => setSettings({ ...settings, push_enabled: v })}
                            />
                        ) : (
                            <button
                                onClick={handlePushSubscribe}
                                className="px-4 py-2 bg-green-500/20 text-green-400 rounded-lg hover:bg-green-500/30"
                            >
                                Etkinleştir
                            </button>
                        )}
                    </div>

                    {settings.push_enabled && (
                        <div className="grid grid-cols-2 gap-3 pt-4 border-t border-binance-gray/50">
                            {[
                                { key: "push_trade_open", label: "İşlem Açıldığında" },
                                { key: "push_trade_close", label: "İşlem Kapandığında" },
                                { key: "push_risk_alert", label: "Risk Uyarıları" },
                            ].map(({ key, label }) => (
                                <label key={key} className="flex items-center justify-between p-3 bg-binance-gray/30 rounded-lg">
                                    <span className="text-sm">{label}</span>
                                    <Toggle
                                        checked={(settings as any)[key]}
                                        onChange={(v) => setSettings({ ...settings, [key]: v })}
                                    />
                                </label>
                            ))}
                        </div>
                    )}
                </section>
            </main>
        </div>
    );
}
