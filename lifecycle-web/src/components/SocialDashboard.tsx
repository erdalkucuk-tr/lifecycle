"use client";

import { useState, useCallback } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useRealtime } from "@/hooks/useRealtime";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { Trophy, Users, TrendingUp, Copy, CheckCircle, Search, AlertCircle, PlayCircle } from "lucide-react";

interface SocialProfile {
    user_id: number;
    slug: string;
    bio: string;
    total_pnl_pct: number;
    followers_count: number;
    success_fee_pct: number;
}

interface CopyPosition {
    leader_slug: string;
    allocated_amount: number;
    started_at: string;
    pnl: number;
}


export default function SocialDashboard() {
    const { token, user } = useAuth();
    const { sendCommand } = useBackendWebSocket();
    const [leaders, setLeaders] = useState<SocialProfile[]>([]);
    const [myPortfolio, setMyPortfolio] = useState<CopyPosition[]>([]);
    const [loading, setLoading] = useState(true);
    const [selectedLeader, setSelectedLeader] = useState<SocialProfile | null>(null);
    const [copyAmount, setCopyAmount] = useState(1000);
    const [isCopying, setIsCopying] = useState(false);

    const fetchData = useCallback(async () => {
        if (!token) return;
        setLoading(true);
        try {
            // Refactored to WebSocket
            const [leadersData, portfolioData] = await Promise.all([
                sendCommand<SocialProfile[]>("GET_SOCIAL_LEADERBOARD", {}),
                sendCommand<CopyPosition[]>("GET_SOCIAL_PORTFOLIO", {})
            ]);

            if (leadersData) setLeaders(leadersData);
            if (portfolioData) setMyPortfolio(portfolioData);
        } catch (error) {
            console.error(error);
        } finally {
            setLoading(false);
        }
    }, [token, sendCommand]);

    // Real-time updates with WebSocket
    useRealtime(fetchData, { listenToData: true });

    const handleCopy = async () => {
        if (!selectedLeader || !token) return;
        setIsCopying(true);
        try {
            // Refactored to WebSocket
            await sendCommand("FOLLOW_LEADER", {
                leader_id: selectedLeader.user_id,
                amount: copyAmount
            });

            alert(`Başarıyla kopyalanıyor: ${selectedLeader.slug}`);
            setSelectedLeader(null);
            fetchData();
        } catch (error: any) {
            const errMsg = error.message || "Kopyalama başlatılamadı";
            alert("Hata: " + errMsg);
        } finally {
            setIsCopying(false);
        }
    };

    const handleUnfollow = async (leaderId: number) => {
        if (!confirm("Takibi bırakmak istediğinize emin misiniz?")) return;
        try {
            // Refactored to WebSocket
            await sendCommand("UNFOLLOW_LEADER", {
                leader_id: leaderId
            });
            fetchData();
        } catch (error) {
            console.error(error);
        }
    }

    if (loading) return <div className="p-8 text-center text-[var(--muted)]">Yükleniyor...</div>;

    return (
        <div className="space-y-8">
            {/* Top Stats */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="bg-gradient-to-br from-indigo-900/50 to-purple-900/50 border border-indigo-500/30 p-6 rounded-xl">
                    <h3 className="text-lg font-bold flex items-center gap-2 mb-2">
                        <Users className="text-indigo-400" />
                        Aktif Kopyalama
                    </h3>
                    <p className="text-3xl font-bold">{myPortfolio.length}</p>
                    <p className="text-sm opacity-70">Takip ettiğiniz trader sayısı</p>
                </div>
                <div className="bg-[var(--card-bg)] border border-[var(--card-border)] p-6 rounded-xl">
                    <h3 className="text-lg font-bold flex items-center gap-2 mb-2">
                        <TrendingUp className="text-green-400" />
                        Toplam Yatırım
                    </h3>
                    <p className="text-3xl font-bold">
                        ${myPortfolio.reduce((acc, curr) => acc + curr.allocated_amount, 0).toLocaleString()}
                    </p>
                </div>
            </div>

            {/* My Portfolio */}
            {myPortfolio.length > 0 && (
                <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-6">
                    <h3 className="text-xl font-bold mb-4">Takip Ettiklerim</h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                        {myPortfolio.map((item, idx) => (
                            <div key={idx} className="bg-binance-black p-4 rounded-lg border border-gray-800 flex justify-between items-center">
                                <div>
                                    <p className="font-bold text-lg mb-1">{item.leader_slug}</p>
                                    <p className="text-sm text-[var(--muted)]">Yatırım: ${item.allocated_amount}</p>
                                </div>
                                <div className="text-right">
                                    <button
                                        className="text-xs bg-red-500/20 text-red-500 px-3 py-1 rounded hover:bg-red-500/30"
                                        onClick={() => {
                                            // Find original profile to get ID (Mock workaround)
                                            const profile = leaders.find(l => l.slug === item.leader_slug);
                                            if (profile) handleUnfollow(profile.user_id);
                                        }}
                                    >
                                        Durdur
                                    </button>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Leaderboard Table */}
            <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl overflow-hidden">
                <div className="p-6 border-b border-[var(--card-border)] flex justify-between items-center">
                    <h3 className="text-xl font-bold flex items-center gap-2">
                        <Trophy className="text-yellow-400" />
                        En İyi Traderlar
                    </h3>
                    <div className="relative">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
                        <input
                            type="text"
                            placeholder="Trader ara..."
                            className="bg-binance-black border border-gray-700 rounded-lg pl-9 pr-4 py-2 text-sm focus:border-binance-yellow outline-none"
                        />
                    </div>
                </div>

                <div className="overflow-x-auto">
                    <table className="w-full">
                        <thead className="bg-binance-black/50 text-xs uppercase text-[var(--muted)]">
                            <tr>
                                <th className="px-6 py-4 text-left">Trader</th>
                                <th className="px-6 py-4 text-right">ROI (Toplam)</th>
                                <th className="px-6 py-4 text-center">Takipçi</th>
                                <th className="px-6 py-4 text-center">Başarı Ücreti</th>
                                <th className="px-6 py-4 text-right">İşlem</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-[var(--card-border)]">
                            {leaders.map((leader) => (
                                <tr key={leader.user_id} className="hover:bg-white/5 transition-colors">
                                    <td className="px-6 py-4">
                                        <div className="flex items-center gap-3">
                                            <div className="w-10 h-10 rounded-full bg-gradient-to-br from-yellow-500 to-orange-500 flex items-center justify-center font-bold text-black text-lg">
                                                {leader.slug[0].toUpperCase()}
                                            </div>
                                            <div>
                                                <p className="font-bold">{leader.slug}</p>
                                                <p className="text-xs text-[var(--muted)] max-w-[200px] truncate">{leader.bio}</p>
                                            </div>
                                        </div>
                                    </td>
                                    <td className={`px-6 py-4 text-right font-bold ${leader.total_pnl_pct >= 0 ? 'text-binance-green' : 'text-binance-red'}`}>
                                        %{leader.total_pnl_pct}
                                    </td>
                                    <td className="px-6 py-4 text-center">
                                        <div className="flex items-center justify-center gap-1">
                                            <Users size={14} className="text-[var(--muted)]" />
                                            {leader.followers_count}
                                        </div>
                                    </td>
                                    <td className="px-6 py-4 text-center text-sm">
                                        %{leader.success_fee_pct}
                                    </td>
                                    <td className="px-6 py-4 text-right">
                                        {myPortfolio.some(p => p.leader_slug === leader.slug) ? (
                                            <button disabled className="px-4 py-2 bg-gray-700 text-gray-400 rounded-lg text-sm flex items-center gap-2 ml-auto cursor-not-allowed">
                                                <CheckCircle size={16} />
                                                Takip Ediliyor
                                            </button>
                                        ) : (
                                            <button
                                                onClick={() => setSelectedLeader(leader)}
                                                className="px-4 py-2 bg-binance-yellow hover:bg-yellow-400 text-black font-bold rounded-lg text-sm flex items-center gap-2 ml-auto transition-all"
                                            >
                                                <Copy size={16} />
                                                Kopyala
                                            </button>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>

            {/* Copy Modal */}
            {selectedLeader && (
                <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                    <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-2xl w-full max-w-md overflow-hidden shadow-2xl">
                        <div className="p-6 border-b border-[var(--card-border)]">
                            <h3 className="text-xl font-bold flex items-center gap-2">
                                <PlayCircle className="text-binance-yellow" />
                                Kopyalama Ayarları
                            </h3>
                            <p className="text-sm text-[var(--muted)] mt-1">
                                <span className="font-bold text-white">{selectedLeader.slug}</span> adlı traderı kopyalıyorsunuz.
                            </p>
                        </div>

                        <div className="p-6 space-y-4">
                            <div>
                                <label className="block text-sm font-medium mb-2">Ayırmak İstediğiniz Tutar ($)</label>
                                <input
                                    type="number"
                                    value={copyAmount}
                                    onChange={(e) => setCopyAmount(Number(e.target.value))}
                                    className="w-full bg-binance-black border border-gray-700 rounded-lg p-3 focus:border-binance-yellow outline-none text-lg"
                                />
                                <p className="text-xs text-[var(--muted)] mt-2 flex items-start gap-1">
                                    <AlertCircle size={12} className="mt-0.5" />
                                    Bu tutar Sanal Bakiyenizden rezerve edilecek ve bu traderın işlemleri için kullanılacaktır.
                                </p>
                            </div>

                            <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-3 text-sm text-blue-200">
                                <strong>Strateji:</strong> Traderın her işlemine, ayırdığınız tutarın %10'u ile girilecektir.
                            </div>
                        </div>

                        <div className="p-6 border-t border-[var(--card-border)] flex gap-3">
                            <button
                                onClick={() => setSelectedLeader(null)}
                                className="flex-1 py-3 bg-gray-700 hover:bg-gray-600 rounded-lg font-medium transition-colors"
                            >
                                İptal
                            </button>
                            <button
                                onClick={handleCopy}
                                disabled={isCopying}
                                className="flex-1 py-3 bg-binance-yellow hover:bg-yellow-400 text-black font-bold rounded-lg transition-colors flex items-center justify-center gap-2"
                            >
                                {isCopying ? "İşleniyor..." : "Kopyalamayı Başlat"}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
