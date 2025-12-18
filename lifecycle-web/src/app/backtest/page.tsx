"use client";

import BacktestDashboard from "@/components/BacktestDashboard";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import { ArrowLeft, AlertTriangle, Bot } from "lucide-react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { useEffect } from "react";

export default function BacktestPage() {
    const router = useRouter();
    const { isAuthenticated, isLoading } = useAuth();
    const { botRunning } = useStore();

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [isAuthenticated, isLoading, router]);

    if (isLoading) return null;

    return (
        <div className="min-h-screen bg-[var(--background)] text-[var(--foreground)]">
            <header className="border-b border-[var(--card-border)] bg-[var(--card-bg)]/80 backdrop-blur-md sticky top-0 z-50">
                <div className="max-w-[1600px] mx-auto px-4 md:px-8 h-16 flex items-center justify-between">
                    <div className="flex items-center gap-4">
                        <button
                            onClick={() => router.push("/dashboard")}
                            className="p-2 hover:bg-[var(--muted)] rounded-lg transition-colors"
                        >
                            <ArrowLeft className="w-5 h-5" />
                        </button>
                        <h1 className="text-xl font-bold">Strateji Backtest</h1>
                    </div>
                    <ThemeToggle />
                </div>
            </header>
            <div className="p-4 md:p-8 max-w-[1600px] mx-auto">
                {!botRunning ? (
                    <div className="flex flex-col items-center justify-center min-h-[400px] bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-8">
                        <div className="w-20 h-20 rounded-full bg-orange-500/10 flex items-center justify-center mb-6">
                            <AlertTriangle size={40} className="text-orange-500" />
                        </div>
                        <h2 className="text-2xl font-bold mb-2">Bot Başlatılmalı</h2>
                        <p className="text-[var(--muted)] text-center max-w-md mb-6">
                            Backtest özelliğini kullanabilmek için önce trading botunu başlatmanız gerekmektedir.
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
                    <BacktestDashboard />
                )}
            </div>
        </div>
    );
}
