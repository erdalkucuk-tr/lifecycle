"use client";

import { useState, Suspense, useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useStore } from "@/store/useStore";
import { useAuth } from "@/providers/AuthProvider";
import { Zap, ArrowLeft, Check, CreditCard, Shield, Loader2 } from "lucide-react";
import { ENDPOINTS } from "@/utils/endpoints";

const PLANS = [
    {
        id: "free",
        name: "Başlangıç",
        price: 0,
        period: "Ücretsiz",
        features: ["Günde 5 sinyal", "1 trading pair", "Temel analiz"]
    },
    {
        id: "pro",
        name: "Pro Trader",
        price: 99,
        period: "/ay",
        popular: true,
        features: ["Sınırsız sinyal", "50 trading pair", "Grid & DCA Botları", "AI analiz", "Telegram bildirimleri"]
    },
    {
        id: "enterprise",
        name: "Kurumsal",
        price: 499,
        period: "/ay",
        features: ["Tüm Pro özellikleri", "Sınırsız pair", "Copy Trading", "DeFi", "API erişimi", "White-label"]
    }
];

function RegisterContent() {
    const router = useRouter();
    const { login } = useAuth(); // Needed for auto-login if implemented elsewhere, but mainly we might need auth state here too if we want to redirect
    // Actually, we need useAuth to check if already logged in
    const { isAuthenticated, isApproved, isLoading } = useAuth();

    // Redirect already authenticated users
    useEffect(() => {
        if (!isLoading && isAuthenticated) {
            if (isApproved) {
                router.push("/dashboard");
            } else {
                router.push("/pending");
            }
        }
    }, [isLoading, isAuthenticated, isApproved, router]);

    const [loading, setLoading] = useState(false);
    const [formData, setFormData] = useState({
        name: "",
        email: "",
        password: "",
        portfolioSize: "10k-50k",
        experience: "intermediate",
        reason: ""
    });

    const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
        setFormData(prev => ({
            ...prev,
            [e.target.name]: e.target.value
        }));
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);

        try {
            // Register user (Pending Approval by default)
            const registerRes = await fetch(ENDPOINTS.AUTH.REGISTER, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    email: formData.email,
                    password: formData.password,
                    name: formData.name,
                    // Additional fields (portfolio/experience) would typically be saved to a profile or metadata
                    // For now, we just register the user identity awaiting approval.
                })
            });

            if (!registerRes.ok) {
                const err = await registerRes.json();
                alert(err.detail || "Başvuru başarısız");
                setLoading(false);
                return;
            }

            // Success - Redirect to pending
            router.push("/pending");

        } catch (error) {
            // console.error("Application error:", error);

            alert("Bir hata oluştu. Lütfen bağlantınızı kontrol edip tekrar deneyin.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-[#0a0a0f] text-white">
            {/* Header */}
            <header className="fixed top-0 w-full z-50 bg-[#0a0a0f]/80 backdrop-blur-xl border-b border-white/5">
                <div className="max-w-7xl mx-auto px-6 py-4 flex justify-between items-center">
                    <button
                        onClick={() => router.push("/landing")}
                        className="flex items-center gap-2 text-gray-400 hover:text-white transition-colors"
                    >
                        <ArrowLeft className="w-5 h-5" />
                        Geri
                    </button>
                    <div className="flex items-center gap-2">
                        <div className="w-8 h-8 bg-gradient-to-br from-yellow-400 to-amber-600 rounded-lg flex items-center justify-center">
                            <Zap className="w-4 h-4 text-black" />
                        </div>
                        <span className="text-xl font-bold">LIFECYCLE SCALPING AI</span>
                    </div>
                    <div className="w-20"></div>
                </div>
            </header>

            <main className="pt-32 pb-12 px-6">
                <div className="max-w-xl mx-auto">
                    <div className="text-center mb-10">
                        <div className="inline-flex items-center gap-2 bg-yellow-500/10 text-yellow-500 px-4 py-1.5 rounded-full text-sm font-bold mb-4 border border-yellow-500/20">
                            <Shield className="w-4 h-4" />
                            Sadece Özel Erişim
                        </div>
                        <h1 className="text-4xl font-bold mb-4">Özel Erişim Başvurusu</h1>
                        <p className="text-gray-400">
                            Lifecycle Scalping AI şu anda sadece davetiye veya onaylı başvuru ile üye kabul etmektedir.
                            Hesabınız, sistem yöneticileri tarafından incelendikten sonra aktif edilecektir.
                        </p>
                    </div>

                    <div className="bg-white/5 border border-white/10 rounded-2xl p-8">
                        <form onSubmit={handleSubmit} className="space-y-6">
                            <div className="grid md:grid-cols-2 gap-6">
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Ad Soyad</label>
                                    <input
                                        type="text"
                                        name="name"
                                        value={formData.name}
                                        onChange={handleInputChange}
                                        required
                                        className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 focus:border-yellow-500 focus:outline-none transition-colors"
                                        placeholder="Adınız Soyadınız"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">E-posta</label>
                                    <input
                                        type="email"
                                        name="email"
                                        value={formData.email}
                                        onChange={handleInputChange}
                                        required
                                        className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 focus:border-yellow-500 focus:outline-none transition-colors"
                                        placeholder="ornek@email.com"
                                    />
                                </div>
                            </div>

                            <div>
                                <label className="block text-sm text-gray-400 mb-2">Şifre Belirleyin</label>
                                <input
                                    type="password"
                                    name="password"
                                    value={formData.password}
                                    onChange={handleInputChange}
                                    required
                                    minLength={8}
                                    className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 focus:border-yellow-500 focus:outline-none transition-colors"
                                    placeholder="En az 8 karakter"
                                />
                                <p className="text-xs text-gray-500 mt-1">Hesabınız onaylandıktan sonra bu şifre ile giriş yapacaksınız.</p>
                            </div>

                            <div className="grid md:grid-cols-2 gap-6">
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Yönetilen Portföy Büyüklüğü</label>
                                    <select
                                        name="portfolioSize"
                                        value={formData.portfolioSize}
                                        onChange={handleInputChange}
                                        className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 focus:border-yellow-500 focus:outline-none transition-colors text-gray-300"
                                    >
                                        <option value="0-10k">$0 - $10,000</option>
                                        <option value="10k-50k">$10,000 - $50,000</option>
                                        <option value="50k-250k">$50,000 - $250,000</option>
                                        <option value="250k+">$250,000+</option>
                                    </select>
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Trading Deneyimi</label>
                                    <select
                                        name="experience"
                                        value={formData.experience}
                                        onChange={handleInputChange}
                                        className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 focus:border-yellow-500 focus:outline-none transition-colors text-gray-300"
                                    >
                                        <option value="beginner">Yeni Başlayan (0-1 Yıl)</option>
                                        <option value="intermediate">Orta Seviye (1-3 Yıl)</option>
                                        <option value="advanced">Profesyonel (3+ Yıl)</option>
                                        <option value="institutional">Kurumsal / Fon Yönetimi</option>
                                    </select>
                                </div>
                            </div>

                            <div>
                                <label className="block text-sm text-gray-400 mb-2">Kullanım Amacı / Notlar</label>
                                <textarea
                                    name="reason"
                                    rows={3}
                                    value={formData.reason}
                                    onChange={handleInputChange}
                                    className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 focus:border-yellow-500 focus:outline-none transition-colors resize-none"
                                    placeholder="Neden bu platforma katılmak istiyorsunuz?"
                                ></textarea>
                            </div>

                            <button
                                type="submit"
                                disabled={loading}
                                className="w-full bg-gradient-to-r from-yellow-500 to-amber-600 text-black py-4 rounded-xl font-bold hover:opacity-90 transition-all disabled:opacity-50 flex items-center justify-center gap-2"
                            >
                                {loading ? (
                                    <>
                                        <Loader2 className="w-5 h-5 animate-spin" />
                                        Başvuru Gönderiliyor...
                                    </>
                                ) : (
                                    "Erişim Talep Et"
                                )}
                            </button>

                            <p className="text-center text-xs text-gray-500">
                                Başvurunuz gizlilik politikamız kapsamında değerlendirilecektir. <br />
                                Onay süreci ortalama 24 saattir.
                            </p>
                        </form>
                    </div>
                </div>
            </main>
        </div>
    );
}

// Default export with Suspense boundary for useSearchParams
export default function RegisterPage() {
    return (
        <Suspense fallback={<div className="min-h-screen bg-[#0a0a0f] flex items-center justify-center"><Loader2 className="w-8 h-8 text-yellow-500 animate-spin" /></div>}>
            <RegisterContent />
        </Suspense>
    );
}
