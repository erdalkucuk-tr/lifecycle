"use client";

import PerformanceDashboard from "@/components/PerformanceDashboard";
import RiskDashboard from "@/components/RiskDashboard";
import { useAuth } from "@/providers/AuthProvider";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { Loader2, ArrowLeft, Wifi, WifiOff, AlertTriangle, Bot } from "lucide-react";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import { useStore } from "@/store/useStore";

export default function PerformancePage() {
    const { isAuthenticated, isLoading } = useAuth();
    const router = useRouter();
    const { isConnected, botRunning } = useStore();

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [isAuthenticated, isLoading, router]);

    if (isLoading) {
        return (
            <div className="min-h-screen bg-[var(--background)] flex items-center justify-center">
                <Loader2 className="w-8 h-8 animate-spin text-binance-yellow" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-[var(--background)] text-[var(--foreground)]">
            {/* Header */}
            <header className="border-b border-[var(--card-border)] bg-[var(--card-bg)]/80 backdrop-blur-md sticky top-0 z-50">
                <div className="max-w-[1600px] mx-auto px-4 md:px-8 h-16 flex items-center justify-between">
                    <div className="flex items-center gap-4">
                        <button
                            onClick={() => router.push("/dashboard")}
                            className="p-2 hover:bg-[var(--muted)] rounded-lg transition-colors"
                            title="Dashboard'a Dön"
                        >
                            <ArrowLeft className="w-5 h-5" />
                        </button>
                        <h1 className="text-xl font-bold">Performans & Risk Analizi</h1>
                    </div>
                    <div className="flex items-center gap-4">
                        <ThemeToggle />
                    </div>
                </div>
            </header>

            <div className="p-4 md:p-8 max-w-[1600px] mx-auto space-y-8">
                {!botRunning ? (
                    <div className="flex flex-col items-center justify-center min-h-[400px] bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-8">
                        <div className="w-20 h-20 rounded-full bg-orange-500/10 flex items-center justify-center mb-6">
                            <AlertTriangle size={40} className="text-orange-500" />
                        </div>
                        <h2 className="text-2xl font-bold mb-2">Bot Başlatılmalı</h2>
                        <p className="text-[var(--muted)] text-center max-w-md mb-6">
                            Performans ve risk analizini görüntüleyebilmek için önce trading botunu başlatmanız gerekmektedir.
                        </p>
                        <button
                            onClick={() => router.push("/dashboard")}
                            className="flex items-center gap-2 px-6 py-3 bg-binance-yellow hover:bg-binance-yellow/90 text-black font-bold rounded-lg transition-all"
                        >
                            <Bot size={18} />
                            Dashboard'a Git ve Botu Başlat
                        </button>
                    </div>
                ) : (
                    <>
                        <PerformanceDashboard />
                        <RiskDashboard />
                    </>
                )}
            </div>
        </div>
    );
}
