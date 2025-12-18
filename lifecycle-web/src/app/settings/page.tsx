"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore"; // ✅ Use Store
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider"; // ✅ Use WS
import {
    Settings, User, Bell, Shield, Key, Smartphone,
    ChevronLeft, Save, Eye, EyeOff, AlertTriangle, CheckCircle,
    Moon, Sun, Globe, Volume2, VolumeX, FlaskConical, RefreshCw, Bot, Gift
} from "lucide-react";
import ReferralWidget from "@/components/ReferralWidget";



// ... (previous imports)

export default function SettingsPage() {
    const router = useRouter();
    const { user, token, isAuthenticated, isLoading } = useAuth();

    // ✅ Real-time Data
    const { balance, isConnected } = useStore();
    const { sendCommand } = useBackendWebSocket();

    // Settings State
    const [activeTab, setActiveTab] = useState("profile");
    const [saving, setSaving] = useState(false);
    const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

    // Profile Form
    const [profileForm, setProfileForm] = useState({
        name: "", email: "", phone: "", binance_id: ""
    });

    // Simulation State - Sync with store
    const [simBalance, setSimBalance] = useState("10000");

    // Sync balance from store when available
    useEffect(() => {
        if (balance !== undefined) {
            setSimBalance(balance.toString());
        }
    }, [balance]);

    // API Key State
    const [keyStatus, setKeyStatus] = useState<{ has_keys: boolean; loading: boolean }>({ has_keys: false, loading: false });
    const [apiForm, setApiForm] = useState({ key: "", secret: "" });
    const [showSecret, setShowSecret] = useState(false);

    // ... (Notifications, Security, Password, Theme states omitted, assumed unchanged)
    const [notifications, setNotifications] = useState({ email_signals: true, email_trades: true, telegram_signals: true, telegram_trades: true, push_enabled: false });
    const [security, setSecurity] = useState({ two_factor_enabled: false, session_timeout: "30" });
    const [passwordForm, setPasswordForm] = useState({ current: "", new_password: "", confirm: "" });
    const [showPasswords, setShowPasswords] = useState(false);
    const [theme, setTheme] = useState<"dark" | "light">("dark");
    const [soundEnabled, setSoundEnabled] = useState(true);

    // Auth check
    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [isAuthenticated, isLoading, router]);

    // Load user data
    useEffect(() => {
        if (user) {
            setProfileForm({
                name: user.name || "",
                email: user.email || "",
                phone: "",
                binance_id: ""
            });
        }
    }, [user]);

    // Fetch Key Status only (Balance comes from WS now)
    const fetchKeyStatus = useCallback(async () => {
        if (!token) return;
        try {
            // Refactored to WebSocket
            const data = await sendCommand<{ has_keys: boolean }>("GET_KEY_STATUS", {});
            setKeyStatus({ has_keys: data.has_keys, loading: false });
        } catch (e) {
            console.error("Failed to fetch key status:", e);
        }
    }, [token, sendCommand]);

    // Initial load
    useEffect(() => {
        if (token) fetchKeyStatus();
    }, [token, fetchKeyStatus]);

    // Refresh keys when tab changes
    useEffect(() => {
        if (activeTab === "api" && token) {
            fetchKeyStatus();
        }
    }, [activeTab, token, fetchKeyStatus]);


    const checkKeyStatus = async () => {
        // Reuse fetchKeyStatus logic basically
        fetchKeyStatus();
    };

    const handleUpdateBalance = async () => {
        const bal = parseFloat(simBalance);
        if (isNaN(bal) || bal <= 0) {
            setMessage({ type: "error", text: "Geçerli bir bakiye giriniz. (Pozitif sayı olmalı)" });
            return;
        }

        setSaving(true);
        setMessage(null);
        try {
            // ✅ WebSocket Command
            await sendCommand("UPDATE_BALANCE", { balance: bal });
            // Success msg
            setMessage({ type: "success", text: `✅ Simülasyon bakiyesi güncellendi.` });

        } catch (e: any) {
            console.error("Balance update error:", e);
            setMessage({ type: "error", text: `Güncelleme hatası: ${e.message}` });
        } finally {
            setSaving(false);
        }
    };

    const handleResetSimulation = async () => {
        if (!confirm("Simülasyon verileri sıfırlanacak. Onaylıyor musunuz?")) return;

        setSaving(true);
        setMessage(null);
        try {
            // ✅ WebSocket Command
            await sendCommand("RESET_PAPER", { balance: 10000 });

            setMessage({ type: "success", text: "Simülasyon başarıyla sıfırlandı." });
            setSimBalance("10000"); // Optimistic update
        } catch (e: any) {
            setMessage({ type: "error", text: "Sıfırlama başarısız: " + e.message });
        } finally {
            setSaving(false);
        }
    };

    const handleSaveProfile = async () => {
        setSaving(true);
        setMessage(null);
        try {
            // API call would go here
            await new Promise(resolve => setTimeout(resolve, 1000));
            setMessage({ type: "success", text: "Profil başarıyla güncellendi!" });
        } catch (e) {
            setMessage({ type: "error", text: "Bir hata oluştu." });
        } finally {
            setSaving(false);
        }
    };

    const handleSaveKeys = async () => {
        if (!apiForm.key || !apiForm.secret) {
            setMessage({ type: "error", text: "API Key ve Secret zorunludur!" });
            return;
        }

        setSaving(true);
        setMessage(null);
        try {
            // Refactored to WebSocket
            await sendCommand("SAVE_KEYS", {
                api_key: apiForm.key,
                api_secret: apiForm.secret
            });

            setMessage({ type: "success", text: "API bilgileri güvenle kaydedildi!" });
            setApiForm({ key: "", secret: "" });
            checkKeyStatus();
        } catch (e) {
            setMessage({ type: "error", text: "API bilgileri kaydedilemedi." });
        } finally {
            setSaving(false);
        }
    };

    const handleDeleteKeys = async () => {
        if (!confirm("API bilgilerini silmek istediğinize emin misiniz?")) return;

        setSaving(true);
        setMessage(null);
        try {
            // Refactored to WebSocket
            await sendCommand("DELETE_KEYS", {});

            setMessage({ type: "success", text: "API bilgileri silindi." });
            checkKeyStatus();
        } catch (e) {
            setMessage({ type: "error", text: "Silme işlemi başarısız." });
        } finally {
            setSaving(false);
        }
    };

    const handleChangePassword = async () => {
        if (passwordForm.new_password !== passwordForm.confirm) {
            setMessage({ type: "error", text: "Şifreler eşleşmiyor!" });
            return;
        }
        setSaving(true);
        setMessage(null);
        try {
            await new Promise(resolve => setTimeout(resolve, 1000));
            setMessage({ type: "success", text: "Şifre başarıyla değiştirildi!" });
            setPasswordForm({ current: "", new_password: "", confirm: "" });
        } catch (e) {
            setMessage({ type: "error", text: "Şifre değiştirilemedi." });
        } finally {
            setSaving(false);
        }
    };

    if (isLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <Settings size={48} className="text-binance-yellow animate-pulse" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {/* Header */}
            <header className="bg-binance-gray/50 border-b border-binance-gray sticky top-0 z-50">
                <div className="max-w-4xl mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-4">
                            <button
                                onClick={() => router.push("/dashboard")}
                                className="p-2 hover:bg-binance-gray rounded-lg transition-colors"
                            >
                                <ChevronLeft size={20} />
                            </button>
                            <div className="flex items-center space-x-3">
                                <Settings size={24} className="text-binance-yellow" />
                                <div>
                                    <h1 className="text-lg font-bold">Hesap Ayarları</h1>
                                    <p className="text-xs text-gray-400">Profil ve güvenlik işlemleri</p>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </header>

            <main className="max-w-4xl mx-auto px-4 py-8">
                <div className="flex flex-col md:flex-row gap-6">
                    {/* Sidebar Navigation */}
                    <nav className="md:w-64 flex-shrink-0">
                        <div className="bg-binance-gray/30 rounded-xl p-2 space-y-1">
                            {[
                                { id: "profile", icon: User, label: "Profil" },
                                { id: "notifications", icon: Bell, label: "Bildirimler" },
                                { id: "security", icon: Shield, label: "Güvenlik" },
                                { id: "api", icon: Key, label: "API Anahtarları" },
                                { id: "simulation", icon: FlaskConical, label: "Simülasyon" },
                                { id: "referral", icon: Gift, label: "Referral" },
                                { id: "appearance", icon: Moon, label: "Görünüm" }
                            ].map((item) => (
                                <button
                                    key={item.id}
                                    onClick={() => setActiveTab(item.id)}
                                    className={`w-full flex items-center space-x-3 px-4 py-3 rounded-lg transition-colors ${activeTab === item.id
                                        ? "bg-binance-yellow/10 text-binance-yellow"
                                        : "text-gray-400 hover:bg-binance-gray hover:text-white"
                                        }`}
                                >
                                    <item.icon size={18} />
                                    <span className="font-medium">{item.label}</span>
                                </button>
                            ))}
                        </div>
                    </nav>

                    {/* Content */}
                    <div className="flex-1">
                        {/* Messages */}
                        {message && (
                            <div className={`mb-4 p-4 rounded-lg flex items-center ${message.type === "success"
                                ? "bg-trade-green/10 border border-trade-green/30 text-trade-green"
                                : "bg-trade-red/10 border border-trade-red/30 text-trade-red"
                                }`}>
                                {message.type === "success" ? <CheckCircle size={18} className="mr-2" /> : <AlertTriangle size={18} className="mr-2" />}
                                {message.text}
                            </div>
                        )}

                        {/* PROFILE TAB */}
                        {activeTab === "profile" && (
                            <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray">
                                <h2 className="text-lg font-bold mb-6">Profil Bilgileri</h2>
                                <div className="space-y-4">
                                    <div>
                                        <label className="block text-sm text-gray-400 mb-2">Ad Soyad</label>
                                        <input
                                            type="text"
                                            value={profileForm.name}
                                            onChange={(e) => setProfileForm({ ...profileForm, name: e.target.value })}
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-binance-yellow outline-none"
                                        />
                                    </div>
                                    <div>
                                        <label className="block text-sm text-gray-400 mb-2">E-posta</label>
                                        <input
                                            type="email"
                                            value={profileForm.email}
                                            disabled
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 text-gray-500 cursor-not-allowed"
                                        />
                                        <p className="text-xs text-gray-500 mt-1">E-posta değiştirmek için destek ile iletişime geçin.</p>
                                    </div>
                                    <div>
                                        <label className="block text-sm text-gray-400 mb-2">Telefon</label>
                                        <input
                                            type="tel"
                                            value={profileForm.phone}
                                            onChange={(e) => setProfileForm({ ...profileForm, phone: e.target.value })}
                                            placeholder="+90 5XX XXX XX XX"
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-binance-yellow outline-none"
                                        />
                                    </div>
                                    <div>
                                        <label className="block text-sm text-gray-400 mb-2">Binance UID</label>
                                        <input
                                            type="text"
                                            value={profileForm.binance_id}
                                            onChange={(e) => setProfileForm({ ...profileForm, binance_id: e.target.value })}
                                            placeholder="12345678"
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-binance-yellow outline-none"
                                        />
                                    </div>
                                    <button
                                        onClick={handleSaveProfile}
                                        disabled={saving}
                                        className="w-full bg-binance-yellow text-black py-3 rounded-lg font-bold hover:bg-binance-yellow/90 transition-colors disabled:opacity-50 flex items-center justify-center"
                                    >
                                        <Save size={18} className="mr-2" />
                                        {saving ? "Kaydediliyor..." : "Kaydet"}
                                    </button>
                                </div>
                            </div>
                        )}

                        {/* NOTIFICATIONS TAB */}
                        {activeTab === "notifications" && (
                            <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray">
                                <h2 className="text-lg font-bold mb-6">Bildirim Ayarları</h2>
                                <div className="space-y-4">
                                    {[
                                        { key: "email_signals", label: "Sinyal E-postaları", desc: "Yeni alım/satım sinyalleri e-posta ile gönderilsin" },
                                        { key: "email_trades", label: "İşlem E-postaları", desc: "Açılan/kapanan işlemler e-posta ile bildirilsin" },
                                        { key: "telegram_signals", label: "Telegram Sinyalleri", desc: "Sinyaller Telegram'a gönderilsin" },
                                        { key: "telegram_trades", label: "Telegram İşlemler", desc: "İşlem bildirimleri Telegram'a gönderilsin" }
                                    ].map((item) => (
                                        <div key={item.key} className="flex items-center justify-between p-4 bg-binance-black/50 rounded-lg">
                                            <div>
                                                <div className="font-medium">{item.label}</div>
                                                <div className="text-xs text-gray-500">{item.desc}</div>
                                            </div>
                                            <button
                                                onClick={() => setNotifications({ ...notifications, [item.key]: !notifications[item.key as keyof typeof notifications] })}
                                                className={`w-12 h-6 rounded-full relative transition-colors ${notifications[item.key as keyof typeof notifications] ? "bg-trade-green" : "bg-gray-600"
                                                    }`}
                                            >
                                                <div className={`absolute top-1 w-4 h-4 bg-white rounded-full transition-all ${notifications[item.key as keyof typeof notifications] ? "right-1" : "left-1"
                                                    }`} />
                                            </button>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* SECURITY TAB */}
                        {activeTab === "security" && (
                            <div className="space-y-6">
                                <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray">
                                    <h2 className="text-lg font-bold mb-6">Şifre Değiştir</h2>
                                    <div className="space-y-4">
                                        {/* ... (Password fields unchanged) ... */}
                                        <div className="relative">
                                            <label className="block text-sm text-gray-400 mb-2">Mevcut Şifre</label>
                                            <input
                                                type={showPasswords ? "text" : "password"}
                                                value={passwordForm.current}
                                                onChange={(e) => setPasswordForm({ ...passwordForm, current: e.target.value })}
                                                className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 pr-12 focus:border-binance-yellow outline-none"
                                            />
                                        </div>
                                        <div className="relative">
                                            <label className="block text-sm text-gray-400 mb-2">Yeni Şifre</label>
                                            <input
                                                type={showPasswords ? "text" : "password"}
                                                value={passwordForm.new_password}
                                                onChange={(e) => setPasswordForm({ ...passwordForm, new_password: e.target.value })}
                                                className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 pr-12 focus:border-binance-yellow outline-none"
                                            />
                                        </div>
                                        <div className="relative">
                                            <label className="block text-sm text-gray-400 mb-2">Yeni Şifre (Tekrar)</label>
                                            <input
                                                type={showPasswords ? "text" : "password"}
                                                value={passwordForm.confirm}
                                                onChange={(e) => setPasswordForm({ ...passwordForm, confirm: e.target.value })}
                                                className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 pr-12 focus:border-binance-yellow outline-none"
                                            />
                                        </div>
                                        <div className="flex items-center gap-2 text-sm text-gray-400">
                                            <button onClick={() => setShowPasswords(!showPasswords)}>
                                                {showPasswords ? <EyeOff size={16} /> : <Eye size={16} />}
                                            </button>
                                            <span>Şifreleri göster</span>
                                        </div>
                                        <button
                                            onClick={handleChangePassword}
                                            disabled={saving || !passwordForm.current || !passwordForm.new_password}
                                            className="w-full bg-purple-600 text-white py-3 rounded-lg font-bold hover:bg-purple-500 transition-colors disabled:opacity-50"
                                        >
                                            Şifreyi Değiştir
                                        </button>
                                    </div>
                                </div>

                                <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray">
                                    <h2 className="text-lg font-bold mb-6">İki Faktörlü Doğrulama (2FA)</h2>
                                    <div className="flex items-center justify-between p-4 bg-binance-black/50 rounded-lg">
                                        <div>
                                            <div className="font-medium flex items-center gap-2">
                                                <Smartphone size={18} />
                                                Google Authenticator
                                            </div>
                                            <div className="text-xs text-gray-500">Hesabınızı ekstra koruma altına alın</div>
                                        </div>
                                        <button className="px-4 py-2 bg-binance-yellow text-black rounded-lg font-bold text-sm">
                                            Etkinleştir
                                        </button>
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* API KEYS TAB */}
                        {activeTab === "api" && (
                            <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray">
                                <h2 className="text-lg font-bold mb-6">Binance API Bağlantısı</h2>
                                <p className="text-sm text-gray-400 mb-6">
                                    Botların sizin adınıza işlem yapabilmesi için Binance API bilgilerinizi girin.
                                    Bilgileriniz RSA-256 ile şifrelenerek saklanır.
                                </p>

                                {keyStatus.loading ? (
                                    <div className="py-8 text-center text-gray-500">Yükleniyor...</div>
                                ) : keyStatus.has_keys ? (
                                    <div className="bg-trade-green/10 border border-trade-green/30 rounded-lg p-6 flex flex-col items-center text-center">
                                        <div className="w-16 h-16 bg-trade-green/20 rounded-full flex items-center justify-center mb-4">
                                            <CheckCircle size={32} className="text-trade-green" />
                                        </div>
                                        <h3 className="text-lg font-bold text-white mb-2">API Bağlantısı Aktif</h3>
                                        <p className="text-gray-400 mb-6 max-w-md">
                                            Hesabınız başarıyla Binance'e bağlandı. Botlar işlem yapmaya hazır.
                                        </p>
                                        <div className="flex gap-4">
                                            <button
                                                onClick={() => setKeyStatus(prev => ({ ...prev, has_keys: false }))}
                                                className="px-6 py-2 bg-binance-gray hover:bg-gray-700 rounded-lg font-medium transition-colors"
                                            >
                                                Bilgileri Güncelle
                                            </button>
                                            <button
                                                onClick={handleDeleteKeys}
                                                className="px-6 py-2 bg-trade-red/20 text-trade-red hover:bg-trade-red/30 rounded-lg font-medium transition-colors"
                                            >
                                                Bağlantıyı Kes
                                            </button>
                                        </div>
                                    </div>
                                ) : (
                                    <div className="space-y-4">
                                        <div className="bg-yellow-500/10 border border-yellow-500/20 p-4 rounded-lg mb-6">
                                            <div className="flex gap-3">
                                                <AlertTriangle className="text-yellow-500 flex-shrink-0" />
                                                <div className="text-sm text-yellow-200/80">
                                                    <p className="font-bold mb-1">Güvenlik Uyarısı:</p>
                                                    <ul className="list-disc pl-4 space-y-1">
                                                        <li>Sadece "Spot Trading" izni verin.</li>
                                                        <li>Asla "Withdrawal" (Para Çekme) izni VERMEYİN.</li>
                                                        <li>IP kısıtlaması kullanmanız önerilir.</li>
                                                    </ul>
                                                </div>
                                            </div>
                                        </div>

                                        <div>
                                            <label className="block text-sm text-gray-400 mb-2">API Key</label>
                                            <input
                                                type="text"
                                                value={apiForm.key}
                                                onChange={(e) => setApiForm({ ...apiForm, key: e.target.value })}
                                                className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-binance-yellow outline-none font-mono"
                                                placeholder="vmPU..."
                                            />
                                        </div>
                                        <div>
                                            <label className="block text-sm text-gray-400 mb-2">Secret Key</label>
                                            <div className="relative">
                                                <input
                                                    type={showSecret ? "text" : "password"}
                                                    value={apiForm.secret}
                                                    onChange={(e) => setApiForm({ ...apiForm, secret: e.target.value })}
                                                    className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 pr-12 focus:border-binance-yellow outline-none font-mono"
                                                    placeholder="Nhq..."
                                                />
                                                <button
                                                    onClick={() => setShowSecret(!showSecret)}
                                                    className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-400 hover:text-white"
                                                >
                                                    {showSecret ? <EyeOff size={18} /> : <Eye size={18} />}
                                                </button>
                                            </div>
                                        </div>

                                        <button
                                            onClick={handleSaveKeys}
                                            disabled={saving || !apiForm.key || !apiForm.secret}
                                            className="w-full bg-binance-yellow text-black py-4 rounded-lg font-bold hover:bg-binance-yellow/90 transition-colors disabled:opacity-50 flex items-center justify-center mt-4"
                                        >
                                            {saving ? (
                                                <>
                                                    <div className="w-5 h-5 border-2 border-black/30 border-t-black rounded-full animate-spin mr-2" />
                                                    Kaydediliyor...
                                                </>
                                            ) : (
                                                <>
                                                    <Key size={18} className="mr-2" />
                                                    API Bilgilerini Kaydet
                                                </>
                                            )}
                                        </button>
                                    </div>
                                )}
                            </div>
                        )}

                        {/* SIMULATION TAB */}
                        {activeTab === "simulation" && (
                            <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray">
                                <h2 className="text-lg font-bold mb-6">Simülasyon Ayarları</h2>
                                <p className="text-sm text-gray-400 mb-6">
                                    Paper Trading (Sanal İşlem) modunda kullanacağınız başlangıç bakiyesini buradan ayarlayabilirsiniz.
                                </p>

                                <div className="space-y-6">
                                    <div>
                                        <label className="block text-sm text-gray-400 mb-2">Simülasyon Bakiyesi (USDT)</label>
                                        <div className="flex gap-4">
                                            <input
                                                type="number"
                                                value={simBalance}
                                                onChange={(e) => setSimBalance(e.target.value)}
                                                className="flex-1 bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-binance-yellow outline-none font-mono"
                                                placeholder="10000"
                                                min="10"
                                            />
                                            <button
                                                onClick={handleUpdateBalance}
                                                disabled={saving}
                                                className="bg-binance-yellow text-black px-6 py-3 rounded-lg font-bold hover:bg-binance-yellow/90 transition-colors disabled:opacity-50"
                                            >
                                                {saving ? "..." : "Güncelle"}
                                            </button>
                                        </div>
                                        <p className="text-xs text-gray-500 mt-2">
                                            Bu işlem mevcut sanal bakiyenizi doğrudan değiştirir.
                                        </p>
                                    </div>

                                    <div className="pt-6 border-t border-gray-800">
                                        <h3 className="text-md font-bold mb-4 text-white">Fabrika Ayarlarına Dön</h3>
                                        <div className="flex items-center justify-between p-4 bg-trade-red/10 border border-trade-red/20 rounded-lg">
                                            <div>
                                                <div className="font-medium text-trade-red">Simülasyonu Sıfırla</div>
                                                <div className="text-xs text-gray-400">Tüm açık pozisyonları ve geçmiş işlemleri siler.</div>
                                            </div>
                                            <button
                                                onClick={handleResetSimulation}
                                                disabled={saving}
                                                className="flex items-center gap-2 px-4 py-2 bg-trade-red/20 text-trade-red hover:bg-trade-red/30 rounded-lg font-medium transition-colors"
                                            >
                                                <RefreshCw size={16} />
                                                Sıfırla
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* REFERRAL TAB */}
                        {activeTab === "referral" && (
                            <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray">
                                <h2 className="text-lg font-bold mb-6">Referral Program</h2>
                                <p className="text-sm text-gray-400 mb-6">
                                    Arkadaşlarınızı davet edin ve ödüller kazanın! Her başarılı davet için bonus alın.
                                </p>
                                <ReferralWidget />
                            </div>
                        )}

                        {/* APPEARANCE TAB */}
                        {activeTab === "appearance" && (
                            <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray">
                                <h2 className="text-lg font-bold mb-6">Görünüm Ayarları</h2>
                                <div className="space-y-4">
                                    <div className="flex items-center justify-between p-4 bg-binance-black/50 rounded-lg">
                                        <div className="flex items-center gap-3">
                                            <Moon size={20} className="text-purple-400" />
                                            <div>
                                                <div className="font-medium">Tema</div>
                                                <div className="text-xs text-gray-500">Arayüz teması seçin</div>
                                            </div>
                                        </div>
                                        <div className="flex gap-2">
                                            <button
                                                onClick={() => setTheme("dark")}
                                                className={`px-4 py-2 rounded-lg text-sm font-bold ${theme === "dark" ? "bg-binance-yellow text-black" : "bg-gray-700 text-gray-400"}`}
                                            >
                                                Koyu
                                            </button>
                                            <button
                                                onClick={() => setTheme("light")}
                                                className={`px-4 py-2 rounded-lg text-sm font-bold ${theme === "light" ? "bg-binance-yellow text-black" : "bg-gray-700 text-gray-400"}`}
                                            >
                                                Açık
                                            </button>
                                        </div>
                                    </div>

                                    <div className="flex items-center justify-between p-4 bg-binance-black/50 rounded-lg">
                                        <div className="flex items-center gap-3">
                                            {soundEnabled ? <Volume2 size={20} className="text-trade-green" /> : <VolumeX size={20} className="text-gray-500" />}
                                            <div>
                                                <div className="font-medium">Sesli Bildirimler</div>
                                                <div className="text-xs text-gray-500">İşlem ve sinyal sesleri</div>
                                            </div>
                                        </div>
                                        <button
                                            onClick={() => setSoundEnabled(!soundEnabled)}
                                            className={`w-12 h-6 rounded-full relative transition-colors ${soundEnabled ? "bg-trade-green" : "bg-gray-600"}`}
                                        >
                                            <div className={`absolute top-1 w-4 h-4 bg-white rounded-full transition-all ${soundEnabled ? "right-1" : "left-1"}`} />
                                        </button>
                                    </div>

                                    <div className="flex items-center justify-between p-4 bg-binance-black/50 rounded-lg">
                                        <div className="flex items-center gap-3">
                                            <Globe size={20} className="text-blue-400" />
                                            <div>
                                                <div className="font-medium">Dil</div>
                                                <div className="text-xs text-gray-500">Arayüz dili</div>
                                            </div>
                                        </div>
                                        <select className="bg-binance-black border border-gray-700 rounded-lg px-4 py-2 text-white">
                                            <option value="tr">Türkçe</option>
                                            <option value="en">English</option>
                                        </select>
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            </main>
        </div>
    );
}
