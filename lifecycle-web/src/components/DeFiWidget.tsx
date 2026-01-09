"use client";

import { useState, useEffect } from "react";
import { Coins, ArrowRightLeft, Percent, Loader2 } from "lucide-react";

interface YieldOpportunity {
    protocol: string;
    chain: string;
    asset?: string;
    pool?: string;
    apy_pct: number;
    tvl: string;
}

import { useToast } from "@/providers/ToastProvider";

import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

export const DeFiWidget = () => {
    const [yields, setYields] = useState<YieldOpportunity[]>([]);
    const [loading, setLoading] = useState(false);
    const [swapForm, setSwapForm] = useState({
        chain: "ETHEREUM",
        token_in: "USDT",
        token_out: "ETH",
        amount: 1000
    });
    const [quote, setQuote] = useState<any>(null);
    const { showToast } = useToast();
    const { lastMessage, sendCommand } = useBackendWebSocket();

    const fetchYields = async () => {
        try {
            // Refactored to WebSocket
            const data = await sendCommand<YieldOpportunity[]>("GET_DEFI_YIELDS", {});
            if (data) setYields(data);
        } catch (e) {
            // console.error("DeFi Yields Fetch Failed", e);

        }
    };

    const getQuote = async () => {
        setLoading(true);
        try {
            // Refactored to WebSocket
            const data = await sendCommand("GET_DEFI_QUOTE", swapForm);

            setQuote(data);
            showToast("Fiyat teklifi alındı", "success");
        } catch (e) {
            // console.error("Quote Failed", e);

            showToast("Fiyat alınamadı", "error");
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchYields();
    }, []);

    // Real-time updates
    useEffect(() => {
        if (lastMessage) {
            try {
                const msg = JSON.parse(lastMessage.data);
                if (msg.type === "DEFI_UPDATE") {
                    setYields(msg.data);
                }
            } catch (e) {
                  // console.error("Error:", error); // Auto-added error handling
                // Ignore parse errors
            }
        }
    }, [lastMessage]);

    return (
        <div className="h-full bg-gradient-to-br from-purple-900/20 to-black border border-purple-500/30 rounded-xl p-4 flex flex-col">
            <div className="flex items-center gap-2 mb-4">
                <Coins className="text-purple-400" />
                <h2 className="text-lg font-bold text-white">DeFi & Yield</h2>
            </div>

            {/* Swap Section */}
            <div className="bg-black/40 border border-white/10 rounded-lg p-3 mb-4">
                <div className="flex items-center justify-between mb-3">
                    <span className="text-xs text-gray-400 font-bold">SWAP</span>
                    <ArrowRightLeft size={14} className="text-purple-400" />
                </div>

                <div className="grid grid-cols-2 gap-2 mb-3">
                    <div>
                        <label className="text-[10px] text-gray-500">From</label>
                        <select
                            value={swapForm.token_in}
                            onChange={e => setSwapForm(prev => ({ ...prev, token_in: e.target.value }))}
                            className="w-full bg-binance-gray border border-white/10 rounded p-2 text-sm text-white"
                        >
                            <option value="USDT">USDT</option>
                            <option value="ETH">ETH</option>
                            <option value="BNB">BNB</option>
                        </select>
                    </div>
                    <div>
                        <label className="text-[10px] text-gray-500">To</label>
                        <select
                            value={swapForm.token_out}
                            onChange={e => setSwapForm(prev => ({ ...prev, token_out: e.target.value }))}
                            className="w-full bg-binance-gray border border-white/10 rounded p-2 text-sm text-white"
                        >
                            <option value="ETH">ETH</option>
                            <option value="USDT">USDT</option>
                            <option value="BTC">BTC</option>
                        </select>
                    </div>
                </div>

                <input
                    type="number"
                    value={swapForm.amount}
                    onChange={e => setSwapForm(prev => ({ ...prev, amount: Number(e.target.value) }))}
                    className="w-full bg-binance-gray border border-white/10 rounded p-2 text-sm text-white mb-3"
                    placeholder="Miktar"
                />

                <button
                    onClick={getQuote}
                    disabled={loading}
                    className="w-full bg-purple-600 hover:bg-purple-500 text-white py-2 rounded font-bold text-sm transition-colors disabled:opacity-50"
                >
                    {loading ? <Loader2 className="animate-spin mx-auto" size={16} /> : "Fiyat Al"}
                </button>

                {quote && (
                    <div className="mt-3 p-2 bg-purple-500/10 border border-purple-500/30 rounded text-xs">
                        <p className="text-gray-400">DEX: <span className="text-white">{quote.dex}</span></p>
                        <p className="text-gray-400">Alacağınız: <span className="text-purple-300 font-bold">{quote.amount_out?.toFixed(6)} {swapForm.token_out}</span></p>
                        <p className="text-gray-400">Gas: <span className="text-white">${quote.gas_fee}</span></p>
                    </div>
                )}
            </div>

            {/* Yield Farming */}
            <div className="flex-1 overflow-y-auto space-y-2 custom-scrollbar">
                <span className="text-xs text-gray-400 font-bold flex items-center gap-1">
                    <Percent size={12} /> EN İYİ GETIRI
                </span>

                {yields.map((y, i) => (
                    <div key={i} className="bg-black/30 border border-white/5 p-2 rounded flex justify-between items-center">
                        <div>
                            <p className="text-sm font-bold text-white">{y.protocol}</p>
                            <p className="text-[10px] text-gray-500">{y.chain} • {y.pool || y.asset}</p>
                        </div>
                        <div className="text-right">
                            <p className="text-sm font-bold text-trade-green">{y.apy_pct}% APY</p>
                            <p className="text-[10px] text-gray-500">TVL: {y.tvl}</p>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
};
