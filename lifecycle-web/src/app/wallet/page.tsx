"use client";

import { useState, useEffect, useMemo } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import {
    Wallet, ChevronLeft, TrendingUp, TrendingDown, RefreshCw,
    AlertCircle, Coins, PieChart, ArrowUpRight, ArrowDownRight,
    Shield, Activity
} from "lucide-react";

interface Asset {
    symbol: string;
    name: string;
    balance: number;
    usdValue: number;
    change24h: number;
    price: number;
}

// Coin name mapping
const COIN_NAMES: Record<string, string> = {
    BTC: "Bitcoin", ETH: "Ethereum", USDT: "Tether", USDC: "USD Coin",
    BNB: "BNB", SOL: "Solana", XRP: "Ripple", DOGE: "Dogecoin",
    ADA: "Cardano", AVAX: "Avalanche", DOT: "Polkadot", MATIC: "Polygon",
    LINK: "Chainlink", UNI: "Uniswap", ATOM: "Cosmos", LTC: "Litecoin", TRX: "Tron"
};

export default function WalletPage() {
    const router = useRouter();
    const { isAuthenticated, isLoading: authLoading } = useAuth();

    // ✅ Use Store Data (balance, positions) instead of portfolio object
    const { balance, positions, prices: storePrices } = useStore();

    // Local state reduced
    // "loading" effectively managed byauthLoading + WS connection inherently

    useEffect(() => {
        if (!authLoading && !isAuthenticated) router.push("/login");
    }, [isAuthenticated, authLoading, router]);

    // Calculate Assets from Store
    const assets = useMemo(() => {
        const list: Asset[] = [];

        // 1. Base Currency (USDT)
        const usdtBalance = Number(balance) || 0;
        if (usdtBalance >= 0) { // Show event if 0 to show wallet exists
            list.push({
                symbol: "USDT",
                name: "Tether",
                balance: usdtBalance,
                usdValue: usdtBalance, // 1:1
                change24h: 0,
                price: 1
            });
        }

        // 2. Positions (as Assets)
        if (positions) {
            Object.values(positions).forEach((pos: any) => {
                const sym = pos.symbol.replace("USDT", "");
                const price = Number(storePrices?.[pos.symbol] || pos.current_price || 0);
                const qty = Number(pos.quantity);
                const val = qty * price; // Approximation for wallet view

                list.push({
                    symbol: sym,
                    name: COIN_NAMES[sym] || sym,
                    balance: qty,
                    usdValue: val,
                    change24h: 0,
                    price: price
                });
            });
        }

        return list.sort((a, b) => b.usdValue - a.usdValue);
    }, [balance, positions, storePrices]);

    const totalValue = assets.reduce((sum, a) => sum + a.usdValue, 0);
    const totalChange = 0; // Not available in store currently

    if (authLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <Wallet size={48} className="text-binance-yellow animate-pulse" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {/* Header */}
            <header className="bg-binance-gray/50 border-b border-binance-gray sticky top-0 z-50">
                <div className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
                    <div className="flex items-center gap-4">
                        <button
                            onClick={() => router.push("/dashboard")}
                            className="p-2 hover:bg-binance-gray rounded-lg transition-colors"
                        >
                            <ChevronLeft size={20} />
                        </button>
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 bg-gradient-to-br from-binance-yellow to-orange-500 rounded-xl flex items-center justify-center">
                                <Wallet size={20} className="text-black" />
                            </div>
                            <div>
                                <h1 className="text-lg font-bold">Cüzdanım</h1>
                                <p className="text-xs text-gray-400">Varlık yönetimi</p>
                            </div>
                        </div>
                    </div>

                    <div className="flex items-center gap-3">
                        {/* Static Badge for now as mode might be mixed in store */}
                        <div className="flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-bold bg-green-500/20 text-green-400 border border-green-500/30">
                            <Shield size={14} />
                            Canlı / Paper
                        </div>
                    </div>
                </div>
            </header>

            <main className="max-w-6xl mx-auto px-4 py-8">
                {/* Total Value Card */}
                <div className="bg-gradient-to-br from-binance-gray/50 to-binance-black border border-binance-gray rounded-2xl p-8 mb-8">
                    <div className="flex flex-col md:flex-row md:items-center md:justify-between">
                        <div className="text-center md:text-left">
                            <p className="text-gray-400 text-sm mb-2 flex items-center gap-2 justify-center md:justify-start">
                                <PieChart size={16} />
                                Toplam Portföy Değeri
                            </p>
                            <h2 className="text-4xl md:text-5xl font-bold">
                                ${totalValue.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                            </h2>
                        </div>
                        <div className="mt-4 md:mt-0 flex gap-4 justify-center">
                            <div className="text-center px-6 py-3 bg-binance-black/50 rounded-xl border border-binance-gray">
                                <p className="text-xs text-gray-500 mb-1">Varlık Sayısı</p>
                                <p className="text-2xl font-bold text-binance-yellow">{assets.length}</p>
                            </div>
                            <div className="text-center px-6 py-3 bg-binance-black/50 rounded-xl border border-binance-gray">
                                <p className="text-xs text-gray-500 mb-1">Durum</p>
                                <p className="text-sm font-mono text-green-400">CANLI (WS)</p>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Assets Table */}
                <div className="bg-binance-gray/30 rounded-xl border border-binance-gray overflow-hidden">
                    <div className="px-6 py-4 border-b border-binance-gray flex items-center justify-between">
                        <div className="flex items-center gap-2">
                            <Coins size={18} className="text-binance-yellow" />
                            <h3 className="font-bold">Varlıklarım</h3>
                        </div>
                        <span className="text-xs text-gray-500">{assets.length} varlık</span>
                    </div>

                    {assets.length === 0 ? (
                        <div className="p-12 text-center">
                            <Wallet size={48} className="text-gray-600 mx-auto mb-4" />
                            <p className="text-gray-400 mb-2">Cüzdanınız boş</p>
                        </div>
                    ) : (
                        <table className="w-full text-sm">
                            <thead className="bg-binance-black/50 text-xs text-gray-500 uppercase">
                                <tr>
                                    <th className="px-6 py-4 text-left">Varlık</th>
                                    <th className="px-6 py-4 text-right">Bakiye</th>
                                    <th className="px-6 py-4 text-right">Fiyat</th>
                                    <th className="px-6 py-4 text-right">Değer</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-800">
                                {assets.map((asset) => (
                                    <tr key={asset.symbol} className="hover:bg-binance-black/30 transition-colors">
                                        <td className="px-6 py-4">
                                            <div className="flex items-center gap-3">
                                                <div className="w-8 h-8 bg-gradient-to-br from-binance-yellow/20 to-orange-500/20 rounded-full flex items-center justify-center text-xs font-bold text-binance-yellow">
                                                    {asset.symbol.substring(0, 2)}
                                                </div>
                                                <div>
                                                    <div className="font-bold">{asset.symbol}</div>
                                                    <div className="text-xs text-gray-500">{asset.name}</div>
                                                </div>
                                            </div>
                                        </td>
                                        <td className="px-6 py-4 text-right font-mono">
                                            {asset.balance.toLocaleString("en-US", { maximumFractionDigits: 8 })}
                                        </td>
                                        <td className="px-6 py-4 text-right font-mono text-gray-400">
                                            ${asset.price.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 6 })}
                                        </td>
                                        <td className="px-6 py-4 text-right font-mono font-bold">
                                            ${asset.usdValue.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    )}
                </div>
            </main>
        </div>
    );
}
