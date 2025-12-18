import { useState, useEffect, useMemo } from "react";
import { Activity, Loader2, Settings2, ShieldCheck, Zap, AlertTriangle, TrendingUp, TrendingDown } from "lucide-react";
import { useToast } from "@/providers/ToastProvider";
import { formatQuantity, formatPrice, formatBalance, formatPercentage } from "@/utils/formatting";

interface FuturesManualPanelProps {
    selectedCoin: string;
    currentPrice: number;
    paperMode: "PAPER" | "LIVE";
    token: string | null;
    balance?: number;
}

import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

/**
 * FuturesManualPanel - Manual futures trading panel with leverage support
 * 
 * Requirements: 4.1, 4.2, 4.3, 4.4
 * - 4.1: Execute leveraged order via WebSocket with specified leverage
 * - 4.2: Calculate realized PnL on close
 * - 4.3: Show leverage selector, margin, and liquidation price with 6 decimal places
 * - 4.4: Validate margin against usable balance (2/3 of total)
 */
export const FuturesManualPanel = ({ selectedCoin, currentPrice, paperMode, token, balance = 0 }: FuturesManualPanelProps) => {
    const { showToast } = useToast();
    const { sendCommand, connected } = useBackendWebSocket();
    const [amount, setAmount] = useState<number | string>("");
    const [price, setPrice] = useState<number | string>("");
    const [loading, setLoading] = useState(false);
    const [orderType, setOrderType] = useState<"MARKET" | "LIMIT">("MARKET");
    const [leverage, setLeverage] = useState(125); // Default 125x as per requirements
    const [marginType, setMarginType] = useState<"ISOLATED" | "CROSS">("ISOLATED");

    // Auto-fill price for Limit orders
    useEffect(() => {
        if (orderType === "LIMIT" && currentPrice && !price) {
            setPrice(currentPrice);
        }
    }, [orderType, currentPrice]);

    // Calculate margin, liquidation price, and position details
    // Requirements: 4.3 - Show margin and liquidation price with 6 decimal places
    const positionDetails = useMemo(() => {
        const numAmount = Number(amount) || 0;
        const numPrice = Number(price || currentPrice) || 0;
        
        if (numAmount <= 0 || numPrice <= 0 || leverage <= 0) {
            return {
                margin: 0,
                positionValue: 0,
                quantity: 0,
                liquidationPriceLong: 0,
                liquidationPriceShort: 0,
                distanceToLiqLong: 0,
                distanceToLiqShort: 0
            };
        }

        // Position Value = Amount (USDT input is the notional value)
        const positionValue = numAmount;
        
        // Margin = Position Value / Leverage
        const margin = positionValue / leverage;
        
        // Quantity = Position Value / Price
        const quantity = positionValue / numPrice;
        
        // Maintenance Margin Rate (simplified - Binance uses tiered rates)
        const MMR = 0.004; // 0.4%
        
        // Liquidation Price calculation
        // For LONG: Liquidation Price = Entry Price * (1 - 1/Leverage + MMR)
        // For SHORT: Liquidation Price = Entry Price * (1 + 1/Leverage - MMR)
        const liquidationPriceLong = numPrice * (1 - 1/leverage + MMR);
        const liquidationPriceShort = numPrice * (1 + 1/leverage - MMR);
        
        // Distance to liquidation (percentage)
        const distanceToLiqLong = ((numPrice - liquidationPriceLong) / numPrice) * 100;
        const distanceToLiqShort = ((liquidationPriceShort - numPrice) / numPrice) * 100;

        return {
            margin,
            positionValue,
            quantity,
            liquidationPriceLong,
            liquidationPriceShort,
            distanceToLiqLong,
            distanceToLiqShort
        };
    }, [amount, price, currentPrice, leverage]);

    // Calculate usable balance (2/3 of total) - Requirement 4.4
    const usableBalance = useMemo(() => {
        return (balance * 2) / 3;
    }, [balance]);

    // Check if margin exceeds usable balance
    const marginExceedsBalance = positionDetails.margin > usableBalance;

    const handleTrade = async (side: "BUY" | "SELL") => {
        if (!token) {
            showToast("Oturum açmanız gerekiyor", "error");
            return;
        }
        if (!connected) {
            showToast("WebSocket bağlantısı yok, lütfen bekleyin", "error");
            return;
        }
        if (!amount || Number(amount) <= 0) {
            showToast("Geçerli bir miktar girin", "error");
            return;
        }

        // Requirement 4.4: Validate margin against usable balance
        if (marginExceedsBalance) {
            showToast(`Yetersiz bakiye. Gerekli marjin: ${formatBalance(positionDetails.margin)} USDT, Kullanılabilir: ${formatBalance(usableBalance)} USDT`, "error");
            return;
        }

        setLoading(true);
        try {
            const numAmount = Number(amount);
            const numPrice = Number(price || currentPrice);

            // Quantity calculation for Futures
            // User inputs Position Size (Notional Value) in USDT
            // Quantity = Position Size / Price
            const quantity = numAmount / numPrice;

            // Requirement 4.1: Execute leveraged order via WebSocket with specified leverage
            const payload = {
                symbol: selectedCoin,
                side: side,
                quantity: quantity,
                price: orderType === 'LIMIT' ? numPrice : undefined,
                order_type: orderType,
                leverage: leverage,
                margin_type: marginType,
                market_type: "FUTURES", // Explicitly set market type

                // Optional SL/TP (could add inputs for these later)
                stop_loss: undefined,
                take_profit: undefined
            };

            const commandType = paperMode === 'LIVE' ? "PLACE_ORDER" : "OPEN_POSITION";

            // WebSocket Command
            const result = await sendCommand(commandType, payload);

            if (!result) throw new Error("İşlem sonucu alınamadı");

            showToast(`✅ [${paperMode}] ${side === 'BUY' ? 'LONG' : 'SHORT'} Pozisyonu Açıldı! Kaldıraç: ${leverage}x`, "success");
            setAmount("");
        } catch (e: any) {
            console.error(e);
            showToast(e.message || "İşlem Hatası", "error");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-5">
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-bold flex items-center gap-2">
                    <Zap className="text-binance-yellow" />Vadeli İşlem
                    <span className={`text-[10px] px-2 py-0.5 rounded ${paperMode === "LIVE" ? "bg-red-500/20 text-red-500" : "bg-green-500/20 text-green-500"}`}>
                        {paperMode === "LIVE" ? "CANLI FUTURES" : "PAPER FUTURES"}
                    </span>
                </h2>
                <Settings2 size={16} className="text-gray-500 cursor-pointer hover:text-white" />
            </div>

            <div className="space-y-4">
                {/* Margin & Leverage */}
                <div className="flex gap-2">
                    <div className="flex-1 bg-black/40 p-1 rounded-lg flex items-center">
                        {["ISOLATED", "CROSS"].map(m => (
                            <button
                                key={m}
                                onClick={() => setMarginType(m as any)}
                                className={`flex-1 py-1 text-[10px] font-bold rounded transition-colors ${marginType === m ? "bg-binance-gray text-white" : "text-gray-500"}`}
                            >
                                {m === "ISOLATED" ? "İZOLE" : "ÇAPRAZ"}
                            </button>
                        ))}
                    </div>
                    <div className="flex-1 bg-black/40 px-2 rounded-lg flex items-center justify-between">
                        <span className="text-xs text-gray-400">Kaldıraç</span>
                        <input
                            type="number"
                            min="1"
                            max="125"
                            value={leverage}
                            onChange={(e) => setLeverage(Math.min(125, Math.max(1, parseInt(e.target.value) || 1)))}
                            className="w-12 bg-transparent text-right font-bold text-binance-yellow focus:outline-none"
                        />
                        <span className="text-xs text-binance-yellow ml-0.5">x</span>
                    </div>
                </div>

                {/* Slider for Leverage */}
                <input
                    type="range"
                    min="1"
                    max="125"
                    value={leverage}
                    onChange={(e) => setLeverage(parseInt(e.target.value))}
                    className="w-full accent-binance-yellow h-1 bg-gray-700 rounded-lg appearance-none cursor-pointer"
                />

                {/* Order Type */}
                <div className="flex bg-black/40 p-1 rounded-lg mb-2">
                    {["MARKET", "LIMIT"].map(t => (
                        <button
                            key={t}
                            onClick={() => setOrderType(t as any)}
                            className={`flex-1 py-1 text-xs font-bold rounded transition-colors ${orderType === t ? "bg-binance-gray text-white" : "text-gray-500"}`}
                        >
                            {t}
                        </button>
                    ))}
                </div>

                {/* Amount */}
                <div>
                    <label className="text-xs text-gray-400 block mb-1">Pozisyon Büyüklüğü (USDT)</label>
                    <div className="relative">
                        <input
                            type="number"
                            value={amount}
                            onChange={e => setAmount(e.target.value)}
                            placeholder="1000"
                            className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 text-white focus:border-binance-yellow focus:outline-none transition-colors"
                        />
                        <span className="absolute right-3 top-3.5 text-xs text-gray-500 font-bold">USDT</span>
                    </div>
                </div>

                {/* Limit Price */}
                {orderType === "LIMIT" && (
                    <div>
                        <label className="text-xs text-gray-400 block mb-1">Limit Fiyat</label>
                        <div className="relative">
                            <input
                                type="number"
                                value={price}
                                onChange={e => setPrice(e.target.value)}
                                placeholder={currentPrice?.toString() || '0'}
                                className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 text-white focus:border-binance-yellow focus:outline-none transition-colors"
                            />
                            <span className="absolute right-3 top-3.5 text-xs text-gray-500 font-bold">USDT</span>
                        </div>
                    </div>
                )}

                {/* Position Details - Requirement 4.3: Show margin and liquidation price with 6 decimal places */}
                {Number(amount) > 0 && (
                    <div className="bg-black/40 rounded-lg p-3 space-y-2">
                        <div className="text-xs text-gray-400 font-semibold mb-2">Pozisyon Detayları</div>
                        
                        {/* Margin */}
                        <div className="flex justify-between items-center">
                            <span className="text-xs text-gray-400">Gerekli Marjin</span>
                            <span className={`text-xs font-mono ${marginExceedsBalance ? 'text-red-500' : 'text-white'}`}>
                                {formatBalance(positionDetails.margin)} USDT
                            </span>
                        </div>

                        {/* Usable Balance */}
                        <div className="flex justify-between items-center">
                            <span className="text-xs text-gray-400">Kullanılabilir Bakiye (2/3)</span>
                            <span className="text-xs font-mono text-gray-300">
                                {formatBalance(usableBalance)} USDT
                            </span>
                        </div>

                        {/* Position Value */}
                        <div className="flex justify-between items-center">
                            <span className="text-xs text-gray-400">Pozisyon Değeri</span>
                            <span className="text-xs font-mono text-white">
                                {formatBalance(positionDetails.positionValue)} USDT
                            </span>
                        </div>

                        {/* Quantity */}
                        <div className="flex justify-between items-center">
                            <span className="text-xs text-gray-400">Miktar</span>
                            <span className="text-xs font-mono text-white">
                                {formatQuantity(positionDetails.quantity)} {selectedCoin.replace('USDT', '')}
                            </span>
                        </div>

                        {/* Divider */}
                        <div className="border-t border-gray-700 my-2"></div>

                        {/* Liquidation Prices */}
                        <div className="text-xs text-gray-400 font-semibold mb-1">Likidasyon Fiyatları</div>
                        
                        {/* Long Liquidation */}
                        <div className="flex justify-between items-center">
                            <span className="text-xs text-green-500 flex items-center gap-1">
                                <TrendingUp size={12} /> LONG
                            </span>
                            <div className="text-right">
                                <span className="text-xs font-mono text-white">
                                    {formatPrice(positionDetails.liquidationPriceLong)} USDT
                                </span>
                                <span className="text-[10px] text-gray-500 ml-1">
                                    ({formatPercentage(positionDetails.distanceToLiqLong)} uzaklık)
                                </span>
                            </div>
                        </div>

                        {/* Short Liquidation */}
                        <div className="flex justify-between items-center">
                            <span className="text-xs text-red-500 flex items-center gap-1">
                                <TrendingDown size={12} /> SHORT
                            </span>
                            <div className="text-right">
                                <span className="text-xs font-mono text-white">
                                    {formatPrice(positionDetails.liquidationPriceShort)} USDT
                                </span>
                                <span className="text-[10px] text-gray-500 ml-1">
                                    ({formatPercentage(positionDetails.distanceToLiqShort)} uzaklık)
                                </span>
                            </div>
                        </div>

                        {/* Warning if margin exceeds balance */}
                        {marginExceedsBalance && (
                            <div className="flex items-center gap-2 text-red-500 text-xs mt-2 p-2 bg-red-500/10 rounded">
                                <AlertTriangle size={14} />
                                <span>Yetersiz bakiye! Marjin kullanılabilir bakiyeyi aşıyor.</span>
                            </div>
                        )}
                    </div>
                )}

                {/* Action Buttons */}
                <div className="grid grid-cols-2 gap-3 pt-2">
                    <button
                        onClick={() => handleTrade("BUY")}
                        disabled={loading || marginExceedsBalance}
                        className="py-4 bg-trade-green hover:bg-trade-green/80 text-black font-bold rounded-lg disabled:opacity-50 disabled:cursor-not-allowed flex flex-col items-center justify-center gap-0.5 transition-all relative overflow-hidden group"
                    >
                        {loading ? <Loader2 className="animate-spin" /> : (
                            <>
                                <span className="text-sm">LONG AÇ</span>
                                <span className="text-[10px] opacity-75">Yükseliş Beklentisi</span>
                            </>
                        )}
                    </button>
                    <button
                        onClick={() => handleTrade("SELL")}
                        disabled={loading || marginExceedsBalance}
                        className="py-4 bg-trade-red hover:bg-trade-red/80 text-white font-bold rounded-lg disabled:opacity-50 disabled:cursor-not-allowed flex flex-col items-center justify-center gap-0.5 transition-all"
                    >
                        {loading ? <Loader2 className="animate-spin" /> : (
                            <>
                                <span className="text-sm">SHORT AÇ</span>
                                <span className="text-[10px] opacity-75">Düşüş Beklentisi</span>
                            </>
                        )}
                    </button>
                </div>

                <div className="text-[10px] text-gray-500 text-center flex items-center justify-center gap-1">
                    <ShieldCheck size={12} />
                    <span>Likidasyon Riskine Dikkat Edin • {leverage}x Kaldıraç</span>
                </div>
            </div>
        </div>
    );
};
