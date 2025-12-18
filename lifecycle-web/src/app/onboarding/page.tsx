"use client";

import { useState, useCallback, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    Rocket, CheckCircle, ChevronRight, User, Key, Bot, Shield,
    ArrowRight, Sparkles, Zap, Target, TrendingUp, X
} from "lucide-react";

interface OnboardingStep {
    id: string;
    title: string;
    description: string;
    icon: any;
    action: string;
    route: string;
    completed: boolean;
}

export default function OnboardingPage() {
    const router = useRouter();
    const { user, token, isAuthenticated, isLoading } = useAuth();
    const { sendCommand, connected } = useBackendWebSocket();

    const [steps, setSteps] = useState<OnboardingStep[]>([
        {
            id: "profile",
            title: "Profilini Tamamla",
            description: "Ad, telefon ve diğer kişisel bilgilerini gir",
            icon: User,
            action: "Profili Düzenle",
            route: "/profile",
            completed: false
        },
        {
            id: "api_keys",
            title: "Binance API Bağla",
            description: "Botun senin adına işlem yapabilmesi için API key'lerini ekle",
            icon: Key,
            action: "API Ayarları",
            route: "/settings",
            completed: false
        },
        {
            id: "simulation",
            title: "Simülasyon Bakiyesi",
            description: "Paper trading için sanal bakiyeni ayarla",
            icon: Target,
            action: "Bakiye Ayarla",
            route: "/settings",
            completed: true // Default true since we give 10k
        },
        {
            id: "start_bot",
            title: "Botu Başlat",
            description: "AI destekli otomatik trading'i aktif et",
            icon: Bot,
            action: "Dashboard'a Git",
            route: "/dashboard",
            completed: false
        }
    ]);

    const [showOnboarding, setShowOnboarding] = useState(true);

    // Check completion status via WebSocket
    const checkStatus = useCallback(async () => {
        if (!connected) return;

        try {
            // Check if user has API keys
            const keysResult = await sendCommand("GET_KEYS_STATUS", {});
            if (keysResult.success) {
                setSteps(prev => prev.map(s =>
                    s.id === "api_keys" ? { ...s, completed: keysResult.data?.has_keys || false } : s
                ));
            }

            // Check if profile is complete
            if (user?.name && user.name.length > 0) {
                setSteps(prev => prev.map(s =>
                    s.id === "profile" ? { ...s, completed: true } : s
                ));
            }
        } catch (e) {
            console.error(e);
        }
    }, [sendCommand, connected, user]);

    // Fetch on connect
    useEffect(() => {
        checkStatus();
    }, [checkStatus]);

    const completedCount = steps.filter(s => s.completed).length;
    const progressPct = (completedCount / steps.length) * 100;

    if (isLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <Rocket size={48} className="text-binance-yellow animate-bounce" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {/* Header */}
            <header className="bg-binance-gray/50 border-b border-binance-gray">
                <div className="max-w-4xl mx-auto px-4 py-6">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-4">
                            <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-binance-yellow to-orange-500 flex items-center justify-center">
                                <Rocket size={28} className="text-black" />
                            </div>
                            <div>
                                <h1 className="text-2xl font-bold">Hoş Geldin, {user?.name || "Trader"}! 🎉</h1>
                                <p className="text-gray-400">Lifecycle AI ile para kazanmaya birkaç adım kaldı</p>
                            </div>
                        </div>
                        <button
                            onClick={() => router.push("/dashboard")}
                            className="px-4 py-2 bg-binance-gray hover:bg-gray-700 rounded-lg text-sm flex items-center gap-2"
                        >
                            <X size={16} />
                            Atla
                        </button>
                    </div>
                </div>
            </header>

            <main className="max-w-4xl mx-auto px-4 py-8">
                {/* Progress Bar */}
                <div className="mb-8">
                    <div className="flex items-center justify-between mb-2">
                        <span className="text-sm text-gray-400">Kurulum İlerlemesi</span>
                        <span className="text-sm font-bold text-binance-yellow">{completedCount}/{steps.length} Tamamlandı</span>
                    </div>
                    <div className="h-3 bg-binance-gray rounded-full overflow-hidden">
                        <div
                            className="h-full bg-gradient-to-r from-binance-yellow to-orange-500 rounded-full transition-all duration-500"
                            style={{ width: `${progressPct}%` }}
                        />
                    </div>
                </div>

                {/* Steps */}
                <div className="space-y-4">
                    {steps.map((step, idx) => (
                        <div
                            key={step.id}
                            className={`bg-binance-gray/30 border rounded-xl p-6 transition-all ${step.completed
                                ? "border-trade-green/30 bg-trade-green/5"
                                : "border-binance-gray hover:border-binance-yellow/50"
                                }`}
                        >
                            <div className="flex items-center gap-6">
                                {/* Step Number/Check */}
                                <div className={`w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0 ${step.completed
                                    ? "bg-trade-green/20"
                                    : "bg-binance-gray"
                                    }`}>
                                    {step.completed ? (
                                        <CheckCircle size={24} className="text-trade-green" />
                                    ) : (
                                        <span className="text-xl font-bold text-gray-400">{idx + 1}</span>
                                    )}
                                </div>

                                {/* Content */}
                                <div className="flex-1">
                                    <div className="flex items-center gap-3">
                                        <step.icon size={20} className={step.completed ? "text-trade-green" : "text-binance-yellow"} />
                                        <h3 className={`font-bold text-lg ${step.completed ? "text-trade-green" : "text-white"}`}>
                                            {step.title}
                                        </h3>
                                        {step.completed && (
                                            <span className="text-xs bg-trade-green/20 text-trade-green px-2 py-0.5 rounded-full">
                                                ✓ Tamamlandı
                                            </span>
                                        )}
                                    </div>
                                    <p className="text-gray-400 mt-1">{step.description}</p>
                                </div>

                                {/* Action Button */}
                                <button
                                    onClick={() => router.push(step.route)}
                                    className={`px-6 py-3 rounded-lg font-bold flex items-center gap-2 transition-all ${step.completed
                                        ? "bg-binance-gray text-gray-400 hover:bg-gray-700"
                                        : "bg-binance-yellow text-black hover:bg-binance-yellow/90"
                                        }`}
                                >
                                    {step.action}
                                    <ChevronRight size={16} />
                                </button>
                            </div>
                        </div>
                    ))}
                </div>

                {/* Benefits Section */}
                <div className="mt-12 grid grid-cols-1 md:grid-cols-3 gap-6">
                    <div className="bg-gradient-to-br from-purple-500/10 to-blue-500/10 border border-purple-500/20 rounded-xl p-6 text-center">
                        <div className="w-12 h-12 rounded-full bg-purple-500/20 flex items-center justify-center mx-auto mb-4">
                            <Sparkles size={24} className="text-purple-400" />
                        </div>
                        <h4 className="font-bold text-white mb-2">AI Destekli Analiz</h4>
                        <p className="text-sm text-gray-400">500+ coin'i gerçek zamanlı analiz eder, en iyi fırsatları bulur</p>
                    </div>
                    <div className="bg-gradient-to-br from-trade-green/10 to-emerald-500/10 border border-trade-green/20 rounded-xl p-6 text-center">
                        <div className="w-12 h-12 rounded-full bg-trade-green/20 flex items-center justify-center mx-auto mb-4">
                            <TrendingUp size={24} className="text-trade-green" />
                        </div>
                        <h4 className="font-bold text-white mb-2">7/24 Otomatik Trade</h4>
                        <p className="text-sm text-gray-400">Sen uyurken bile AI bot çalışır, fırsatları kaçırmaz</p>
                    </div>
                    <div className="bg-gradient-to-br from-binance-yellow/10 to-orange-500/10 border border-binance-yellow/20 rounded-xl p-6 text-center">
                        <div className="w-12 h-12 rounded-full bg-binance-yellow/20 flex items-center justify-center mx-auto mb-4">
                            <Shield size={24} className="text-binance-yellow" />
                        </div>
                        <h4 className="font-bold text-white mb-2">Risk Yönetimi</h4>
                        <p className="text-sm text-gray-400">Stop-loss, take-profit ve trailing stop ile sermayeni koru</p>
                    </div>
                </div>

                {/* Quick Start Button */}
                {completedCount >= 2 && (
                    <div className="mt-8 text-center">
                        <button
                            onClick={() => router.push("/dashboard")}
                            className="inline-flex items-center gap-3 px-8 py-4 bg-gradient-to-r from-binance-yellow to-orange-500 text-black font-bold text-lg rounded-xl hover:shadow-lg hover:shadow-binance-yellow/20 transition-all"
                        >
                            <Zap size={24} />
                            Dashboard'a Git ve Başla!
                            <ArrowRight size={20} />
                        </button>
                    </div>
                )}
            </main>
        </div>
    );
}
