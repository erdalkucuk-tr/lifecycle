"use client";

import { useState, useEffect } from "react";
import { User, Lock, Mail, Save, AlertTriangle, CheckCircle, RefreshCw } from "lucide-react";
import { useAuth } from "@/providers/AuthProvider";
import { API_BASE_URL } from "@/utils/endpoints";

interface UserProfile {
    id: number;
    email: string;
    name: string | null;
    role: string;
}

export default function ProfileSettings() {
    const { token, logout, user } = useAuth();
    const [loading, setLoading] = useState(false);
    const [message, setMessage] = useState<{ type: "success" | "error", text: string } | null>(null);

    // Form state
    const [formData, setFormData] = useState({
        name: "",
        email: "",
        currentPassword: "",
        newPassword: "",
        confirmPassword: ""
    });

    // Load initial data from auth context
    useEffect(() => {
        if (user) {
            setFormData(prev => ({
                ...prev,
                name: user.name || "",
                email: user.email || ""
            }));
        }
    }, [user]);

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        setFormData({ ...formData, [e.target.name]: e.target.value });
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setMessage(null);
        setLoading(true);

        // Validation
        if (formData.newPassword && formData.newPassword !== formData.confirmPassword) {
            setMessage({ type: "error", text: "Yeni şifreler eşleşmiyor!" });
            setLoading(false);
            return;
        }

        if ((formData.email || formData.newPassword) && !formData.currentPassword) {
            setMessage({ type: "error", text: "Email veya şifre değişikliği için mevcut şifre gereklidir." });
            setLoading(false);
            return;
        }

        try {
            const payload: any = {};
            if (formData.name) payload.name = formData.name;
            if (formData.email) payload.email = formData.email;
            if (formData.newPassword) payload.new_password = formData.newPassword;
            if (formData.currentPassword) payload.current_password = formData.currentPassword;

            const response = await fetch(`${API_BASE_URL}/api/v1/auth/update/me`, {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify(payload)
            });

            if (!response.ok) {
                let errorData;
                try {
                    errorData = await response.json();
                } catch {
                    errorData = {};
                }
                throw new Error(errorData.detail || "Güncelleme başarısız");
            }

            setMessage({ type: "success", text: "Profil başarıyla güncellendi!" });

            // Clear passwords
            setFormData(prev => ({
                ...prev,
                currentPassword: "",
                newPassword: "",
                confirmPassword: ""
            }));

        } catch (error: any) {
            setMessage({ type: "error", text: error.message });
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="bg-binance-gray p-6 rounded-xl border border-gray-800 max-w-2xl">
            <h3 className="text-xl font-bold text-white mb-6 flex items-center gap-2">
                <User className="text-binance-yellow" />
                Hesap Ayarları
            </h3>

            {message && (
                <div className={`p-4 mb-6 rounded-lg flex items-center gap-3 ${message.type === "success" ? "bg-trade-green/10 text-trade-green border border-trade-green/20" : "bg-trade-red/10 text-trade-red border border-trade-red/20"
                    }`}>
                    {message.type === "success" ? <CheckCircle size={20} /> : <AlertTriangle size={20} />}
                    {message.text}
                </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-6">
                {/* İsim */}
                <div className="space-y-2">
                    <label className="text-sm text-gray-400 font-medium ml-1">İsim Soyisim</label>
                    <div className="relative">
                        <User className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={18} />
                        <input
                            type="text"
                            name="name"
                            value={formData.name}
                            onChange={handleChange}
                            placeholder="Adınız"
                            className="w-full bg-binance-black border border-gray-700 rounded-lg py-3 pl-10 pr-4 text-white focus:border-binance-yellow focus:ring-1 focus:ring-binance-yellow/50 outline-none transition-all"
                        />
                    </div>
                </div>

                {/* Email */}
                <div className="space-y-2">
                    <label className="text-sm text-gray-400 font-medium ml-1">E-Posta Adresi</label>
                    <div className="relative">
                        <Mail className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={18} />
                        <input
                            type="email"
                            name="email"
                            value={formData.email}
                            onChange={handleChange}
                            placeholder="ornek@email.com"
                            className="w-full bg-binance-black border border-gray-700 rounded-lg py-3 pl-10 pr-4 text-white focus:border-binance-yellow focus:ring-1 focus:ring-binance-yellow/50 outline-none transition-all"
                        />
                    </div>
                    <p className="text-xs text-gray-500 ml-1">E-posta değiştirmek için mevcut şifrenizi girmelisiniz.</p>
                </div>

                <div className="border-t border-gray-800 my-6 pt-6">
                    <h4 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                        <Lock className="text-binance-yellow" size={18} />
                        Şifre Değiştir
                    </h4>

                    <div className="grid gap-4">
                        <div className="space-y-2">
                            <label className="text-sm text-gray-400 font-medium ml-1">Mevcut Şifre</label>
                            <input
                                type="password"
                                name="currentPassword"
                                value={formData.currentPassword}
                                onChange={handleChange}
                                placeholder="••••••••"
                                className="w-full bg-binance-black border border-gray-700 rounded-lg py-3 px-4 text-white focus:border-binance-yellow focus:ring-1 focus:ring-binance-yellow/50 outline-none transition-all"
                            />
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            <div className="space-y-2">
                                <label className="text-sm text-gray-400 font-medium ml-1">Yeni Şifre</label>
                                <input
                                    type="password"
                                    name="newPassword"
                                    value={formData.newPassword}
                                    onChange={handleChange}
                                    placeholder="••••••••"
                                    className="w-full bg-binance-black border border-gray-700 rounded-lg py-3 px-4 text-white focus:border-binance-yellow focus:ring-1 focus:ring-binance-yellow/50 outline-none transition-all"
                                />
                            </div>
                            <div className="space-y-2">
                                <label className="text-sm text-gray-400 font-medium ml-1">Yeni Şifre (Tekrar)</label>
                                <input
                                    type="password"
                                    name="confirmPassword"
                                    value={formData.confirmPassword}
                                    onChange={handleChange}
                                    placeholder="••••••••"
                                    className="w-full bg-binance-black border border-gray-700 rounded-lg py-3 px-4 text-white focus:border-binance-yellow focus:ring-1 focus:ring-binance-yellow/50 outline-none transition-all"
                                />
                            </div>
                        </div>
                    </div>
                </div>

                <div className="flex justify-end pt-4">
                    <button
                        type="submit"
                        disabled={loading}
                        className={`flex items-center gap-2 px-6 py-3 rounded-lg font-bold text-binance-black transition-all ${loading ? "bg-gray-600 cursor-not-allowed" : "bg-binance-yellow hover:bg-binance-yellow/90 shadow-lg shadow-binance-yellow/20"
                            }`}
                    >
                        {loading ? <RefreshCw className="animate-spin" size={20} /> : <Save size={20} />}
                        {loading ? "Kaydediliyor..." : "Değişiklikleri Kaydet"}
                    </button>
                </div>
            </form>
        </div>
    );
}
