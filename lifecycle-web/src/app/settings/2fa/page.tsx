"use client";

import { useState, useCallback, useEffect } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { useRouter } from "next/navigation";
import { Shield, Smartphone, Key, Copy, Check, AlertCircle, Loader2, ChevronLeft } from "lucide-react";

export default function TwoFactorAuthPage() {
    const { user, token, isAuthenticated } = useAuth();
    const router = useRouter();
    const { sendCommand, connected } = useBackendWebSocket();

    const [loading, setLoading] = useState(false);
    const [status, setStatus] = useState<any>(null);
    const [qrCode, setQrCode] = useState("");
    const [secret, setSecret] = useState("");
    const [backupCodes, setBackupCodes] = useState<string[]>([]);
    const [verificationCode, setVerificationCode] = useState("");
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");
    const [copied, setCopied] = useState(false);

    const fetchStatus = useCallback(async () => {
        if (!connected) return;
        try {
            const result = await sendCommand("GET_2FA_STATUS", {});
            if (result.success) {
                setStatus(result.data);
            }
        } catch (err) {
            // Hata durumunda sessizce devam et
        }
    }, [sendCommand, connected]);

    useEffect(() => {
        fetchStatus();
    }, [fetchStatus]);

    const handleEnable = async () => {
        if (!connected) return;
        setLoading(true);
        setError("");
        try {
            const result = await sendCommand("ENABLE_2FA", {});
            if (result.success) {
                setSecret(result.data.secret);
                setQrCode(result.data.qr_uri);
                setBackupCodes(result.data.backup_codes || []);
            } else {
                throw new Error(result.error || "2FA etkinleştirilemedi");
            }
        } catch (err: any) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    const handleVerify = async () => {
        if (!verificationCode || verificationCode.length !== 6) {
            setError("Lütfen geçerli bir 6 haneli kod girin");
            return;
        }

        if (!connected) return;
        setLoading(true);
        setError("");
        try {
            const result = await sendCommand("VERIFY_2FA", {
                code: verificationCode,
                secret: secret
            });

            if (result.success) {
                setSuccess("2FA başarıyla etkinleştirildi!");
                setTimeout(() => {
                    fetchStatus();
                    setQrCode("");
                    setSecret("");
                    setVerificationCode("");
                }, 2000);
            } else {
                throw new Error(result.error || "Geçersiz doğrulama kodu");
            }
        } catch (err: any) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    const handleDisable = async () => {
        if (!confirm("2FA'yı kapatmak istediğinize emin misiniz? Bu, hesabınızın güvenliğini azaltacaktır.")) {
            return;
        }

        if (!connected) return;
        setLoading(true);
        setError("");
        try {
            const result = await sendCommand("DISABLE_2FA", {});

            if (result.success) {
                setSuccess("2FA başarıyla kapatıldı");
                setTimeout(() => {
                    fetchStatus();
                }, 2000);
            } else {
                throw new Error(result.error || "2FA kapatılamadı");
            }
        } catch (err: any) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    const copyToClipboard = (text: string) => {
        navigator.clipboard.writeText(text);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    return (
        <div className="min-h-screen bg-gradient-to-br from-[#0B0E11] via-[#1a1d29] to-[#0B0E11] text-white p-6">
            <div className="max-w-4xl mx-auto">
                {/* Header */}
                <div className="mb-8">
                    <button
                        onClick={() => router.back()}
                        className="text-gray-400 hover:text-white mb-4 flex items-center gap-2"
                    >
                        <ChevronLeft size={20} />
                        Geri
                    </button>
                    <h1 className="text-3xl font-bold flex items-center gap-3">
                        <Shield className="w-8 h-8 text-binance-yellow" />
                        İki Faktörlü Doğrulama
                    </h1>
                    <p className="text-gray-400 mt-2">
                        Hesabınıza ekstra bir güvenlik katmanı ekleyin
                    </p>
                </div>

                {/* Durum Kartı */}
                {status && (
                    <div className={`p-6 rounded-xl mb-6 ${status.enabled ? 'bg-green-500/10 border border-green-500/30' : 'bg-yellow-500/10 border border-yellow-500/30'}`}>
                        <div className="flex items-center justify-between">
                            <div>
                                <h3 className="text-xl font-semibold">
                                    {status.enabled ? "2FA Etkin" : "2FA Kapalı"}
                                </h3>
                                <p className="text-gray-400 mt-1">
                                    {status.enabled
                                        ? "Hesabınız iki faktörlü doğrulama ile korunuyor"
                                        : "Hesabınızı güvence altına almak için 2FA'yı etkinleştirin"}
                                </p>
                            </div>
                            <div className={`w-16 h-16 rounded-full flex items-center justify-center ${status.enabled ? 'bg-green-500' : 'bg-yellow-500'}`}>
                                <Shield className="w-8 h-8 text-white" />
                            </div>
                        </div>
                    </div>
                )}

                {/* Hata/Başarı Mesajları */}
                {error && (
                    <div className="bg-red-500/10 border border-red-500/30 p-4 rounded-xl mb-6 flex items-center gap-3">
                        <AlertCircle className="w-5 h-5 text-red-500" />
                        <p className="text-red-500">{error}</p>
                    </div>
                )}

                {success && (
                    <div className="bg-green-500/10 border border-green-500/30 p-4 rounded-xl mb-6 flex items-center gap-3">
                        <Check className="w-5 h-5 text-green-500" />
                        <p className="text-green-500">{success}</p>
                    </div>
                )}

                {/* Ana İçerik */}
                {!status?.enabled && !qrCode && (
                    <div className="bg-[#1a1d29] p-8 rounded-xl border border-gray-800">
                        <div className="text-center mb-6">
                            <Smartphone className="w-16 h-16 text-binance-yellow mx-auto mb-4" />
                            <h2 className="text-2xl font-bold mb-2">2FA'yı Etkinleştir</h2>
                            <p className="text-gray-400">
                                Google Authenticator veya Authy gibi bir doğrulayıcı uygulama kullanın
                            </p>
                        </div>

                        <button
                            onClick={handleEnable}
                            disabled={loading}
                            className="w-full bg-binance-yellow text-black font-semibold py-4 rounded-xl hover:bg-yellow-400 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                        >
                            {loading ? (
                                <>
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                    Hazırlanıyor...
                                </>
                            ) : (
                                <>
                                    <Shield className="w-5 h-5" />
                                    2FA'yı Etkinleştir
                                </>
                            )}
                        </button>
                    </div>
                )}

                {/* QR Kod Kurulumu */}
                {qrCode && (
                    <div className="bg-[#1a1d29] p-8 rounded-xl border border-gray-800">
                        <h2 className="text-2xl font-bold mb-6 text-center">QR Kodunu Tarayın</h2>

                        <div className="bg-white p-6 rounded-xl mb-6 inline-block mx-auto block">
                            <img src={qrCode} alt="QR Kod" className="w-64 h-64" />
                        </div>

                        <div className="mb-6">
                            <label className="block text-sm text-gray-400 mb-2">
                                Veya bu kodu manuel olarak girin:
                            </label>
                            <div className="flex items-center gap-2">
                                <code className="flex-1 bg-[#0B0E11] p-3 rounded-lg font-mono text-sm">
                                    {secret}
                                </code>
                                <button
                                    onClick={() => copyToClipboard(secret)}
                                    className="p-3 bg-gray-800 hover:bg-gray-700 rounded-lg transition-colors"
                                >
                                    {copied ? <Check className="w-5 h-5 text-green-500" /> : <Copy className="w-5 h-5" />}
                                </button>
                            </div>
                        </div>

                        {backupCodes.length > 0 && (
                            <div className="mb-6 p-4 bg-yellow-500/10 border border-yellow-500/30 rounded-xl">
                                <h3 className="font-semibold mb-2 flex items-center gap-2">
                                    <Key className="w-5 h-5 text-yellow-500" />
                                    Yedek Kodlar
                                </h3>
                                <p className="text-sm text-gray-400 mb-3">
                                    Bu kodları güvenli bir yere kaydedin. Cihazınıza erişiminizi kaybederseniz bu kodlarla hesabınıza girebilirsiniz.
                                </p>
                                <div className="grid grid-cols-2 gap-2">
                                    {backupCodes.map((code, idx) => (
                                        <code key={idx} className="bg-[#0B0E11] p-2 rounded text-sm font-mono">
                                            {code}
                                        </code>
                                    ))}
                                </div>
                            </div>
                        )}

                        <div className="mb-6">
                            <label className="block text-sm text-gray-400 mb-2">
                                Doğrulayıcı uygulamanızdaki 6 haneli kodu girin:
                            </label>
                            <input
                                type="text"
                                value={verificationCode}
                                onChange={(e) => setVerificationCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                                placeholder="000000"
                                className="w-full bg-[#0B0E11] border border-gray-800 rounded-lg p-4 text-center text-2xl font-mono tracking-widest focus:outline-none focus:border-binance-yellow"
                                maxLength={6}
                            />
                        </div>

                        <button
                            onClick={handleVerify}
                            disabled={loading || verificationCode.length !== 6}
                            className="w-full bg-binance-yellow text-black font-semibold py-4 rounded-xl hover:bg-yellow-400 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                        >
                            {loading ? (
                                <>
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                    Doğrulanıyor...
                                </>
                            ) : (
                                <>
                                    <Check className="w-5 h-5" />
                                    Doğrula ve Etkinleştir
                                </>
                            )}
                        </button>
                    </div>
                )}

                {/* 2FA'yı Kapat */}
                {status?.enabled && !qrCode && (
                    <div className="bg-[#1a1d29] p-8 rounded-xl border border-gray-800">
                        <h2 className="text-2xl font-bold mb-4">2FA'yı Kapat</h2>
                        <p className="text-gray-400 mb-6">
                            İki faktörlü doğrulamayı kapatmak hesabınızın güvenliğini azaltacaktır.
                            Yalnızca doğrulayıcı uygulamanıza erişiminizi kaybettiyseniz kapatın.
                        </p>
                        <button
                            onClick={handleDisable}
                            disabled={loading}
                            className="w-full bg-red-500 text-white font-semibold py-4 rounded-xl hover:bg-red-600 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                        >
                            {loading ? (
                                <>
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                    Kapatılıyor...
                                </>
                            ) : (
                                "2FA'yı Kapat"
                            )}
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}
