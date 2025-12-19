"use client";

import { useState, useEffect } from "react";
import { ChartComponent } from "@/components/ChartComponent";
import { useStore } from "@/store/useStore";
import { Activity, Bot, Settings, Loader2 } from "lucide-react";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

interface FuturesViewProps {
    tradingMode: "auto" | "manual";
    selectedCoin: string;
    setSelectedCoin: (coin: string) => void;
    chartData: any[];
    tickers: any;
    prices: any;
    portfolio: any;
    COINS: any[];
    token: string | null;
    paperMode: "PAPER" | "LIVE";
}

export const FuturesView = ({
    tradingMode,
    selectedCoin,
    setSelectedCoin,
    chartData,
    tickers,
    prices: propPrices,
    portfolio,
    COINS,
    token,
    paperMode
}: FuturesViewProps) => {
    // ✅ Use Store for Real-time Data
    const { dataVersion, positions, prices: storePrices } = useStore();
    const { sendCommand, connected } = useBackendWebSocket();

    // Prefer store prices over props for better realtime sync
    const currentPrice = Number(storePrices?.[selectedCoin] || propPrices?.[selectedCoin] || 0);

    const [leverage, setLeverage] = useState(10);
    const [marginMode, setMarginMode] = useState<"cross" | "isolated">("cross");
    const [orderType, setOrderType] = useState<"limit" | "market">("market");
    const [quantity, setQuantity] = useState("");
    const [isLoading, setIsLoading] = useState(false);

    // Calculate max quantity
    const maxQty = currentPrice > 0 ? ((Number(portfolio?.balance) || 0) * leverage) / currentPrice : 0;
    const priceChangePercent = Number(tickers?.[selectedCoin]?.priceChangePercent) || 0;

    // Handle Order via WebSocket
    const handleOrder = async (side: string) => {
        if (!token) {
            alert("Oturum açmanız gerekiyor");
            return;
        }
        if (!connected) {
            alert("WebSocket bağlantısı yok, lütfen bekleyin");
            return;
        }
        if (!quantity || parseFloat(quantity) <= 0) {
            alert("Lütfen geçerli bir miktar girin");
            return;
        }

        setIsLoading(true);
        try {
            const payload: any = {
                symbol: selectedCoin,
                side: side,
                quantity: parseFloat(quantity),
                order_type: orderType === "limit" ? "LIMIT" : "MARKET",
                market_type: "futures",
                margin_type: marginMode === "cross" ? "CROSS" : "ISOLATED",
                leverage: leverage
            };

            const commandType = paperMode === 'LIVE' ? "PLACE_ORDER" : "OPEN_POSITION";

            const result = await sendCommand(commandType, payload);

            if (!result) throw new Error("İşlem sonucu alınamadı");
            setQuantity("");

        } catch (e: any) {
            console.error("[Futures Widget] Order error:", e);
            alert("Hata: " + (e.message || "İşlem başarısız"));
        } finally {
            setIsLoading(false);
        }
    };

    // Handle Close via WebSocket
    const handleClose = async (symbol: string) => {
        if (!confirm(`${symbol} pozisyonunu kapatmak istiyor musunuz?`)) return;
        if (!token) return;

        try {
            if (paperMode === "LIVE") {
                alert("Canlı modda pozisyon kapama işlemini emir panelinden veya Binance'den yapınız.");
                return;
            }

            await sendCommand("CLOSE_POSITION", { symbol });
        } catch (e: any) {
            console.error("[Futures Widget] Close position error:", e);
            alert("Kapatma hatası: " + e.message);
        }
    };

    return (
        <div className="grid grid-cols-12 gap-4">
            {/* LEFT PANEL: TRADING / BOT CONTROLS */}
            <div className="col-span-12 lg:col-span-3 space-y-4">

                {/* 1. FUTURES SETTINGS CARD */}
                <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-4">
                    <h3 className="text-xs font-bold text-gray-400 uppercase mb-3 flex items-center justify-between">
                        <span>Kaldıraç & Mod</span>
                        <Settings size={14} className="cursor-pointer hover:text-white" />
                    </h3>

                    {/* Mode Switcher */}
                    <div className="flex bg-black/40 rounded-lg p-1 mb-4">
                        <button onClick={() => setMarginMode("cross")} className={`flex-1 py-1.5 text-xs font-bold rounded ${marginMode === "cross" ? "bg-binance-gray text-white" : "text-gray-500 hover:text-gray-300"}`}>
                            CROSS
                        </button>
                        <button onClick={() => setMarginMode("isolated")} className={`flex-1 py-1.5 text-xs font-bold rounded ${marginMode === "isolated" ? "bg-binance-gray text-white" : "text-gray-500 hover:text-gray-300"}`}>
                            ISOLATED
                        </button>
                    </div>

                    {/* Leverage Slider */}
                    <div className="space-y-2">
                        <div className="flex justify-between text-xs">
                            <span className="text-gray-400">Kaldıraç</span>
                            <span className="font-bold text-binance-yellow">{leverage}x</span>
                        </div>
                        <input
                            type="range" min="1" max="125" value={leverage}
                            onChange={(e) => setLeverage(parseInt(e.target.value))}
                            className="w-full h-1.5 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-binance-yellow"
                        />
                        <div className="flex justify-between text-[10px] text-gray-600 font-mono">
                            <span>1x</span><span>20x</span><span>50x</span><span>100x</span><span>125x</span>
                        </div>
                    </div>
                </div>

                {/* 2. TRADING FORM (MANUAL) */}
                {tradingMode === "manual" ? (
                    <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-5">
                        <div className="flex bg-black/40 rounded-lg p-1 mb-4">
                            <button onClick={() => setOrderType("limit")} className={`flex-1 py-1.5 text-xs font-bold rounded ${orderType === "limit" ? "bg-binance-gray text-white" : "text-gray-500"}`}>LIMIT</button>
                            <button onClick={() => setOrderType("market")} className={`flex-1 py-1.5 text-xs font-bold rounded ${orderType === "market" ? "bg-binance-gray text-white" : "text-gray-500"}`}>MARKET</button>
                        </div>

                        <div className="space-y-3">
                            <div>
                                <label className="text-xs text-gray-500 block mb-1">Fiyat (USDT)</label>
                                <input
                                    type="text"
                                    disabled={orderType === "market"}
                                    value={orderType === "market" ? "Piyasa Fiyatı" : ""}
                                    placeholder={currentPrice.toLocaleString()}
                                    className="w-full bg-binance-black border border-gray-700 rounded-lg px-3 py-2 text-sm font-mono text-gray-300"
                                />
                            </div>
                            <div>
                                <label className="text-xs text-gray-500 block mb-1">Miktar ({selectedCoin.replace("USDT", "")})</label>
                                <div className="relative">
                                    <input
                                        type="number"
                                        value={quantity}
                                        onChange={(e) => setQuantity(e.target.value)}
                                        placeholder={`Max: ${maxQty.toFixed(4)}`}
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-3 py-2 text-sm font-mono text-white"
                                    />
                                </div>
                            </div>

                            <div className="pt-2">
                                <label className="flex items-center gap-2 text-xs text-gray-400 mb-2 cursor-pointer">
                                    <input type="checkbox" className="rounded bg-binance-black border-gray-700" />
                                    TP / SL Ekle
                                </label>
                            </div>

                            <div className="grid grid-cols-2 gap-2 pt-2">
                                <button
                                    onClick={() => handleOrder("BUY")}
                                    disabled={isLoading}
                                    className="py-3 bg-trade-green hover:bg-trade-green/90 text-white font-bold rounded-lg text-sm flex flex-col items-center justify-center disabled:opacity-50"
                                >
                                    {isLoading ? <Loader2 className="animate-spin" size={16} /> : (
                                        <><span>UZUN AÇ</span><span className="text-[10px] opacity-70">LONG</span></>
                                    )}
                                </button>
                                <button
                                    onClick={() => handleOrder("SELL")}
                                    disabled={isLoading}
                                    className="py-3 bg-trade-red hover:bg-trade-red/90 text-white font-bold rounded-lg text-sm flex flex-col items-center justify-center disabled:opacity-50"
                                >
                                    {isLoading ? <Loader2 className="animate-spin" size={16} /> : (
                                        <><span>KISA AÇ</span><span className="text-[10px] opacity-70">SHORT</span></>
                                    )}
                                </button>
                            </div>

                            <div className="flex justify-between text-xs text-gray-500 mt-2">
                                <span>Maliyet: {currentPrice && quantity ? ((currentPrice * parseFloat(quantity)) / leverage).toFixed(2) : '0.00'} USDT</span>
                                <span>Kaldıraç: {leverage}x</span>
                            </div>
                        </div>
                    </div>
                ) : (
                    // AUTO MODE (BOT)
                    <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-5 relative overflow-hidden">
                        <div className="absolute top-0 right-0 bg-binance-yellow text-black text-[10px] font-bold px-2 py-1 rounded-bl-lg">AI MODE</div>
                        <h3 className="font-bold text-sm mb-4 flex items-center gap-2"><Bot size={16} className="text-binance-yellow" /> Futures Bot</h3>
                        <p className="text-xs text-gray-400 mb-4">Yapay zeka piyasa rejimine göre otomatik pozisyon açıp kapatacaktır.</p>
                        <button className="w-full py-3 bg-binance-yellow hover:bg-yellow-400 text-black font-bold rounded-lg text-sm">
                            BOTU BAŞLAT
                        </button>
                    </div>
                )}
            </div>

            {/* MIDDLE PANEL: CHART */}
            <div className="col-span-12 lg:col-span-6 space-y-4">
                <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-4">
                    <div className="flex justify-between items-center mb-3">
                        <div>
                            <h2 className="text-xl font-bold flex items-center gap-2">
                                {selectedCoin} <span className="text-binance-yellow text-xs px-1.5 py-0.5 rounded border border-binance-yellow">PERP</span>
                            </h2>
                            <span className={`text-2xl font-mono font-bold ${priceChangePercent >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>
                                ${currentPrice.toLocaleString()}
                            </span>
                        </div>
                    </div>
                    <div className="h-[450px] relative">
                        <ChartComponent
                            symbol={selectedCoin}
                            data={chartData}
                            height={450}
                        />
                    </div>
                </div>

                {/* POSITIONS TABLE */}
                <div className="bg-binance-gray/30 border border-binance-gray rounded-xl overflow-hidden min-h-[200px]">
                    <div className="flex items-center gap-4 px-4 py-3 border-b border-binance-gray/50 text-sm font-bold">
                        <button className="text-white border-b-2 border-binance-yellow pb-3 -mb-3.5">Pozisyonlar ({positions ? Object.values(positions).length : 0})</button>
                    </div>
                    <div className="p-0 overflow-x-auto">
                        <table className="w-full text-sm text-left">
                            <thead className="text-xs text-gray-500 uppercase bg-black/20">
                                <tr>
                                    <th className="px-3 py-2">Sembol</th>
                                    <th className="px-3 py-2">Boyut</th>
                                    <th className="px-3 py-2">Giriş</th>
                                    <th className="px-3 py-2">Mark</th>
                                    <th className="px-3 py-2">Liq.</th>
                                    <th className="px-3 py-2">PNL (ROE%)</th>
                                    <th className="px-3 py-2 text-right">İşlem</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-800">
                                {positions && Object.values(positions).map((pos: any, i) => (
                                    <tr key={i} className="hover:bg-white/5">
                                        <td className="px-3 py-3 font-bold flex items-center gap-1">
                                            <span className={`w-1 h-4 rounded-full ${pos.side === "BUY" ? "bg-trade-green" : "bg-trade-red"}`}></span>
                                            {pos.symbol} <span className="text-[10px] text-gray-400 bg-gray-800 px-1 rounded ml-1">{pos.leverage || 1}x</span>
                                        </td>
                                        <td className={`px-3 py-3 font-mono ${pos.side === "BUY" ? "text-trade-green" : "text-trade-red"}`}>
                                            {pos.quantity}
                                        </td>
                                        <td className="px-3 py-3 font-mono text-gray-300">{Number(pos.entry_price).toLocaleString()}</td>
                                        <td className="px-3 py-3 font-mono text-white">{Number(pos.current_price || storePrices?.[pos.symbol] || 0).toLocaleString()}</td>
                                        <td className="px-3 py-3 font-mono text-orange-400">{Number(pos.liquidation_price || 0) > 0 ? Number(pos.liquidation_price).toLocaleString() : '-'}</td>
                                        <td className={`px-3 py-3 font-mono font-bold ${Number(pos.unrealized_pnl) >= 0 ? "text-trade-green" : "text-trade-red"}`}>
                                            {Number(pos.unrealized_pnl).toFixed(2)} ({Number(pos.unrealized_pnl_pct).toFixed(2)}%)
                                        </td>
                                        <td className="px-3 py-3 text-right">
                                            <button
                                                onClick={() => handleClose(pos.symbol)}
                                                className="text-[10px] bg-binance-gray hover:bg-gray-600 px-2 py-1 rounded border border-gray-600 transition-colors"
                                            >
                                                Kapat
                                            </button>
                                        </td>
                                    </tr>
                                ))}
                                {(!positions || Object.keys(positions).length === 0) && (
                                    <tr>
                                        <td colSpan={7} className="text-center py-8 text-gray-500">Açık pozisyon yok</td>
                                    </tr>
                                )}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>

            {/* RIGHT PANEL: ORDER BOOK (Placeholder) */}
            <div className="col-span-12 lg:col-span-3 space-y-4">
                <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-4 h-[600px] flex flex-col">
                    <h3 className="text-sm font-bold mb-3 border-b border-gray-700 pb-2">Emir Defteri</h3>
                    <div className="flex-1 overflow-hidden relative opacity-50">
                        {/* Orderbook Placeholder */}
                        <div className="absolute inset-0 flex items-center justify-center text-center">
                            <p className="text-xs text-gray-500">Canlı veriler için<br />bağlantı bekleniyor...</p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};
