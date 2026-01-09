"use client";

import { useState, useEffect } from "react";
import { Key, Save, AlertTriangle, CheckCircle, RefreshCw, Trash2, Eye, EyeOff } from "lucide-react";
import { useAuth } from "@/providers/AuthProvider";
import { API_BASE_URL } from "@/utils/endpoints";

export default function ApiSettings() {
    const { token } = useAuth();
    const [loading, setLoading] = useState(false);
    const [hasKeys, setHasKeys] = useState(false);
    // eslint-disable-next-line @typescript-eslint/no-unused-vars
    const [statusLoading, setStatusLoading] = useState(true);
    const [showSecret, setShowSecret] = useState(false);
    const [message, setMessage] = useState<{ type: "success" | "error", text: string } | null>(null);

    const [formData, setFormData] = useState({
        api_key: "",
        api_secret: ""
    });

    // Check status
    const checkStatus = async () => {
        if (!token) return;
        try {
            const res = await fetch(`${API_BASE_URL}/api/v1/keys/status`, {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setHasKeys(data.has_keys);
            }
        } catch (error) {
            // console.error(error);

        } finally {
            setStatusLoading(false);
        }
    };

    useEffect(() => {
        checkStatus();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [token]);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setMessage(null);
        setLoading(true);

        try {
            const res = await fetch(`${API_BASE_URL}/api/v1/keys`, {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify(formData)
            });

            if (!res.ok) throw new Error("Anahtarlar kaydedilemedi");

            setMessage({ type: "success", text: "API Anahtarları başarıyla şifrelendi ve kaydedildi!" });
            setFormData({ api_key: "", api_secret: "" });
            setHasKeys(true);
        } catch (error) {
            setMessage({ type: "error", text: "Kaydetme başarısız. Lütfen tekrar deneyin." });
        } finally {
            setLoading(false);
        }
    };

    const handleDelete = async () => {
        if (!confirm("API Anahtarlarını silmek istediğine emin misin? Bot duracaktır.")) return;
        setLoading(true);
        try {
            await fetch(`${API_BASE_URL}/api/v1/keys`, {
                method: "DELETE",
                headers: { "Authorization": `Bearer ${token}` }
            });
            setHasKeys(false);
            setMessage({ type: "success", text: "Anahtarlar silindi." });
        } catch {
            setMessage({ type: "error", text: "Silme başarısız." });
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="bg-binance-gray p-6 rounded-xl border border-gray-800 max-w-2xl">
            <h3 className="text-xl font-bold text-white mb-2 flex items-center gap-2">
                <Key className="text-binance-yellow" />
                Borsa Bağlantısı (Binance)
            </h3>
            <p className="text-gray-500 text-sm mb-6">
                Botun işlem yapabilmesi için Binance Spot & Futures yetkili API anahtarları gereklidir.
                Bu anahtarlar veritabanında <strong>AES-256</strong> ile şifrelenerek saklanır.
            </p>

            {/* Status Indicator */}
            <div className={`p-4 mb-6 rounded-lg flex items-center justify-between ${hasKeys ? "bg-trade-green/10 border-trade-green/20" : "bg-gray-800/50 border-gray-700"}`}>
                <div className="flex items-center gap-3">
                    <div className={`w-3 h-3 rounded-full ${hasKeys ? "bg-trade-green animate-pulse" : "bg-gray-500"}`} />
                    <div>
                        <div className={`text-sm font-bold ${hasKeys ? "text-trade-green" : "text-gray-400"}`}>
                            {hasKeys ? "Bağlantı Aktif" : "Bağlantı Yok"}
                        </div>
                        {hasKeys && <div className="text-xs text-gray-500">Anahtarlar yüklü ve şifreli.</div>}
                    </div>
                </div>
                {hasKeys && (
                    <button onClick={handleDelete} className="p-2 hover:bg-red-500/10 text-red-400 rounded-lg transition-colors" title="Anahtarları Sil">
                        <Trash2 size={18} />
                    </button>
                )}
            </div>

            {message && (
                <div className={`p-4 mb-6 rounded-lg flex items-center gap-3 ${message.type === "success" ? "bg-trade-green/10 text-trade-green" : "bg-red-500/10 text-red-500"}`}>
                    {message.type === "success" ? <CheckCircle size={18} /> : <AlertTriangle size={18} />}
                    <span className="text-sm font-bold">{message.text}</span>
                </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-6">
                <div className="space-y-2">
                    <label className="text-sm text-gray-400 font-medium ml-1">API Key</label>
                    <input
                        type="text"
                        value={formData.api_key}
                        onChange={(e) => setFormData({ ...formData, api_key: e.target.value })}
                        placeholder={hasKeys ? "••••••••••••••••••••••••" : "Binance API Key"}
                        className="w-full bg-binance-black border border-gray-700 rounded-lg py-3 px-4 text-white focus:border-binance-yellow outline-none font-mono text-sm"
                        required={!hasKeys}
                    />
                </div>

                <div className="space-y-2">
                    <label className="text-sm text-gray-400 font-medium ml-1">API Secret</label>
                    <div className="relative">
                        <input
                            type={showSecret ? "text" : "password"}
                            value={formData.api_secret}
                            onChange={(e) => setFormData({ ...formData, api_secret: e.target.value })}
                            placeholder={hasKeys ? "••••••••••••••••••••••••" : "Binance Secret Key"}
                            className="w-full bg-binance-black border border-gray-700 rounded-lg py-3 px-4 text-white focus:border-binance-yellow outline-none font-mono text-sm pr-10"
                            required={!hasKeys}
                        />
                        <button
                            type="button"
                            onClick={() => setShowSecret(!showSecret)}
                            className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-white"
                        >
                            {showSecret ? <EyeOff size={16} /> : <Eye size={16} />}
                        </button>
                    </div>
                </div>

                <div className="flex justify-end pt-4">
                    <button
                        type="submit"
                        disabled={loading || (!formData.api_key && hasKeys)}
                        className={`flex items-center gap-2 px-6 py-3 rounded-lg font-bold text-binance-black transition-all ${loading ? "bg-gray-600 cursor-not-allowed" : "bg-binance-yellow hover:bg-binance-yellow/90 shadow-lg"}`}
                    >
                        {loading ? <RefreshCw className="animate-spin" size={20} /> : <Save size={20} />}
                        {hasKeys ? "Anahtarları Güncelle" : "Bağlantıyı Kur"}
                    </button>
                </div>
            </form>
        </div>
    );
}
