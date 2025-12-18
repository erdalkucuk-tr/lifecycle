"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    User, ChevronLeft, Save, Camera, Shield, Bell, Clock,
    MapPin, Phone, Mail, Calendar, Award, Link2, Copy, CheckCircle
} from "lucide-react";

export default function ProfilePage() {
    const router = useRouter();
    const { user, token, isAuthenticated, isLoading } = useAuth();
    const { sendCommand, connected } = useBackendWebSocket();

    const [saving, setSaving] = useState(false);
    const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
    const [copied, setCopied] = useState(false);

    // Profile Form State
    const [profile, setProfile] = useState({
        full_name: "",
        phone: "",
        country: "Türkiye",
        city: "",
        timezone: "Europe/Istanbul",
        language: "tr"
    });

    // Fetch profile via WebSocket
    const fetchProfile = useCallback(async () => {
        if (!connected) return;
        try {
            const result = await sendCommand("GET_USER_PROFILE", {});
            if (result.success && result.data) {
                setProfile(prev => ({
                    ...prev,
                    full_name: result.data.name || result.data.full_name || "",
                    phone: result.data.phone || "",
                    country: result.data.country || "Türkiye",
                    city: result.data.city || "",
                    timezone: result.data.timezone || "Europe/Istanbul",
                    language: result.data.language || "tr"
                }));
            }
        } catch (e) {
            console.error("Failed to fetch profile:", e);
        }
    }, [sendCommand, connected]);

    // Fetch on connect
    useEffect(() => {
        fetchProfile();
    }, [fetchProfile]);

    // Load user data fallback
    useEffect(() => {
        if (user && !profile.full_name) {
            setProfile(prev => ({
                ...prev,
                full_name: user.name || ""
            }));
        }
    }, [user, profile.full_name]);

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [isAuthenticated, isLoading, router]);

    const handleSave = async () => {
        if (!connected) return;
        setSaving(true);
        setMessage(null);
        try {
            const result = await sendCommand("UPDATE_USER_PROFILE", profile);
            if (result.success) {
                setMessage({ type: "success", text: "Profil başarıyla güncellendi!" });
            } else {
                throw new Error(result.error || "Update failed");
            }
        } catch {
            setMessage({ type: "error", text: "Güncelleme başarısız." });
        } finally {
            setSaving(false);
        }
    };

    const copyReferralCode = () => {
        const code = `REF-${user?.id?.toString().padStart(6, "0") || "000000"}`;
        navigator.clipboard.writeText(`https://lifecycle.tr/register?ref=${code}`);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    if (isLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <User size={48} className="text-binance-yellow animate-pulse" />
            </div>
        );
    }

    const referralCode = `REF-${user?.id?.toString().padStart(6, "0") || "000000"}`;
    const memberSince = user?.created_at ? new Date(user.created_at).toLocaleDateString("tr-TR", { year: "numeric", month: "long", day: "numeric" }) : "Bilinmiyor";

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
                                <User size={24} className="text-binance-yellow" />
                                <div>
                                    <h1 className="text-lg font-bold">Profilim</h1>
                                    <p className="text-xs text-gray-400">Hesap bilgilerinizi yönetin</p>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </header>

            <main className="max-w-4xl mx-auto px-4 py-8">
                {/* Messages */}
                {message && (
                    <div className={`mb-6 p-4 rounded-lg flex items-center ${message.type === "success"
                        ? "bg-trade-green/10 border border-trade-green/30 text-trade-green"
                        : "bg-trade-red/10 border border-trade-red/30 text-trade-red"
                        }`}>
                        <CheckCircle size={18} className="mr-2" />
                        {message.text}
                    </div>
                )}

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    {/* Left Column - Avatar & Quick Info */}
                    <div className="space-y-6">
                        {/* Avatar Card */}
                        <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray text-center">
                            <div className="relative inline-block">
                                <div className="w-28 h-28 bg-gradient-to-br from-binance-yellow to-orange-500 rounded-full flex items-center justify-center text-4xl font-bold text-black">
                                    {(user?.name || user?.email || "U")[0].toUpperCase()}
                                </div>
                                <button className="absolute bottom-0 right-0 p-2 bg-binance-gray rounded-full border-2 border-binance-black hover:bg-gray-700 transition-colors">
                                    <Camera size={16} />
                                </button>
                            </div>
                            <h2 className="text-xl font-bold mt-4">{user?.name || "Kullanıcı"}</h2>
                            <p className="text-gray-400 text-sm">{user?.email}</p>
                            <div className="mt-4 flex justify-center gap-2">
                                <span className={`px-3 py-1 rounded-full text-xs font-bold ${user?.role === "SUPER_ADMIN" ? "bg-purple-500/20 text-purple-400" :
                                    user?.role === "ADMIN" ? "bg-binance-yellow/20 text-binance-yellow" :
                                        "bg-blue-500/20 text-blue-400"
                                    }`}>
                                    {user?.role || "USER"}
                                </span>
                            </div>
                        </div>

                        {/* Quick Stats */}
                        <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray space-y-4">
                            <h3 className="font-bold text-gray-400 text-sm uppercase">Hesap Bilgileri</h3>

                            <div className="flex items-center gap-3 text-sm">
                                <Calendar size={16} className="text-gray-500" />
                                <div>
                                    <div className="text-gray-400">Üyelik Tarihi</div>
                                    <div className="font-medium">{memberSince}</div>
                                </div>
                            </div>

                            <div className="flex items-center gap-3 text-sm">
                                <Shield size={16} className="text-gray-500" />
                                <div>
                                    <div className="text-gray-400">KYC Durumu</div>
                                    <div className="font-medium text-yellow-400">Beklemede</div>
                                </div>
                            </div>

                            <div className="flex items-center gap-3 text-sm">
                                <Award size={16} className="text-gray-500" />
                                <div>
                                    <div className="text-gray-400">Üyelik Planı</div>
                                    <div className="font-medium text-binance-yellow">Premium</div>
                                </div>
                            </div>
                        </div>

                        {/* Referral Code */}
                        <div className="bg-gradient-to-br from-purple-500/20 to-binance-yellow/10 rounded-xl p-6 border border-purple-500/30">
                            <h3 className="font-bold text-white flex items-center gap-2 mb-4">
                                <Link2 size={18} className="text-purple-400" />
                                Referans Kodunuz
                            </h3>
                            <div className="bg-binance-black/50 rounded-lg p-3 flex items-center justify-between">
                                <code className="font-mono text-binance-yellow">{referralCode}</code>
                                <button
                                    onClick={copyReferralCode}
                                    className="p-2 hover:bg-gray-700 rounded-lg transition-colors"
                                >
                                    {copied ? <CheckCircle size={16} className="text-trade-green" /> : <Copy size={16} />}
                                </button>
                            </div>
                            <p className="text-xs text-gray-400 mt-3">
                                Arkadaşlarınızı davet edin, her yeni üyelik için ödül kazanın!
                            </p>
                        </div>
                    </div>

                    {/* Right Column - Edit Form */}
                    <div className="md:col-span-2 space-y-6">
                        {/* Personal Info */}
                        <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray">
                            <h3 className="font-bold text-white mb-6 flex items-center gap-2">
                                <User size={18} className="text-binance-yellow" />
                                Kişisel Bilgiler
                            </h3>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Ad Soyad</label>
                                    <input
                                        type="text"
                                        value={profile.full_name}
                                        onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-binance-yellow outline-none"
                                        placeholder="Adınız Soyadınız"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">E-posta</label>
                                    <input
                                        type="email"
                                        value={user?.email || ""}
                                        disabled
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 text-gray-500 cursor-not-allowed"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Telefon</label>
                                    <div className="relative">
                                        <Phone size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
                                        <input
                                            type="tel"
                                            value={profile.phone}
                                            onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg pl-10 pr-4 py-3 focus:border-binance-yellow outline-none"
                                            placeholder="+90 5XX XXX XX XX"
                                        />
                                    </div>
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Ülke</label>
                                    <select
                                        value={profile.country}
                                        onChange={(e) => setProfile({ ...profile, country: e.target.value })}
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-binance-yellow outline-none"
                                    >
                                        <option>Türkiye</option>
                                        <option>Germany</option>
                                        <option>Netherlands</option>
                                        <option>United Kingdom</option>
                                        <option>United States</option>
                                    </select>
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Şehir</label>
                                    <div className="relative">
                                        <MapPin size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
                                        <input
                                            type="text"
                                            value={profile.city}
                                            onChange={(e) => setProfile({ ...profile, city: e.target.value })}
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg pl-10 pr-4 py-3 focus:border-binance-yellow outline-none"
                                            placeholder="İstanbul"
                                        />
                                    </div>
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Saat Dilimi</label>
                                    <div className="relative">
                                        <Clock size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
                                        <select
                                            value={profile.timezone}
                                            onChange={(e) => setProfile({ ...profile, timezone: e.target.value })}
                                            className="w-full bg-binance-black border border-gray-700 rounded-lg pl-10 pr-4 py-3 focus:border-binance-yellow outline-none"
                                        >
                                            <option value="Europe/Istanbul">İstanbul (UTC+3)</option>
                                            <option value="Europe/Berlin">Berlin (UTC+1)</option>
                                            <option value="Europe/London">Londra (UTC+0)</option>
                                            <option value="America/New_York">New York (UTC-5)</option>
                                        </select>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Notifications */}
                        <div className="bg-binance-gray/30 rounded-xl p-6 border border-binance-gray">
                            <h3 className="font-bold text-white mb-6 flex items-center gap-2">
                                <Bell size={18} className="text-purple-400" />
                                Bildirim Tercihleri
                            </h3>
                            <div className="space-y-4">
                                {[
                                    { key: "email_signals", label: "E-posta Sinyalleri", desc: "Alım/satım sinyalleri e-posta ile gönderilsin" },
                                    { key: "telegram", label: "Telegram Bildirimleri", desc: "Telegram üzerinden bildirim al" },
                                    { key: "push", label: "Push Bildirimleri", desc: "Tarayıcı bildirimleri" }
                                ].map(item => (
                                    <div key={item.key} className="flex items-center justify-between p-4 bg-binance-black/50 rounded-lg">
                                        <div>
                                            <div className="font-medium">{item.label}</div>
                                            <div className="text-xs text-gray-500">{item.desc}</div>
                                        </div>
                                        <button className="w-12 h-6 rounded-full bg-trade-green relative">
                                            <div className="absolute right-1 top-1 w-4 h-4 bg-white rounded-full" />
                                        </button>
                                    </div>
                                ))}
                            </div>
                        </div>

                        {/* Save Button */}
                        <button
                            onClick={handleSave}
                            disabled={saving}
                            className="w-full bg-binance-yellow text-black py-4 rounded-lg font-bold hover:bg-binance-yellow/90 transition-colors disabled:opacity-50 flex items-center justify-center"
                        >
                            <Save size={18} className="mr-2" />
                            {saving ? "Kaydediliyor..." : "Değişiklikleri Kaydet"}
                        </button>
                    </div>
                </div>
            </main>
        </div>
    );
}
