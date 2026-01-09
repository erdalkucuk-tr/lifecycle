"use client";

import { useState, useCallback } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useRealtime } from "@/hooks/useRealtime";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { ShoppingBag, Star, Download, ShieldCheck, Code, UploadCloud, Search, DollarSign } from "lucide-react";

interface StrategyItem {
    id: string;
    name: string;
    description: string;
    price: number;
    author_id: string;
    is_verified: boolean;
    backtest_metrics?: {
        win_rate: number;
        return: number;
        sharpe: number;
    };
    downloads: number;
}

export default function MarketplaceDashboard() {
    const { token } = useAuth();
    const { sendCommand } = useBackendWebSocket();
    const [strategies, setStrategies] = useState<StrategyItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState<"browse" | "publish">("browse");

    // Publish Form State
    const [pubName, setPubName] = useState("");
    const [pubDesc, setPubDesc] = useState("");
    const [pubPrice, setPubPrice] = useState(0);
    const [pubCode, setPubCode] = useState("");
    const [publishing, setPublishing] = useState(false);

    const fetchStrategies = useCallback(async () => {
        if (!token) return;
        setLoading(true);
        try {
            // Refactored to WebSocket
            const data = await sendCommand<StrategyItem[]>("GET_MARKETPLACE_STRATEGIES", {});
            if (data) setStrategies(data);
        } catch (error) {
            // console.error(error);

        } finally {
            setLoading(false);
        }
    }, [token, sendCommand]);

    // Real-time updates with WebSocket
    useRealtime(fetchStrategies, { listenToData: true });

    const handlePublish = async (e: React.FormEvent) => {
        e.preventDefault();
        setPublishing(true);
        try {
            // Refactored to WebSocket
            await sendCommand("PUBLISH_STRATEGY", {
                name: pubName,
                description: pubDesc,
                price: Number(pubPrice),
                code_content: pubCode
            });

            alert("Strateji başarıyla yayınlandı ve doğrulamaya gönderildi!");
            setActiveTab("browse");
            fetchStrategies();
            setPubName(""); setPubDesc(""); setPubCode("");
        } catch (error: any) {
            // console.error(error);

            const errMsg = error.message || "Yayınlanamadı";
            alert("Hata: " + errMsg);
        } finally {
            setPublishing(false);
        }
    };

    const handlePurchase = async (stratId: string) => {
        if (!confirm("Bu stratejiyi kütüphanenize eklemek istiyor musunuz?")) return;
        try {
            // Refactored to WebSocket
            await sendCommand("PURCHASE_STRATEGY", { strategy_id: stratId });

            alert("Strateji başarıyla eklendi!");
            fetchStrategies(); // Refresh download count
        } catch (error: any) {
            // console.error(error);

            const errMsg = error.message || "İşlem başarısız";
            alert("Hata: " + errMsg);
        }
    };

    if (loading && strategies.length === 0) return <div className="p-8 text-center text-[var(--muted)]">Yükleniyor...</div>;

    return (
        <div className="space-y-6">
            {/* Tabs */}
            <div className="flex gap-4 border-b border-[var(--card-border)] pb-2">
                <button
                    onClick={() => setActiveTab("browse")}
                    className={`px-4 py-2 text-sm font-bold flex items-center gap-2 border-b-2 transition-colors ${activeTab === "browse" ? "border-binance-yellow text-binance-yellow" : "border-transparent text-[var(--muted)] hover:text-white"}`}
                >
                    <ShoppingBag size={18} />
                    Mağaza
                </button>
                <button
                    onClick={() => setActiveTab("publish")}
                    className={`px-4 py-2 text-sm font-bold flex items-center gap-2 border-b-2 transition-colors ${activeTab === "publish" ? "border-binance-yellow text-binance-yellow" : "border-transparent text-[var(--muted)] hover:text-white"}`}
                >
                    <UploadCloud size={18} />
                    Strateji Yayınla
                </button>
            </div>

            {/* BROWSE TAB */}
            {activeTab === "browse" && (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {strategies.map((strat) => (
                        <div key={strat.id} className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl overflow-hidden hover:border-gray-600 transition-all flex flex-col">
                            <div className="p-6 flex-1">
                                <div className="flex justify-between items-start mb-4">
                                    <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${strat.price > 0 ? 'bg-orange-500/20 text-orange-500' : 'bg-green-500/20 text-green-500'}`}>
                                        <Code size={20} />
                                    </div>
                                    <span className={`px-2 py-1 rounded text-xs font-bold ${strat.is_verified ? 'bg-blue-500/20 text-blue-400' : 'bg-gray-700 text-gray-400'}`}>
                                        {strat.is_verified ? 'Verified' : 'Unverified'}
                                    </span>
                                </div>
                                <h3 className="text-lg font-bold mb-1">{strat.name}</h3>
                                <p className="text-sm text-[var(--muted)] mb-4 line-clamp-2">{strat.description}</p>

                                {/* Metrics */}
                                {strat.backtest_metrics && (
                                    <div className="grid grid-cols-3 gap-2 py-3 border-t border-[var(--card-border)] mb-4">
                                        <div className="text-center">
                                            <p className="text-xs text-[var(--muted)]">Win Rate</p>
                                            <p className="font-bold text-green-400">%{strat.backtest_metrics.win_rate.toFixed(1)}</p>
                                        </div>
                                        <div className="text-center border-l border-[var(--card-border)]">
                                            <p className="text-xs text-[var(--muted)]">Return</p>
                                            <p className="font-bold text-binance-yellow">%{strat.backtest_metrics.return.toFixed(1)}</p>
                                        </div>
                                        <div className="text-center border-l border-[var(--card-border)]">
                                            <p className="text-xs text-[var(--muted)]">Sharpe</p>
                                            <p className="font-bold">{strat.backtest_metrics.sharpe.toFixed(2)}</p>
                                        </div>
                                    </div>
                                )}
                            </div>

                            <div className="bg-binance-black/30 p-4 border-t border-[var(--card-border)] flex items-center justify-between">
                                <div className="text-lg font-bold">
                                    {strat.price > 0 ? `$${strat.price}` : 'Ücretsiz'}
                                </div>
                                <button
                                    onClick={() => handlePurchase(strat.id)}
                                    className="px-4 py-2 bg-binance-yellow hover:bg-yellow-400 text-black font-bold rounded-lg text-sm flex items-center gap-2 transition-colors"
                                >
                                    <Download size={16} />
                                    {strat.price > 0 ? "Satın Al" : "İndir"}
                                    <span className="text-xs font-normal opacity-70">({strat.downloads})</span>
                                </button>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* PUBLISH TAB */}
            {activeTab === "publish" && (
                <div className="max-w-2xl mx-auto bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-8">
                    <h3 className="text-xl font-bold mb-6 flex items-center gap-2">
                        <UploadCloud className="text-binance-yellow" />
                        Yeni Strateji Yayınla
                    </h3>
                    <form onSubmit={handlePublish} className="space-y-4">
                        <div>
                            <label className="block text-sm text-[var(--muted)] mb-1">Strateji Adı</label>
                            <input
                                required
                                type="text"
                                value={pubName}
                                onChange={e => setPubName(e.target.value)}
                                className="w-full bg-binance-black border border-gray-700 rounded-lg p-3 focus:border-binance-yellow outline-none"
                                placeholder="Örn: Golden Cross V2"
                            />
                        </div>
                        <div>
                            <label className="block text-sm text-[var(--muted)] mb-1">Açıklama</label>
                            <textarea
                                required
                                value={pubDesc}
                                onChange={e => setPubDesc(e.target.value)}
                                className="w-full bg-binance-black border border-gray-700 rounded-lg p-3 h-24 focus:border-binance-yellow outline-none resize-none"
                                placeholder="Stratejinizin mantığını kısaca anlatın..."
                            />
                        </div>
                        <div>
                            <label className="block text-sm text-[var(--muted)] mb-1">Ücret ($)</label>
                            <input
                                type="number"
                                min="0" step="0.01"
                                value={pubPrice}
                                onChange={e => setPubPrice(Number(e.target.value))}
                                className="w-full bg-binance-black border border-gray-700 rounded-lg p-3 focus:border-binance-yellow outline-none"
                            />
                            <p className="text-xs text-[var(--muted)] mt-1">0 yaparsanız ücretsiz olur.</p>
                        </div>
                        <div>
                            <label className="block text-sm text-[var(--muted)] mb-1">Python Kodu</label>
                            <div className="relative">
                                <Code className="absolute left-3 top-3 text-gray-500 w-5 h-5" />
                                <textarea
                                    required
                                    value={pubCode}
                                    onChange={e => setPubCode(e.target.value)}
                                    className="w-full bg-binance-black border border-gray-700 rounded-lg pl-10 pr-3 py-3 h-48 focus:border-binance-yellow outline-none font-mono text-sm"
                                    placeholder="def strategy(data): ..."
                                />
                            </div>
                            <p className="text-xs text-[var(--muted)] mt-1 flex items-center gap-1">
                                <ShieldCheck size={12} className="text-green-500" />
                                Kodunuz otomatik olarak güvenlik taramasından geçirilecektir.
                            </p>
                        </div>

                        <button
                            type="submit"
                            disabled={publishing}
                            className="w-full py-3 bg-binance-yellow hover:bg-yellow-400 text-black font-bold rounded-lg transition-colors flex items-center justify-center gap-2 mt-4"
                        >
                            {publishing ? "Yayınlanıyor..." : "Yayınla"}
                        </button>
                    </form>
                </div>
            )}
        </div>
    );
}
