"use client";

import { useState, useEffect } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { Users, Copy, Check, Gift, TrendingUp } from "lucide-react";

interface ReferralStats {
    referral_code: string;
    total_referrals: number;
    active_referrals: number;
    total_earnings: number;
    pending_earnings: number;
}


export default function ReferralWidget() {
    const { user, token } = useAuth();
    const { sendCommand } = useBackendWebSocket();
    const [stats, setStats] = useState<ReferralStats | null>(null);
    const [copied, setCopied] = useState(false);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchReferralStats();
    }, [token, sendCommand]);

    const fetchReferralStats = async () => {
        if (!token) return;

        try {
            // Refactored to WebSocket
            const data = await sendCommand<ReferralStats>("GET_REFERRAL_STATS", {});

            if (data) {
                setStats(data);
            }
        } catch (e) {
            // console.error("Failed to fetch referral stats:", e);

        } finally {
            setLoading(false);
        }
    };

    const copyReferralLink = () => {
        if (!stats) return;

        const referralLink = `${window.location.origin}/register?ref=${stats.referral_code}`;
        navigator.clipboard.writeText(referralLink);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    if (loading) {
        return (
            <div className="bg-binance-gray/50 rounded-xl p-6 border border-binance-gray animate-pulse">
                <div className="h-6 bg-gray-700 rounded w-1/3 mb-4"></div>
                <div className="h-4 bg-gray-700 rounded w-2/3"></div>
            </div>
        );
    }

    if (!stats) return null;

    return (
        <div className="bg-gradient-to-br from-purple-500/10 to-pink-500/10 rounded-xl p-6 border border-purple-500/30">
            <div className="flex items-center justify-between mb-6">
                <h3 className="text-lg font-bold text-white flex items-center gap-2">
                    <Gift size={20} className="text-purple-400" />
                    Referans Programı
                </h3>
            </div>

            {/* Referral Link */}
            <div className="bg-binance-black/50 rounded-lg p-4 mb-4">
                <div className="text-xs text-gray-400 mb-2">Referans Kodunuz</div>
                <div className="flex items-center gap-2">
                    <div className="flex-1 bg-binance-gray px-4 py-3 rounded-lg font-mono text-binance-yellow text-sm">
                        {stats.referral_code}
                    </div>
                    <button
                        onClick={copyReferralLink}
                        className="px-4 py-3 bg-purple-500 hover:bg-purple-600 text-white rounded-lg font-bold transition-colors flex items-center gap-2"
                    >
                        {copied ? (
                            <>
                                <Check size={16} />
                                Kopyalandı
                            </>
                        ) : (
                            <>
                                <Copy size={16} />
                                Kopyala
                            </>
                        )}
                    </button>
                </div>
            </div>

            {/* Stats Grid */}
            <div className="grid grid-cols-2 gap-4">
                <div className="bg-binance-black/50 rounded-lg p-4">
                    <div className="flex items-center gap-2 mb-2">
                        <Users size={16} className="text-blue-400" />
                        <div className="text-xs text-gray-400">Toplam Referans</div>
                    </div>
                    <div className="text-2xl font-bold text-white">{stats.total_referrals}</div>
                    <div className="text-xs text-green-400 mt-1">
                        {stats.active_referrals} aktif
                    </div>
                </div>

                <div className="bg-binance-black/50 rounded-lg p-4">
                    <div className="flex items-center gap-2 mb-2">
                        <TrendingUp size={16} className="text-trade-green" />
                        <div className="text-xs text-gray-400">Toplam Kazanç</div>
                    </div>
                    <div className="text-2xl font-bold text-trade-green">
                        ${stats.total_earnings.toFixed(2)}
                    </div>
                    <div className="text-xs text-gray-400 mt-1">
                        ${stats.pending_earnings.toFixed(2)} beklemede
                    </div>
                </div>
            </div>

            {/* Info */}
            <div className="mt-4 p-3 bg-purple-500/10 rounded-lg border border-purple-500/20">
                <div className="text-xs text-gray-300">
                    💡 Referans kodunuzu paylaşın ve her başarılı kayıt için <span className="text-purple-400 font-bold">%10 komisyon</span> kazanın!
                </div>
            </div>
        </div>
    );
}
