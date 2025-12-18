"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    CreditCard, ChevronLeft, Check, Crown, Zap, Star,
    Shield, Bot, TrendingUp, Users, Sparkles, Clock
} from "lucide-react";

const PLANS = [
    {
        id: "free",
        name: "Ücretsiz",
        price: 0,
        period: "Sonsuza kadar",
        description: "Başlangıç için ideal",
        color: "gray",
        features: [
            "Paper Trading (Simülasyon)",
            "5 coin analizi",
            "Temel AI sinyalleri",
            "Topluluk desteği"
        ],
        limitations: [
            "Gerçek trading yok",
            "Sınırlı analiz",
            "Öncelikli destek yok"
        ]
    },
    {
        id: "starter",
        name: "Starter",
        price: 29,
        period: "/ay",
        description: "Bireysel traderlar için",
        color: "blue",
        popular: false,
        features: [
            "Gerçek Binance Trading",
            "50 coin analizi",
            "AI Destekli Sinyaller",
            "Email desteği",
            "1 Bot aktif",
            "Temel raporlar"
        ],
        limitations: [
            "Grid/DCA bot yok",
            "Arbitraj yok"
        ]
    },
    {
        id: "pro",
        name: "Professional",
        price: 79,
        period: "/ay",
        description: "Ciddi traderlar için",
        color: "purple",
        popular: true,
        features: [
            "Sınırsız coin analizi",
            "Gelişmiş AI Stratejileri",
            "Grid & DCA Botlar",
            "Telegram bildirimleri",
            "5 Bot aktif",
            "Öncelikli destek",
            "Gelişmiş raporlar",
            "API erişimi"
        ],
        limitations: []
    },
    {
        id: "enterprise",
        name: "Enterprise",
        price: 199,
        period: "/ay",
        description: "Kurumsal kullanım",
        color: "yellow",
        features: [
            "Her şey PRO'da olan",
            "Arbitraj Botu",
            "Çoklu borsa desteği",
            "Sınırsız bot",
            "Dedicated sunucu",
            "7/24 Telefon desteği",
            "Özel strateji geliştirme",
            "White-label seçeneği"
        ],
        limitations: []
    }
];

export default function SubscriptionPage() {
    const router = useRouter();
    const { user, token, isAuthenticated, isLoading } = useAuth();
    const { sendCommand, connected } = useBackendWebSocket();

    const [currentPlan, setCurrentPlan] = useState("free");
    const [billingPeriod, setBillingPeriod] = useState<"monthly" | "yearly">("monthly");
    const [processing, setProcessing] = useState(false);
    const [invoices, setInvoices] = useState<any[]>([]);

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [isAuthenticated, isLoading, router]);

    const fetchSubscriptionData = useCallback(async () => {
        if (!connected) return;
        try {
            const result = await sendCommand("GET_SUBSCRIPTION_INFO", {});
            if (result.success) {
                if (result.data?.subscription) {
                    setCurrentPlan(result.data.subscription.plan || "free");
                }
                if (result.data?.invoices) {
                    setInvoices(result.data.invoices);
                }
            }
        } catch (e) {
            console.error("Subscription fetch error:", e);
        }
    }, [sendCommand, connected]);

    // Fetch on connect
    useEffect(() => {
        fetchSubscriptionData();
    }, [fetchSubscriptionData]);

    const handleSubscribe = async (planId: string) => {
        if (planId === currentPlan) return;
        setProcessing(true);
        try {
            // Would integrate with payment provider here
            alert(`${planId.toUpperCase()} planına yükseltme işlemi başlatıldı. Ödeme sayfasına yönlendirileceksiniz.`);
        } finally {
            setProcessing(false);
        }
    };

    const getYearlyPrice = (monthlyPrice: number) => {
        return Math.round(monthlyPrice * 12 * 0.8); // 20% discount
    };

    if (isLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <CreditCard size={48} className="text-binance-yellow animate-pulse" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {/* Header */}
            <header className="bg-binance-gray/50 border-b border-binance-gray">
                <div className="max-w-6xl mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-4">
                            <button
                                onClick={() => router.push("/dashboard")}
                                className="p-2 hover:bg-binance-gray rounded-lg transition-colors"
                            >
                                <ChevronLeft size={20} />
                            </button>
                            <div className="flex items-center space-x-3">
                                <Crown size={24} className="text-binance-yellow" />
                                <div>
                                    <h1 className="text-lg font-bold">Abonelik Planları</h1>
                                    <p className="text-xs text-gray-400">Mevcut Plan: <span className="text-binance-yellow font-bold">{currentPlan.toUpperCase()}</span></p>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </header>

            <main className="max-w-6xl mx-auto px-4 py-8">
                {/* Billing Toggle */}
                <div className="flex justify-center mb-8">
                    <div className="bg-binance-gray/50 p-1 rounded-xl inline-flex">
                        <button
                            onClick={() => setBillingPeriod("monthly")}
                            className={`px-6 py-2 rounded-lg font-bold transition-all ${billingPeriod === "monthly"
                                ? "bg-binance-yellow text-black"
                                : "text-gray-400 hover:text-white"
                                }`}
                        >
                            Aylık
                        </button>
                        <button
                            onClick={() => setBillingPeriod("yearly")}
                            className={`px-6 py-2 rounded-lg font-bold transition-all flex items-center gap-2 ${billingPeriod === "yearly"
                                ? "bg-binance-yellow text-black"
                                : "text-gray-400 hover:text-white"
                                }`}
                        >
                            Yıllık
                            <span className="text-xs bg-trade-green text-white px-2 py-0.5 rounded-full">%20 İndirim</span>
                        </button>
                    </div>
                </div>

                {/* Plans Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                    {PLANS.map(plan => (
                        <div
                            key={plan.id}
                            className={`relative bg-binance-gray/30 rounded-2xl border ${plan.popular
                                ? "border-purple-500 shadow-lg shadow-purple-500/20"
                                : currentPlan === plan.id
                                    ? "border-binance-yellow"
                                    : "border-binance-gray"
                                } overflow-hidden`}
                        >
                            {plan.popular && (
                                <div className="absolute top-0 left-0 right-0 bg-purple-500 text-white text-xs font-bold text-center py-1">
                                    EN POPÜLER
                                </div>
                            )}

                            <div className={`p-6 ${plan.popular ? "pt-10" : ""}`}>
                                {/* Plan Header */}
                                <div className="text-center mb-6">
                                    <div className={`w-12 h-12 rounded-xl bg-${plan.color}-500/20 flex items-center justify-center mx-auto mb-3`}>
                                        {plan.id === "free" && <Zap className="text-gray-400" />}
                                        {plan.id === "starter" && <Star className="text-blue-400" />}
                                        {plan.id === "pro" && <Sparkles className="text-purple-400" />}
                                        {plan.id === "enterprise" && <Crown className="text-binance-yellow" />}
                                    </div>
                                    <h3 className="text-xl font-bold">{plan.name}</h3>
                                    <p className="text-sm text-gray-400">{plan.description}</p>
                                </div>

                                {/* Price */}
                                <div className="text-center mb-6">
                                    <div className="flex items-baseline justify-center">
                                        <span className="text-4xl font-bold">
                                            ${billingPeriod === "yearly" && plan.price > 0
                                                ? getYearlyPrice(plan.price)
                                                : plan.price}
                                        </span>
                                        <span className="text-gray-400 ml-1">
                                            {plan.price === 0 ? "" : billingPeriod === "yearly" ? "/yıl" : plan.period}
                                        </span>
                                    </div>
                                    {billingPeriod === "yearly" && plan.price > 0 && (
                                        <p className="text-xs text-gray-500 mt-1 line-through">
                                            ${plan.price * 12}/yıl
                                        </p>
                                    )}
                                </div>

                                {/* Features */}
                                <ul className="space-y-3 mb-6">
                                    {plan.features.map((feature, idx) => (
                                        <li key={idx} className="flex items-start gap-2 text-sm">
                                            <Check size={16} className="text-trade-green flex-shrink-0 mt-0.5" />
                                            <span>{feature}</span>
                                        </li>
                                    ))}
                                    {plan.limitations.map((limitation, idx) => (
                                        <li key={idx} className="flex items-start gap-2 text-sm text-gray-500">
                                            <span className="w-4 h-4 flex-shrink-0" />
                                            <span className="line-through">{limitation}</span>
                                        </li>
                                    ))}
                                </ul>

                                {/* CTA Button */}
                                <button
                                    onClick={() => handleSubscribe(plan.id)}
                                    disabled={currentPlan === plan.id || processing}
                                    className={`w-full py-3 rounded-lg font-bold transition-all ${currentPlan === plan.id
                                        ? "bg-gray-700 text-gray-400 cursor-not-allowed"
                                        : plan.popular
                                            ? "bg-purple-500 hover:bg-purple-600 text-white"
                                            : plan.id === "enterprise"
                                                ? "bg-binance-yellow hover:bg-binance-yellow/90 text-black"
                                                : "bg-binance-gray hover:bg-gray-700 text-white"
                                        }`}
                                >
                                    {currentPlan === plan.id
                                        ? "Mevcut Plan"
                                        : plan.id === "enterprise"
                                            ? "İletişime Geç"
                                            : "Planı Seç"}
                                </button>
                            </div>
                        </div>
                    ))}
                </div>

                {/* Payment History */}
                <div className="mt-12">
                    <h2 className="text-xl font-bold mb-6 flex items-center gap-2">
                        <Clock size={20} className="text-gray-400" />
                        Ödeme Geçmişi
                    </h2>

                    {invoices.length === 0 ? (
                        <div className="bg-binance-gray/30 rounded-xl p-8 text-center text-gray-500">
                            <CreditCard size={48} className="mx-auto mb-4 opacity-30" />
                            <p>Henüz ödeme geçmişi yok</p>
                        </div>
                    ) : (
                        <div className="bg-binance-gray/30 rounded-xl border border-binance-gray overflow-hidden">
                            <table className="w-full">
                                <thead className="bg-binance-black/50">
                                    <tr>
                                        <th className="text-left p-4 text-gray-400 font-medium">Tarih</th>
                                        <th className="text-left p-4 text-gray-400 font-medium">Açıklama</th>
                                        <th className="text-left p-4 text-gray-400 font-medium">Tutar</th>
                                        <th className="text-left p-4 text-gray-400 font-medium">Durum</th>
                                        <th className="text-left p-4 text-gray-400 font-medium">Fatura</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {invoices.map((invoice, idx) => (
                                        <tr key={idx} className="border-t border-gray-800">
                                            <td className="p-4">{invoice.date}</td>
                                            <td className="p-4">{invoice.description}</td>
                                            <td className="p-4 font-mono">${invoice.amount}</td>
                                            <td className="p-4">
                                                <span className="px-2 py-1 rounded-full text-xs bg-trade-green/20 text-trade-green">
                                                    Ödendi
                                                </span>
                                            </td>
                                            <td className="p-4">
                                                <button className="text-binance-yellow hover:underline text-sm">
                                                    İndir
                                                </button>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>

                {/* FAQ */}
                <div className="mt-12">
                    <h2 className="text-xl font-bold mb-6">Sık Sorulan Sorular</h2>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {[
                            {
                                q: "İstediğim zaman plan değiştirebilir miyim?",
                                a: "Evet, istediğiniz zaman planınızı yükseltebilir veya düşürebilirsiniz. Yükseltmelerde fark anında tahsil edilir."
                            },
                            {
                                q: "İptal edersem param iade edilir mi?",
                                a: "Kalan süre için orantılı iade yapılır. Yıllık planlarda kalan aylar hesaplanır."
                            },
                            {
                                q: "Hangi ödeme yöntemlerini kabul ediyorsunuz?",
                                a: "Kredi kartı, Binance Pay ve kripto para ile ödeme kabul ediyoruz."
                            },
                            {
                                q: "Enterprise plan için özel fiyat alabilir miyim?",
                                a: "Evet, kurumsal müşteriler için özel fiyatlandırma yapıyoruz. Bizimle iletişime geçin."
                            }
                        ].map((faq, idx) => (
                            <div key={idx} className="bg-binance-gray/30 rounded-xl p-5 border border-binance-gray">
                                <h4 className="font-bold mb-2">{faq.q}</h4>
                                <p className="text-sm text-gray-400">{faq.a}</p>
                            </div>
                        ))}
                    </div>
                </div>
            </main>
        </div>
    );
}
