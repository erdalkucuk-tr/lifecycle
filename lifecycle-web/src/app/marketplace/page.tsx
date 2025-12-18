"use client";

import MarketplaceDashboard from "@/components/MarketplaceDashboard";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import { ArrowLeft, Wifi, WifiOff } from "lucide-react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useEffect } from "react";
import { useStore } from "@/store/useStore";

export default function MarketplacePage() {
    const router = useRouter();
    const { isAuthenticated, isLoading } = useAuth();
    const { isConnected } = useStore();

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login"); // or dashboard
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
                        <h1 className="text-xl font-bold">Strateji Marketi</h1>
                    </div>
                    <ThemeToggle />
                </div>
            </header>
            <div className="p-4 md:p-8 max-w-[1600px] mx-auto">
                <MarketplaceDashboard />
            </div>
        </div>
    );
}
