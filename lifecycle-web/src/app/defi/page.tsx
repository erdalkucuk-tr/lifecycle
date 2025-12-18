"use client";

import { DeFiWidget } from "@/components/DeFiWidget";
import { useAuth } from "@/providers/AuthProvider";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { ArrowLeft, Loader2, Coins, Wifi, WifiOff } from "lucide-react";
import { useStore } from "@/store/useStore";

export default function DeFiPage() {
    const { user, isLoading, isAuthenticated } = useAuth();
    const router = useRouter();
    const { isConnected } = useStore();

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        }
    }, [isLoading, isAuthenticated, router]);

    if (isLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <Loader2 className="w-12 h-12 text-binance-yellow animate-spin" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white p-6">
            <header className="flex items-center gap-4 mb-8">
                <button
                    onClick={() => router.back()}
                    className="p-2 bg-binance-gray rounded-lg hover:bg-gray-700 transition-colors"
                >
                    <ArrowLeft size={20} />
                </button>
                <div>
                    <h1 className="text-2xl font-bold flex items-center gap-2">
                        <span className="text-pink-500">DeFi</span> & Liquidity
                    </h1>
                    <p className="text-gray-400 text-sm">Merkeziyetsiz Finans Fırsatları</p>
                </div>
            </header>

            <main className="max-w-4xl mx-auto">
                <div className="h-[600px]">
                    <DeFiWidget />
                </div>

                <div className="mt-8 bg-binance-gray/20 rounded-xl p-6 border border-gray-800">
                    <h3 className="font-bold mb-4 text-lg">DeFi Modülü Nedir?</h3>
                    <ul className="space-y-2 text-sm text-gray-400">
                        <li className="flex gap-2">
                            <span className="text-pink-500">1.</span>
                            Uniswap, PancakeSwap ve Aave gibi protokolleri takip eder.
                        </li>
                        <li className="flex gap-2">
                            <span className="text-pink-500">2.</span>
                            Likidite havuzu (Liquidity Pool) fırsatlarını listeler.
                        </li>
                        <li className="flex gap-2">
                            <span className="text-pink-500">3.</span>
                            Yüksek APY (Yıllık Getiri) oranlarını analiz eder.
                        </li>
                    </ul>
                </div>
            </main>
        </div>
    );
}
