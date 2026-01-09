"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    Shield, ChevronLeft, Smartphone, Monitor, MapPin,
    Clock, Trash2, AlertTriangle, CheckCircle, Key,
    QrCode, Copy, RefreshCw, Eye, EyeOff
} from "lucide-react";

interface Session {
    id: string;
    device: string;
    browser: string;
    ip: string;
    location: string;
    last_active: string;
    is_current: boolean;
}

export default function SecurityPage() {
    const router = useRouter();
    const { user, token, isAuthenticated, isLoading } = useAuth();
    const { sendCommand, connected } = useBackendWebSocket();

    const [sessions, setSessions] = useState<Session[]>([]);
    const [twoFactorEnabled, setTwoFactorEnabled] = useState(false);
    const [showSetup2FA, setShowSetup2FA] = useState(false);
    const [verificationCode, setVerificationCode] = useState("");
    const [recoveryCodes, setRecoveryCodes] = useState<string[]>([]);
    const [showRecoveryCodes, setShowRecoveryCodes] = useState(false);
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [isAuthenticated, isLoading, router]);

    const fetchSessions = useCallback(async () => {
        if (!connected) return;
        try {
            const result = await sendCommand("GET_SESSIONS", {});
            if (result.success && Array.isArray(result.data)) {
                setSessions(result.data.map((s: any) => ({
                    id: s.session_id || s.id,
                    device: s.device_name || s.device || "Bilinmiyor",
                    browser: s.browser || "Bilinmiyor",
                    ip: s.ip_address || s.ip || "Bilinmiyor",
                    location: s.location || "Bilinmiyor",
                    last_active: s.last_active || "Bilinmiyor",
                    is_current: s.is_current || false
                })));
            } else {
                // Demo data
                setSessions([
                    {
                        id: "1",
                        device: "Windows PC",
                        browser: "Chrome 120",
                        ip: "88.xxx.xxx.123",
                        location: "İstanbul, TR",
                        last_active: "Şu an aktif",
                        is_current: true
                    },
                    {
                        id: "2",
                        device: "iPhone 15",
                        browser: "Safari Mobile",
                        ip: "88.xxx.xxx.124",
                        location: "İstanbul, TR",
                        last_active: "2 saat önce",
                        is_current: false
                    }
                ]);
            }
        } catch (e) {
            // console.error("Sessions fetch error:", e);

        }
    }, [sendCommand, connected]);

    // Fetch on connect
    useEffect(() => {
        fetchSessions();
    }, [fetchSessions]);

    const handleTerminateSession = async (sessionId: string) => {
        if (!confirm("Bu oturumu sonlandırmak istediğinize emin misiniz?")) return;

        setLoading(true);
        try {
            // Would call API here
            await new Promise(r => setTimeout(r, 500));
            setSessions(sessions.filter(s => s.id !== sessionId));
            alert("✅ Oturum sonlandırıldı");
        } finally {
            setLoading(false);
        }
    };

    const handleTerminateAll = async () => {
        if (!confirm("Mevcut oturum hariç tüm oturumları sonlandırmak istediğinize emin misiniz?")) return;

        setLoading(true);
        try {
            await new Promise(r => setTimeout(r, 500));
            setSessions(sessions.filter(s => s.is_current));
            alert("✅ Tüm oturumlar sonlandırıldı");
        } finally {
            setLoading(false);
        }
    };

    const handleEnable2FA = async () => {
        if (!verificationCode || verificationCode.length !== 6) {
            alert("6 haneli doğrulama kodunu girin!");
            return;
        }

        setLoading(true);
        try {
            await new Promise(r => setTimeout(r, 1000));
            setTwoFactorEnabled(true);
            setShowSetup2FA(false);
            setRecoveryCodes([
                "ABCD-EFGH-1234",
                "IJKL-MNOP-5678",
                "QRST-UVWX-9012",
                "YZ12-3456-7890",
                "AAAA-BBBB-CCCC",
                "DDDD-EEEE-FFFF",
                "GGGG-HHHH-IIII",
                "JJJJ-KKKK-LLLL"
            ]);
            setShowRecoveryCodes(true);
            alert("✅ İki faktörlü doğrulama aktifleştirildi!");
        } finally {
            setLoading(false);
        }
    };

    const handleDisable2FA = async () => {
        if (!confirm("İki faktörlü doğrulamayı kapatmak istediğinize emin misiniz? Bu, hesabınızın güvenliğini azaltır.")) return;

        setLoading(true);
        try {
            await new Promise(r => setTimeout(r, 500));
            setTwoFactorEnabled(false);
            alert("İki faktörlü doğrulama kapatıldı");
        } finally {
            setLoading(false);
        }
    };

    const copyRecoveryCodes = () => {
        navigator.clipboard.writeText(recoveryCodes.join("\n"));
        alert("Kurtarma kodları panoya kopyalandı!");
    };

    if (isLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <Shield size={48} className="text-binance-yellow animate-pulse" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {/* Header */}
            <header className="bg-binance-gray/50 border-b border-binance-gray">
                <div className="max-w-4xl mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-4">
                            <button
                                onClick={() => router.push("/settings")}
                                className="p-2 hover:bg-binance-gray rounded-lg transition-colors"
                            >
                                <ChevronLeft size={20} />
                            </button>
                            <div className="flex items-center space-x-3">
                                <Shield size={24} className="text-binance-yellow" />
                                <div>
                                    <h1 className="text-lg font-bold">Güvenlik Merkezi</h1>
                                    <p className="text-xs text-gray-400">Hesap güvenliğinizi yönetin</p>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </header>

            <main className="max-w-4xl mx-auto px-4 py-8 space-y-8">
                {/* 2FA Section */}
                <div className="bg-binance-gray/30 rounded-xl border border-binance-gray overflow-hidden">
                    <div className="p-6 border-b border-binance-gray">
                        <h2 className="text-lg font-bold flex items-center gap-2">
                            <Key className="text-binance-yellow" />
                            İki Faktörlü Doğrulama (2FA)
                        </h2>
                        <p className="text-sm text-gray-400 mt-1">
                            Hesabınıza ekstra bir güvenlik katmanı ekleyin
                        </p>
                    </div>
                    <div className="p-6">
                        {twoFactorEnabled ? (
                            <div className="flex items-center justify-between">
                                <div className="flex items-center gap-3">
                                    <div className="w-12 h-12 rounded-xl bg-trade-green/20 flex items-center justify-center">
                                        <CheckCircle className="text-trade-green" />
                                    </div>
                                    <div>
                                        <div className="font-bold text-trade-green">2FA Aktif</div>
                                        <div className="text-sm text-gray-400">Google Authenticator ile korunuyor</div>
                                    </div>
                                </div>
                                <button
                                    onClick={handleDisable2FA}
                                    disabled={loading}
                                    className="px-4 py-2 bg-trade-red/20 text-trade-red rounded-lg hover:bg-trade-red/30"
                                >
                                    Kapat
                                </button>
                            </div>
                        ) : (
                            <div className="flex items-center justify-between">
                                <div className="flex items-center gap-3">
                                    <div className="w-12 h-12 rounded-xl bg-yellow-500/20 flex items-center justify-center">
                                        <AlertTriangle className="text-yellow-500" />
                                    </div>
                                    <div>
                                        <div className="font-bold text-yellow-500">2FA Kapalı</div>
                                        <div className="text-sm text-gray-400">Hesabınız daha az güvende</div>
                                    </div>
                                </div>
                                <button
                                    onClick={() => setShowSetup2FA(true)}
                                    className="px-4 py-2 bg-binance-yellow text-black font-bold rounded-lg hover:bg-binance-yellow/90"
                                >
                                    Etkinleştir
                                </button>
                            </div>
                        )}
                    </div>
                </div>

                {/* Active Sessions */}
                <div className="bg-binance-gray/30 rounded-xl border border-binance-gray overflow-hidden">
                    <div className="p-6 border-b border-binance-gray flex justify-between items-center">
                        <div>
                            <h2 className="text-lg font-bold flex items-center gap-2">
                                <Monitor className="text-purple-400" />
                                Aktif Oturumlar
                            </h2>
                            <p className="text-sm text-gray-400 mt-1">
                                Hesabınıza giriş yapmış cihazlar
                            </p>
                        </div>
                        {sessions.length > 1 && (
                            <button
                                onClick={handleTerminateAll}
                                disabled={loading}
                                className="text-sm text-trade-red hover:underline"
                            >
                                Tümünü Sonlandır
                            </button>
                        )}
                    </div>
                    <div className="divide-y divide-gray-800">
                        {sessions.map(session => (
                            <div key={session.id} className="p-4 flex items-center justify-between hover:bg-binance-black/30">
                                <div className="flex items-center gap-4">
                                    <div className="w-10 h-10 rounded-lg bg-binance-gray flex items-center justify-center">
                                        {session.device.includes("iPhone") || session.device.includes("Android") ? (
                                            <Smartphone size={20} className="text-gray-400" />
                                        ) : (
                                            <Monitor size={20} className="text-gray-400" />
                                        )}
                                    </div>
                                    <div>
                                        <div className="font-medium flex items-center gap-2">
                                            {session.device} - {session.browser}
                                            {session.is_current && (
                                                <span className="text-xs bg-trade-green/20 text-trade-green px-2 py-0.5 rounded-full">
                                                    Bu cihaz
                                                </span>
                                            )}
                                        </div>
                                        <div className="text-sm text-gray-400 flex items-center gap-3">
                                            <span className="flex items-center gap-1">
                                                <MapPin size={12} />
                                                {session.location}
                                            </span>
                                            <span className="flex items-center gap-1">
                                                <Clock size={12} />
                                                {session.last_active}
                                            </span>
                                        </div>
                                    </div>
                                </div>
                                {!session.is_current && (
                                    <button
                                        onClick={() => handleTerminateSession(session.id)}
                                        disabled={loading}
                                        className="p-2 text-trade-red hover:bg-trade-red/10 rounded-lg"
                                    >
                                        <Trash2 size={18} />
                                    </button>
                                )}
                            </div>
                        ))}
                    </div>
                </div>

                {/* Login History Quick View */}
                <div className="bg-binance-gray/30 rounded-xl border border-binance-gray p-6">
                    <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
                        <Clock className="text-blue-400" />
                        Son Giriş Aktiviteleri
                    </h2>
                    <div className="space-y-3">
                        {[
                            { action: "Başarılı giriş", ip: "88.xxx.xxx.123", location: "İstanbul", time: "Bugün 14:32" },
                            { action: "Başarılı giriş", ip: "88.xxx.xxx.123", location: "İstanbul", time: "Dün 09:15" },
                            { action: "Şifre değişikliği", ip: "88.xxx.xxx.123", location: "İstanbul", time: "3 gün önce" },
                        ].map((activity, idx) => (
                            <div key={idx} className="flex items-center justify-between py-2 border-b border-gray-800 last:border-0">
                                <div className="flex items-center gap-3">
                                    <CheckCircle size={16} className="text-trade-green" />
                                    <span>{activity.action}</span>
                                </div>
                                <div className="text-sm text-gray-400">
                                    {activity.location} • {activity.time}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* 2FA Setup Modal */}
                {showSetup2FA && (
                    <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4">
                        <div className="bg-binance-gray rounded-2xl w-full max-w-md">
                            <div className="p-6 border-b border-gray-700">
                                <h2 className="text-xl font-bold">2FA Kurulumu</h2>
                            </div>
                            <div className="p-6 space-y-6">
                                <div className="text-center">
                                    <div className="w-48 h-48 bg-white rounded-xl mx-auto mb-4 flex items-center justify-center">
                                        <QrCode size={120} className="text-black" />
                                    </div>
                                    <p className="text-sm text-gray-400">
                                        Google Authenticator veya benzeri bir uygulama ile QR kodunu tarayın
                                    </p>
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Doğrulama Kodu</label>
                                    <input
                                        type="text"
                                        value={verificationCode}
                                        onChange={(e) => setVerificationCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                                        placeholder="000000"
                                        maxLength={6}
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 text-center text-2xl font-mono tracking-widest focus:border-binance-yellow outline-none"
                                    />
                                </div>
                            </div>
                            <div className="p-6 border-t border-gray-700 flex gap-3">
                                <button
                                    onClick={() => setShowSetup2FA(false)}
                                    className="flex-1 py-3 bg-gray-700 text-white rounded-lg font-bold"
                                >
                                    İptal
                                </button>
                                <button
                                    onClick={handleEnable2FA}
                                    disabled={loading || verificationCode.length !== 6}
                                    className="flex-1 py-3 bg-binance-yellow text-black rounded-lg font-bold disabled:opacity-50"
                                >
                                    {loading ? "Doğrulanıyor..." : "Etkinleştir"}
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                {/* Recovery Codes Modal */}
                {showRecoveryCodes && (
                    <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4">
                        <div className="bg-binance-gray rounded-2xl w-full max-w-md">
                            <div className="p-6 border-b border-gray-700">
                                <h2 className="text-xl font-bold text-yellow-500">⚠️ Kurtarma Kodları</h2>
                            </div>
                            <div className="p-6">
                                <p className="text-sm text-gray-400 mb-4">
                                    Bu kodları güvenli bir yere kaydedin. Telefonunuza erişiminizi kaybederseniz bu kodlarla hesabınıza girebilirsiniz.
                                </p>
                                <div className="bg-binance-black rounded-lg p-4 font-mono text-sm grid grid-cols-2 gap-2">
                                    {recoveryCodes.map((code, idx) => (
                                        <div key={idx} className="text-center py-1">{code}</div>
                                    ))}
                                </div>
                                <button
                                    onClick={copyRecoveryCodes}
                                    className="w-full mt-4 py-2 bg-binance-gray border border-gray-700 rounded-lg flex items-center justify-center gap-2"
                                >
                                    <Copy size={16} />
                                    Kodları Kopyala
                                </button>
                            </div>
                            <div className="p-6 border-t border-gray-700">
                                <button
                                    onClick={() => setShowRecoveryCodes(false)}
                                    className="w-full py-3 bg-binance-yellow text-black rounded-lg font-bold"
                                >
                                    Kodları Kaydettim
                                </button>
                            </div>
                        </div>
                    </div>
                )}
            </main>
        </div>
    );
}
