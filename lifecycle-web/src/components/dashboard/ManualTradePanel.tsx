import { useState, useEffect, useMemo } from "react";
import { Activity, Loader2, AlertCircle, Info } from "lucide-react";
import { useToast } from "@/providers/ToastProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { formatQuantity, formatPrice, formatBalance } from "@/utils/formatting";
import { useStore } from "@/store/useStore";

interface ManualTradePanelProps {
    selectedCoin: string;
    currentPrice: number;
    paperMode: "PAPER" | "LIVE";
    token: string | null;
}

/**
 * Balance calculation constants
 * Requirements: 7.1, 7.2 - 1/3 reserve, 2/3 usable, max 10 positions
 */
const RESERVE_RATIO = 1 / 3;  // 1/3 reserved
const USABLE_RATIO = 2 / 3;   // 2/3 usable
const MAX_POSITIONS = 10;

export const ManualTradePanel = ({ selectedCoin, currentPrice, paperMode, token }: ManualTradePanelProps) => {
    const { showToast } = useToast();
    const { sendCommand, connected } = useBackendWebSocket();
    const { balance, positions } = useStore();
    
    const [amount, setAmount] = useState<string>("");
    const [price, setPrice] = useState<string>("");
    const [loading, setLoading] = useState(false);
    const [orderType, setOrderType] = useState<"MARKET" | "LIMIT">("MARKET");
    const [validationError, setValidationError] = useState<string | null>(null);

    /**
     * Calculate usable balance (2/3 of total)
     * Requirements: 7.1, 7.4 - Reserve 1/3, use 2/3 for trading
     */
    const usableBalance = useMemo(() => {
        return balance * USABLE_RATIO;
    }, [balance]);

    /**
     * Calculate reserved balance (1/3 of total)
     * Requirements: 7.1 - 1/3 reserve
     */
    const reservedBalance = useMemo(() => {
        return balance * RESERVE_RATIO;
    }, [balance]);

    /**
     * Current position count
     * Requirements: 7.2, 7.3 - Max 10 positions
     */
    const positionCount = positions.length;
    const canOpenNewPosition = positionCount < MAX_POSITIONS;

    // Auto-fill price for Limit orders
    useEffect(() => {
        if (orderType === "LIMIT" && currentPrice && !price) {
            setPrice(formatPrice(currentPrice));
        }
    }, [orderType, currentPrice]);

    // Clear validation error when amount changes
    useEffect(() => {
        setValidationError(null);
    }, [amount, price]);

    /**
     * Validate order against usable balance
     * Requirements: 2.4 - Validate quantity against usable balance (2/3 of total)
     */
    const validateOrder = (orderAmount: number): { valid: boolean; error: string | null } => {
        // Check position count limit
        if (!canOpenNewPosition) {
            return {
                valid: false,
                error: `Maksimum pozisyon sayısına (${MAX_POSITIONS}) ulaşıldı`
            };
        }

        // Check if amount exceeds usable balance
        if (orderAmount > usableBalance) {
            return {
                valid: false,
                error: `Yetersiz bakiye. Kullanılabilir: ${formatBalance(usableBalance)} USDT`
            };
        }

        // Check minimum order amount
        if (orderAmount <= 0) {
            return {
                valid: false,
                error: "Geçerli bir miktar girin"
            };
        }

        return { valid: true, error: null };
    };

    /**
     * Handle trade execution via WebSocket
     * Requirements: 2.1, 2.2 - Execute orders via WebSocket command
     */
    const handleTrade = async (side: "BUY" | "SELL") => {
        if (!token) {
            showToast("Oturum açmanız gerekiyor", "error");
            return;
        }
        if (!connected) {
            showToast("WebSocket bağlantısı yok. Lütfen bekleyin...", "error");
            return;
        }

        const numAmount = parseFloat(amount);
        if (isNaN(numAmount) || numAmount <= 0) {
            showToast("Geçerli bir miktar girin", "error");
            return;
        }

        // Validate order against usable balance
        const validation = validateOrder(numAmount);
        if (!validation.valid) {
            setValidationError(validation.error);
            showToast(validation.error || "Doğrulama hatası", "error");
            return;
        }

        setLoading(true);
        setValidationError(null);

        try {
            const numPrice = parseFloat(price) || currentPrice;
            const quantity = numAmount / numPrice;

            // For PAPER MODE - WebSocket Command
            // Requirements: 2.1 - Execute order via WebSocket command
            if (paperMode === "PAPER") {
                const result = await sendCommand("OPEN_POSITION", {
                    symbol: selectedCoin,
                    side: side,
                    quantity: quantity,
                    leverage: 1,
                    order_type: orderType,
                    price: orderType === "LIMIT" ? numPrice : undefined,
                    market_type: "SPOT"
                });

                // Requirements: 2.3 - Show 6 decimal precision
                showToast(
                    `✅ [PAPER] ${side} İşlemi Başarılı! (${formatQuantity(quantity)} ${selectedCoin})`,
                    "success"
                );
            }
            // For LIVE MODE - WebSocket Command
            else {
                const payload: any = {
                    symbol: selectedCoin,
                    side: side,
                    order_type: orderType,
                    market_type: "SPOT"
                };

                if (orderType === "LIMIT") {
                    if (!price) throw new Error("Limit fiyatı gerekli");
                    payload.price = numPrice;
                    payload.quantity = quantity;
                    payload.timeInForce = "GTC";
                } else {
                    // MARKET Order
                    if (side === "BUY") {
                        payload.quote_order_qty = numAmount;
                    } else {
                        payload.quantity = quantity;
                    }
                }

                const result = await sendCommand("PLACE_ORDER", payload);
                showToast(`⚠️ [LIVE] ${side} Emri İletildi!`, "success");
            }

            // Reset form
            setAmount("");
        } catch (e: any) {
            console.error(e);
            showToast(e.message || "İşlem Hatası", "error");
        } finally {
            setLoading(false);
        }
    };

    /**
     * Quick amount buttons for percentage of usable balance
     */
    const setPercentageAmount = (percentage: number) => {
        const calculatedAmount = usableBalance * (percentage / 100);
        setAmount(formatBalance(calculatedAmount));
    };

    return (
        <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-5">
            <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
                <Activity className="text-binance-yellow" />Manuel İşlem
                <span className={`text-[10px] px-2 py-0.5 rounded ${paperMode === "LIVE" ? "bg-red-500/20 text-red-500" : "bg-green-500/20 text-green-500"}`}>
                    {paperMode}
                </span>
                <span className="text-[10px] px-2 py-0.5 rounded bg-blue-500/20 text-blue-500">
                    SPOT
                </span>
            </h2>

            {/* Balance Info Display */}
            {/* Requirements: 7.6 - Show total, reserved (1/3), and usable (2/3) with 6 decimal places */}
            <div className="bg-black/40 rounded-lg p-3 mb-4 space-y-2">
                <div className="flex justify-between text-xs">
                    <span className="text-gray-400">Toplam Bakiye:</span>
                    <span className="text-white font-mono">{formatBalance(balance)} USDT</span>
                </div>
                <div className="flex justify-between text-xs">
                    <span className="text-gray-500 flex items-center gap-1">
                        <Info size={12} />
                        Rezerv (1/3):
                    </span>
                    <span className="text-gray-500 font-mono">{formatBalance(reservedBalance)} USDT</span>
                </div>
                <div className="flex justify-between text-xs">
                    <span className="text-binance-yellow">Kullanılabilir (2/3):</span>
                    <span className="text-binance-yellow font-mono">{formatBalance(usableBalance)} USDT</span>
                </div>
                <div className="flex justify-between text-xs border-t border-gray-700 pt-2 mt-2">
                    <span className="text-gray-400">Açık Pozisyon:</span>
                    <span className={`font-mono ${positionCount >= MAX_POSITIONS ? 'text-red-500' : 'text-white'}`}>
                        {positionCount}/{MAX_POSITIONS}
                    </span>
                </div>
            </div>

            <div className="space-y-4">
                {/* Order Type Selector */}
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

                {/* Current Price Display */}
                {/* Requirements: 2.3 - Show prices with 6 decimal places */}
                <div className="bg-black/20 rounded-lg p-2 text-center">
                    <span className="text-xs text-gray-400">Güncel Fiyat: </span>
                    <span className="text-sm font-mono text-white">{formatPrice(currentPrice)} USDT</span>
                </div>

                <div>
                    <label className="text-sm text-gray-400 block mb-1">Miktar (USDT)</label>
                    <input
                        type="number"
                        value={amount}
                        onChange={e => setAmount(e.target.value)}
                        placeholder={`Max: ${formatBalance(usableBalance)}`}
                        step="0.000001"
                        className={`w-full bg-binance-black border rounded-lg px-4 py-3 text-white focus:outline-none transition-colors font-mono ${
                            validationError ? 'border-red-500 focus:border-red-500' : 'border-gray-700 focus:border-binance-yellow'
                        }`}
                    />
                    {/* Quick percentage buttons */}
                    <div className="flex gap-2 mt-2">
                        {[25, 50, 75, 100].map(pct => (
                            <button
                                key={pct}
                                onClick={() => setPercentageAmount(pct)}
                                className="flex-1 py-1 text-xs bg-binance-gray/50 hover:bg-binance-gray rounded text-gray-300 hover:text-white transition-colors"
                            >
                                {pct}%
                            </button>
                        ))}
                    </div>
                </div>

                {orderType === "LIMIT" && (
                    <div>
                        <label className="text-sm text-gray-400 block mb-1">Limit Fiyat</label>
                        <input
                            type="number"
                            value={price}
                            onChange={e => setPrice(e.target.value)}
                            placeholder={formatPrice(currentPrice)}
                            step="0.000001"
                            className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 text-white focus:border-binance-yellow focus:outline-none transition-colors font-mono"
                        />
                    </div>
                )}

                {/* Validation Error Display */}
                {validationError && (
                    <div className="flex items-center gap-2 text-red-500 text-xs bg-red-500/10 p-2 rounded-lg">
                        <AlertCircle size={14} />
                        <span>{validationError}</span>
                    </div>
                )}

                {/* Position limit warning */}
                {!canOpenNewPosition && (
                    <div className="flex items-center gap-2 text-orange-500 text-xs bg-orange-500/10 p-2 rounded-lg">
                        <AlertCircle size={14} />
                        <span>Maksimum pozisyon sayısına ({MAX_POSITIONS}) ulaşıldı</span>
                    </div>
                )}

                {/* Estimated Quantity Display */}
                {amount && parseFloat(amount) > 0 && currentPrice > 0 && (
                    <div className="bg-black/20 rounded-lg p-2 text-center">
                        <span className="text-xs text-gray-400">Tahmini Miktar: </span>
                        <span className="text-sm font-mono text-binance-yellow">
                            {formatQuantity(parseFloat(amount) / (parseFloat(price) || currentPrice))} {selectedCoin.replace('USDT', '')}
                        </span>
                    </div>
                )}

                <div className="grid grid-cols-2 gap-3 pt-2">
                    <button
                        onClick={() => handleTrade("BUY")}
                        disabled={loading || !canOpenNewPosition}
                        className="py-4 bg-trade-green hover:bg-trade-green/80 text-black font-bold rounded-lg disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 transition-all relative overflow-hidden group"
                    >
                        {loading ? <Loader2 className="animate-spin" /> : "ALIŞ (LONG)"}
                        {paperMode === "LIVE" && <div className="absolute inset-0 bg-red-500/10 opacity-0 group-hover:opacity-100 transition-opacity" />}
                    </button>
                    <button
                        onClick={() => handleTrade("SELL")}
                        disabled={loading || !canOpenNewPosition}
                        className="py-4 bg-trade-red hover:bg-trade-red/80 text-white font-bold rounded-lg disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 transition-all"
                    >
                        {loading ? <Loader2 className="animate-spin" /> : "SATIŞ (SHORT)"}
                    </button>
                </div>
            </div>
        </div>
    );
};
