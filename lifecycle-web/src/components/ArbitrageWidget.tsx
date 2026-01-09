
"use client";

import { useState, useEffect } from "react";
import { ArrowRight, RefreshCw, Zap, TrendingUp, CheckCircle } from "lucide-react";

interface ArbOpportunity {
    id: string;
    symbol: string;
    buy_exchange: string;
    sell_exchange: string;
    buy_price: number;
    sell_price: number;
    spread_pct: number;
    estimated_profit: number;
}

import { useToast } from "@/providers/ToastProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

export const ArbitrageWidget = () => {
    const [opportunities, setOpportunities] = useState<ArbOpportunity[]>([]);
    const [loading, setLoading] = useState(false);
    const [executingId, setExecutingId] = useState<string | null>(null);
    const { showToast } = useToast();
    const { lastMessage, sendCommand } = useBackendWebSocket();

    const scanMarket = async () => {
        setLoading(true);
        try {
            // Refactored to WebSocket
            // Note: SCAN_ARBITRAGE returns mapped opportunities
            const data = await sendCommand<ArbOpportunity[]>("SCAN_ARBITRAGE", {});

            if (data) {
                setOpportunities(data);
            } else {
                showToast("Fırsat bulunamadı (WS)", "info");
            }

        } catch (e) {
            // console.error("Arbitrage Scan Failed", e);

            showToast("Tarama hatası oluştu", "error");
        } finally {
            setLoading(false);
        }
    };

    const executeTrade = async (opp: ArbOpportunity) => {
        setExecutingId(opp.id);
        try {
            // Refactored to WebSocket
            await sendCommand("EXECUTE_ARBITRAGE", { opportunity_id: opp.id });

            // Remove executed opportunity or mark as done
            setOpportunities(prev => prev.filter(o => o.id !== opp.id));
            showToast(`✅ Arbitrage Executed for ${opp.symbol}! Profit: $${opp.estimated_profit}`, "success");
        } catch (e) {
            showToast("İşlem Başarısız", "error");
        } finally {
            setExecutingId(null);
        }
    };

    useEffect(() => {
        scanMarket();
    }, []);

    // Real-time updates
    useEffect(() => {
        if (lastMessage) {
            try {
                const msg = JSON.parse(lastMessage.data);
                if (msg.type === "ARBITRAGE_UPDATE") {
                    setOpportunities(msg.data);
                    showToast("⚡ Yeni Arbitraj Fırsatı Bulundu!", "success");
                }
            } catch (parseError) {
                // Ignore parse errors for non-JSON messages
            }
        }
    }, [lastMessage, showToast]);

    return (
        <div className="h-full bg-binance-gray/30 border border-binance-gray rounded-xl p-4 flex flex-col">
            <div className="flex justify-between items-center mb-4">
                <div className="flex items-center gap-2">
                    <TrendingUp className="text-trade-green" />
                    <h2 className="text-lg font-bold text-white">Cross-Exchange Arbitraj</h2>
                </div>
                <button
                    onClick={scanMarket}
                    disabled={loading}
                    className="p-2 bg-binance-yellow/20 text-binance-yellow rounded hover:bg-binance-yellow/30 transition-colors disabled:opacity-50"
                >
                    <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
                </button>
            </div>

            <div className="flex-1 overflow-y-auto space-y-3 custom-scrollbar">
                {opportunities.length === 0 && !loading && (
                    <div className="text-center py-10 text-gray-500">
                        <p>Fırsat bulunamadı.</p>
                        <p className="text-xs mt-1">Otomatik tarama devam ediyor...</p>
                    </div>
                )}

                {opportunities.map(opp => (
                    <div key={opp.id} className="bg-binance-black/60 border border-white/5 p-3 rounded-lg flex justify-between items-center group hover:border-trade-green/50 transition-colors">
                        <div>
                            <div className="flex items-center gap-2">
                                <span className="font-bold text-white">{opp.symbol}</span>
                                <span className="text-xs bg-trade-green/20 text-trade-green px-1 rounded">+{opp.spread_pct.toFixed(2)}%</span>
                            </div>
                            <div className="text-xs text-gray-400 mt-1 flex items-center gap-1">
                                <span className="text-white">{opp.buy_exchange}</span>
                                <ArrowRight size={10} />
                                <span className="text-white">{opp.sell_exchange}</span>
                            </div>
                        </div>

                        <div className="text-right">
                            <p className="text-sm font-bold text-trade-green">+${opp.estimated_profit.toFixed(2)}</p>
                            <button
                                onClick={() => executeTrade(opp)}
                                disabled={executingId === opp.id}
                                className="mt-1 text-[10px] bg-trade-green text-black px-3 py-1 rounded font-bold hover:bg-green-400 transition-colors disabled:opacity-50 flex items-center gap-1"
                            >
                                {executingId === opp.id ? "İşleniyor..." : "EXECUTE"}
                                {executingId !== opp.id && <Zap size={10} />}
                            </button>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
};
