"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { Loader2, ArrowLeft, CreditCard, Plus, Trash2, Crown, Check, Zap, Shield } from "lucide-react";

const PLANS = [
    {
        id: "trial",
        name: "Deneme",
        price: "19",
        period: "3 gün",
        features: ["Pro-Core Erişim", "1/3 Rezerv Koruması", "Temel Analiz"],
        popular: false
    },
    {
        id: "monthly",
        name: "Aylık Sovereign",
        price: "99",
        period: "ay",
        features: ["Sınırsız İşlem", "Gemini 1.5 Pro AI", "40+ Katmanlı Analiz", "Öncelikli Destek"],
        popular: true
    },
    {
        id: "yearly",
        name: "Yıllık Hanedan",
        price: "999",
        period: "yıl",
        features: ["Tüm Aylık Özellikler", "Özel IP Whitelist", "Kişisel Hesap Yöneticisi", "Erken Erişim"],
        popular: false
    }
];

export default function PaymentPage() {
    const { isLoading: authLoading, isAuthenticated, isApproved } = useAuth();
    const router = useRouter();
    const [activeTab, setActiveTab] = useState<"subscription" | "methods" | "history">("subscription");
    const [selectedPlan, setSelectedPlan] = useState<string | null>(null);

    useEffect(() => {
        if (!authLoading && !isAuthenticated) router.push("/login");
        if (!authLoading && isAuthenticated && !isApproved) router.push("/pending");
    }, [authLoading, isAuthenticated, isApproved, router]);

    if (authLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <Loader2 className="w-12 h-12 text-binance-yellow animate-spin" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            <header className="sticky top-0 z-30 bg-binance-black/95 backdrop-blur-sm border-b border-binance-gray">
                <div className="flex items-center gap-4 px-4 py-4">
                    <button onClick={() => router.push("/dashboard")} className="p-2 hover:bg-binance-gray rounded-lg">
                        <ArrowLeft size={20} />
                    </button>
                    <div className="flex items-center gap-3">
                        <CreditCard className="text-binance-yellow" size={24} />
                        <div>
                            <h1 className="text-lg font-bold">Abonelik & Ödeme</h1>
                            <p className="text-xs text-gray-500">Plan ve ödeme yöntemlerini yönetin</p>
                        </div>
                    </div>
                </div>
            </header>

            {/* Tabs */}
            <div className="px-4 border-b border-binance-gray">
                <div className="flex gap-6">
                    <button
                        onClick={() => setActiveTab("subscription")}
                        className={`py-4 text-sm font-medium border-b-2 transition-colors ${activeTab === "subscription"
                            ? "text-white border-binance-yellow"
                            : "text-gray-400 border-transparent"
                            }`}
                    >
                        Abonelik Planları
                    </button>
                    <button
                        onClick={() => setActiveTab("methods")}
                        className={`py-4 text-sm font-medium border-b-2 transition-colors ${activeTab === "methods"
                            ? "text-white border-binance-yellow"
                            : "text-gray-400 border-transparent"
                            }`}
                    >
                        Ödeme Yöntemleri
                    </button>
                    <button
                        onClick={() => setActiveTab("history")}
                        className={`py-4 text-sm font-medium border-b-2 transition-colors ${activeTab === "history"
                            ? "text-white border-binance-yellow"
                            : "text-gray-400 border-transparent"
                            }`}
                    >
                        Ödeme Geçmişi
                    </button>
                </div>
            </div>

            <div className="p-4 max-w-4xl mx-auto">
                {activeTab === "subscription" && (
                    <div className="space-y-6">
                        {/* Current Plan Status */}
                        <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-6">
                            <div className="flex items-center justify-between">
                                <div>
                                    <h3 className="text-lg font-bold flex items-center gap-2">
                                        <Crown className="text-binance-yellow" size={20} />
                                        Mevcut Plan
                                    </h3>
                                    <p className="text-gray-400 text-sm mt-1">Henüz aktif abonelik yok</p>
                                </div>
                                <div className="px-4 py-2 bg-gray-700 rounded-lg text-gray-400 text-sm font-medium">
                                    Ücretsiz
                                </div>
                            </div>
                        </div>

                        {/* Plans */}
                        <div className="grid md:grid-cols-3 gap-4">
                            {PLANS.map((plan, idx) => (
                                <div key={plan.id}
                                    className={`relative bg-binance-gray/30 border rounded-xl p-6 transition-all cursor-pointer hover:border-binance-yellow/50 ${selectedPlan === plan.id ? 'border-binance-yellow' : 'border-binance-gray'
                                        } ${plan.popular ? 'ring-2 ring-binance-yellow/30' : ''}`}
                                    onClick={() => setSelectedPlan(plan.id)}
                                >
                                    {plan.popular && (
                                        <div className="absolute -top-3 left-1/2 -translate-x-1/2 bg-binance-yellow text-black px-3 py-1 rounded-full text-xs font-bold">
                                            En Popüler
                                        </div>
                                    )}
                                    <h4 className="text-lg font-bold mb-2">{plan.name}</h4>
                                    <div className="flex items-baseline gap-1 mb-4">
                                        <span className="text-3xl font-black">${plan.price}</span>
                                        <span className="text-gray-500">/{plan.period}</span>
                                    </div>
                                    <ul className="space-y-2 mb-6">
                                        {plan.features.map((feature, idx) => (
                                            <li key={idx} className="flex items-center gap-2 text-sm text-gray-300">
                                                <Check size={14} className="text-trade-green" />
                                                {feature}
                                            </li>
                                        ))}
                                    </ul>
                                    <button
                                        className={`w-full py-3 rounded-lg font-bold transition-all ${selectedPlan === plan.id
                                            ? 'bg-binance-yellow text-black'
                                            : 'bg-binance-gray hover:bg-gray-700 text-white'
                                            }`}
                                    >
                                        {selectedPlan === plan.id ? 'Seçildi' : 'Seç'}
                                    </button>
                                </div>
                            ))}
                        </div>

                        {selectedPlan && (
                            <button className="w-full py-4 bg-binance-yellow text-black font-bold rounded-xl hover:bg-binance-yellow/90 transition-all flex items-center justify-center gap-2">
                                <Zap size={20} />
                                Ödemeye Geç
                            </button>
                        )}
                    </div>
                )}

                {activeTab === "methods" && (
                    <>
                        <button className="w-full flex items-center justify-center gap-2 p-4 border-2 border-dashed border-binance-gray rounded-xl hover:border-binance-yellow/50 transition-colors mb-6">
                            <Plus size={20} className="text-binance-yellow" />
                            <span className="text-binance-yellow font-medium">Ödeme Yöntemi Ekle</span>
                        </button>

                        <div className="text-center py-12">
                            <CreditCard size={48} className="mx-auto text-gray-600 mb-4" />
                            <p className="text-gray-500">Kayıtlı ödeme yöntemi yok</p>
                            <p className="text-gray-600 text-sm mt-1">İşlem yapmak için bir ödeme yöntemi ekleyin</p>
                        </div>
                    </>
                )}

                {activeTab === "history" && (
                    <div className="text-center py-12">
                        <Shield size={48} className="mx-auto text-gray-600 mb-4" />
                        <p className="text-gray-500">Ödeme geçmişi bulunamadı</p>
                        <p className="text-gray-600 text-sm mt-1">Henüz bir ödeme işlemi gerçekleştirilmedi</p>
                    </div>
                )}
            </div>
        </div>
    );
}
