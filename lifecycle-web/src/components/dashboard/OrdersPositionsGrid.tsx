import React, { useEffect, useState, useCallback, useMemo, memo } from 'react';
import { X, Loader2 } from 'lucide-react';
import { useStore } from '@/store/useStore';
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { formatPrice, formatQuantity, formatCurrency, formatCurrency6, formatPnLPercentage } from '@/utils/formatting';

import { Position, Trade, Order } from '@/types';

// Debug flag for position price updates
const DEBUG_PRICES = false;

/**
 * Memoized Position Row Component
 * Requirements: 12.5 - Update only changed rows via WebSocket without full table reload
 * 
 * This component only re-renders when its specific position data changes,
 * not when other positions in the table change.
 */
interface PositionRowProps {
    pos: any;
    livePrice: number;
    closingSymbol: string | null;
    onClose: (positionKey: string) => void;
    onSymbolSelect?: (symbol: string) => void;
}

const PositionRow = memo(({ pos, livePrice, closingSymbol, onClose, onSymbolSelect }: PositionRowProps) => {
    const entryPrice = Number(pos.entry_price);
    const quantity = Number(pos.quantity);
    const realTimePnl = (livePrice - entryPrice) * quantity;
    const realTimePnlPct = entryPrice > 0 ? ((livePrice - entryPrice) / entryPrice) * 100 : 0;
    const positionValue = entryPrice * quantity;
    const fee = positionValue * 0.001 * 2;
    const estimatedProfit = realTimePnl - fee;
    const tpPrice = Number(pos.take_profit) || 0;
    const tpPnl = tpPrice > 0 ? (tpPrice - entryPrice) * quantity : 0;
    const tpProfit = tpPnl - fee;

    const getTrendStyle = (condition: string | null | undefined) => {
        if (!condition) return { bg: 'bg-gray-600', text: '?' };
        switch (condition) {
            case 'TRENDING_UP': return { bg: 'bg-green-600', text: '📈 UP' };
            case 'TRENDING_DOWN': return { bg: 'bg-red-600', text: '📉 DOWN' };
            case 'HIGH_VOLATILITY': return { bg: 'bg-yellow-600', text: '⚡ VOL' };
            case 'LOW_VOLATILITY': return { bg: 'bg-gray-500', text: '😴 LOW' };
            case 'RANGING': return { bg: 'bg-blue-600', text: '↔️ RANGE' };
            default: return { bg: 'bg-gray-600', text: condition.slice(0, 6) };
        }
    };
    const trend = getTrendStyle(pos.market_condition);
    const positionKey = pos.position_key || pos.symbol;

    return (
        <tr className={`border-b border-gray-800/50 hover:bg-white/5 ${realTimePnl >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>
            <td className="py-2 cursor-pointer hover:text-white" onClick={() => onSymbolSelect?.(pos.symbol)}>
                <div className="flex items-center gap-1">
                    <div className={`w-1 h-3 rounded ${realTimePnl >= 0 ? 'bg-trade-green' : 'bg-trade-red'}`}></div>
                    <span className="font-bold hover:underline">{pos.symbol}</span>
                </div>
            </td>
            <td className="py-2 text-[10px] text-gray-500">
                {pos.opened_at ? new Date(pos.opened_at).toLocaleString('tr-TR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : '-'}
            </td>
            <td className="py-2">
                <span className={`${trend.bg} px-1.5 py-0.5 rounded text-[10px] text-white font-bold`}>
                    {trend.text}
                </span>
            </td>
            <td className="py-2 text-gray-400 text-xs">{formatPrice(entryPrice)}</td>
            <td className={`py-2 text-xs font-medium ${realTimePnl >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>
                {formatPrice(livePrice)}
                <span className="ml-1 text-[9px] opacity-70">({formatPnLPercentage(realTimePnlPct)})</span>
            </td>
            <td className="py-2 text-cyan-400 text-xs">{tpPrice > 0 ? formatPrice(tpPrice) : '-'}</td>
            <td className="py-2 opacity-80 text-xs">{formatCurrency6(positionValue)}</td>
            <td className="py-2 text-yellow-500 text-xs">{formatCurrency6(fee)}</td>
            <td className={`py-2 font-bold text-xs ${estimatedProfit >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>{formatCurrency6(estimatedProfit)}</td>
            <td className="py-2 text-trade-green font-bold text-xs">{tpPrice > 0 ? formatCurrency6(tpProfit) : '-'}</td>
            <td className="py-2 text-center">
                <button
                    onClick={() => onClose(positionKey)}
                    disabled={closingSymbol === positionKey}
                    className={`${realTimePnl >= 0 ? "bg-trade-green/20 hover:bg-trade-green/40 text-trade-green" : "bg-trade-red/20 hover:bg-trade-red/40 text-trade-red"} px-2 py-1 rounded text-[10px] font-bold flex items-center gap-1 mx-auto disabled:opacity-50`}
                >
                    {closingSymbol === positionKey ? (
                        <Loader2 size={10} className="animate-spin" />
                    ) : (
                        <X size={10} />
                    )}
                    KAPAT
                </button>
            </td>
        </tr>
    );
}, (prevProps, nextProps) => {
    // Custom comparison for memo - only re-render if relevant data changed
    // Requirements: 12.5 - Update only changed rows
    return (
        prevProps.pos.symbol === nextProps.pos.symbol &&
        prevProps.pos.entry_price === nextProps.pos.entry_price &&
        prevProps.pos.quantity === nextProps.pos.quantity &&
        prevProps.pos.take_profit === nextProps.pos.take_profit &&
        prevProps.pos.market_condition === nextProps.pos.market_condition &&
        prevProps.livePrice === nextProps.livePrice &&
        prevProps.closingSymbol === nextProps.closingSymbol
    );
});

PositionRow.displayName = 'PositionRow';

/**
 * Memoized Trade Row Component
 * Requirements: 12.5 - Update only changed rows via WebSocket
 */
interface TradeRowProps {
    trade: Trade;
    isWinning: boolean;
}

const TradeRow = memo(({ trade, isWinning }: TradeRowProps) => {
    return (
        <tr className="border-b border-gray-800/50 hover:bg-white/5">
            <td className="py-2">{trade.symbol}</td>
            <td className="py-2">{formatPrice(trade.entry_price)}</td>
            <td className="py-2">{formatPrice(trade.exit_price)}</td>
            <td className="py-2">{formatQuantity(trade.quantity)}</td>
            <td className={`py-2 text-right font-bold ${isWinning ? 'text-trade-green' : 'text-trade-red'}`}>
                {isWinning ? '+' : ''}{formatCurrency(trade.pnl)}
            </td>
        </tr>
    );
}, (prevProps, nextProps) => {
    // Only re-render if trade data changed
    return (
        prevProps.trade.trade_id === nextProps.trade.trade_id &&
        prevProps.trade.pnl === nextProps.trade.pnl &&
        prevProps.isWinning === nextProps.isWinning
    );
});

TradeRow.displayName = 'TradeRow';

/**
 * Memoized Order Row Component
 * Requirements: 12.5 - Update only changed rows via WebSocket
 */
interface OrderRowProps {
    order: any;
}

const OrderRow = memo(({ order }: OrderRowProps) => {
    return (
        <tr className="border-b border-gray-800/50 hover:bg-white/5 animate-pulse-slow">
            <td className="py-2 text-yellow-400 font-medium">{order.symbol}</td>
            <td className="py-2 text-xs uppercase opacity-75">{order.order_type || 'LIMIT'}</td>
            <td className={`py-2 font-bold ${order.side === 'BUY' ? 'text-trade-green' : 'text-trade-red'}`}>{order.side}</td>
            <td className="py-2">{formatPrice(order.price)}</td>
            <td className="py-2">{formatQuantity(order.quantity)}</td>
            <td className="py-2 opacity-80">{formatCurrency(Number(order.quantity) * Number(order.price))}</td>
            <td className="py-2 text-right">
                <span className="px-2 py-0.5 rounded text-[10px] bg-yellow-500/20 text-yellow-500 border border-yellow-500/30">
                    {order.status}
                </span>
            </td>
        </tr>
    );
}, (prevProps, nextProps) => {
    // Only re-render if order data changed
    return (
        prevProps.order.order_id === nextProps.order.order_id &&
        prevProps.order.status === nextProps.order.status &&
        prevProps.order.quantity === nextProps.order.quantity &&
        prevProps.order.price === nextProps.order.price
    );
});

OrderRow.displayName = 'OrderRow';

interface OrdersPositionsGridProps {
    marketType: "spot" | "futures" | "margin" | "options";
    tradingMode?: "auto" | "manual";
    onSymbolSelect?: (symbol: string) => void;
    token?: string | null;
    paperMode?: "PAPER" | "LIVE";
}

/**
 * OrdersPositionsGrid Component
 * Requirements: 12.5 - Update only changed rows via WebSocket without full table reload
 * 
 * Uses memoized row components to ensure only changed rows re-render,
 * avoiding full table reload on WebSocket updates.
 */
export const OrdersPositionsGrid: React.FC<OrdersPositionsGridProps> = ({ marketType, tradingMode, onSymbolSelect, token, paperMode = "PAPER" }) => {
    // ✅ Use store directly - reactive updates via WebSocket
    // Requirements: 11.3 - Update in real-time via WebSocket without polling
    const { prices, positions: storePositions, orders: storeOrders, tradeHistory: history, subscribe, isConnected } = useStore();
    const { sendCommand } = useBackendWebSocket();

    // Debug log to track data flow
    console.log('[OrdersPositionsGrid] Store data:', {
        isConnected,
        positionsCount: storePositions?.length || 0,
        ordersCount: storeOrders?.length || 0,
        historyCount: history?.length || 0,
        marketType
    });

    const [closingSymbol, setClosingSymbol] = useState<string | null>(null);

    // ✅ Subscribe to all position symbols for live price updates
    useEffect(() => {
        if (!isConnected || !storePositions || storePositions.length === 0) return;

        const positionSymbols = Array.from(new Set(storePositions.map((p: any) => p.symbol)));
        if (positionSymbols.length > 0) {
            console.log('[Positions] Subscribing to position symbols:', positionSymbols);
            subscribe(positionSymbols);
        }
    }, [storePositions, isConnected, subscribe]);

    // Memoized close position handler
    // Requirements: 12.5 - Avoid unnecessary re-renders
    const closePosition = useCallback(async (positionKey: string) => {
        if (paperMode === "LIVE") {
            alert("Canlı modda pozisyon kapatma henüz bu panelden desteklenmiyor. Lütfen manuel satış yapın.");
            return;
        }

        setClosingSymbol(positionKey);
        try {
            // ✅ WebSocket Command
            await sendCommand("CLOSE_POSITION", { symbol: positionKey });
        } catch (error: any) {
            console.error("Failed to close position:", error);
            alert("Pozisyon kapatma başarısız: " + error.message);
        } finally {
            setClosingSymbol(null);
        }
    }, [paperMode, sendCommand]);

    // --- MEMOIZED FILTERING LOGIC ---
    // Requirements: 12.5 - Only recalculate when source data changes
    const filteredPositions = useMemo(() => {
        return (storePositions as any[]).filter((p: any) => {
            const lev = p.leverage || 1;
            if (marketType === "spot") return lev === 1;
            if (marketType === "futures") return lev > 1;
            if (marketType === "margin") return lev > 1;
            return false;
        }).reverse();
    }, [storePositions, marketType]);

    const winningTrades = useMemo(() => {
        return history.filter((t: Trade) => {
            const lev = t.leverage || 1;
            const isMarketMatch = (marketType === "spot" && lev === 1) ||
                ((marketType === "futures" || marketType === "margin") && lev > 1);
            return isMarketMatch && t.pnl > 0;
        });
    }, [history, marketType]);

    const losingTrades = useMemo(() => {
        return history.filter((t: Trade) => {
            const lev = t.leverage || 1;
            const isMarketMatch = (marketType === "spot" && lev === 1) ||
                ((marketType === "futures" || marketType === "margin") && lev > 1);
            return isMarketMatch && t.pnl < 0;
        });
    }, [history, marketType]);

    // PNL Calculations - use live prices for real-time updates
    // Requirements: 11.3 - Real-time updates via WebSocket
    const totalOpenPnl = useMemo(() => {
        return filteredPositions.reduce((sum: number, p: any) => {
            if (!p.symbol) return sum;
            const upperSym = p.symbol.toUpperCase();
            const livePrice = Number(prices?.[upperSym]) || Number(p.current_price) || Number(p.entry_price);
            const realTimePnl = (livePrice - (Number(p.entry_price) || 0)) * (Number(p.quantity) || 0);
            return sum + realTimePnl;
        }, 0);
    }, [filteredPositions, prices]);

    const totalWinPnl = useMemo(() => {
        return winningTrades.reduce((sum: number, t: Trade) => sum + Number(t.pnl), 0);
    }, [winningTrades]);

    const totalLossPnl = useMemo(() => {
        return losingTrades.reduce((sum: number, t: Trade) => sum + Number(t.pnl), 0);
    }, [losingTrades]);

    // Helper to get live price for a position
    // Requirements: 12.5 - Efficient price lookup for row updates
    const getLivePrice = useCallback((pos: any): number => {
        if (!pos?.symbol) return 0;

        // Always use uppercase for lookup as store keys are uppercase
        const upperSym = pos.symbol.toUpperCase();
        const wsPrice = prices?.[upperSym];

        if (wsPrice) return Number(wsPrice);

        // Fallback to position's current_price or entry_price
        return Number(pos.current_price) || Number(pos.entry_price) || 0;
    }, [prices]);

    return (
        <div className="mt-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">

                {/* 1. Open Positions (Full Width) */}
                <div className="col-span-1 md:col-span-2 bg-binance-gray/30 border border-binance-gray rounded-xl overflow-hidden">
                    <div className="p-3 border-b border-binance-gray/50 bg-binance-black/20 flex justify-between items-center">
                        <h3 className="font-bold text-sm text-gray-200 flex items-center gap-2">
                            <div className="w-2 h-2 rounded-full bg-trade-green"></div>
                            Açık Pozisyonlar
                        </h3>
                        <span className={`text-xs ${totalOpenPnl >= 0 ? "text-trade-green" : "text-trade-red"}`}>
                            Net PNL: {formatCurrency6(totalOpenPnl)}
                        </span>
                    </div>
                    <div className="p-4">
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-xs text-gray-400 table-fixed">
                                <thead className="sticky top-0 bg-binance-black/90 z-10">
                                    <tr className="border-b border-gray-800">
                                        <th className="pb-2 w-[10%]">Sembol</th>
                                        <th className="pb-2 w-[10%]">Tarih</th>
                                        <th className="pb-2 w-[10%]">Trend</th>
                                        <th className="pb-2 w-[8%]">Giriş</th>
                                        <th className="pb-2 w-[8%]">Güncel</th>
                                        <th className="pb-2 w-[8%]">TP</th>
                                        <th className="pb-2 w-[8%]">Değer</th>
                                        <th className="pb-2 w-[8%]">Masraf</th>
                                        <th className="pb-2 w-[10%]">Kâr</th>
                                        <th className="pb-2 text-green-400 w-[10%]">TP Kâr</th>
                                        <th className="pb-2 text-center w-[10%]">İşlem</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {/* Requirements: 12.5 - Use memoized rows for incremental updates */}
                                    {filteredPositions.length > 0 ? filteredPositions.map((pos, idx) => (
                                        <PositionRow
                                            key={pos.position_key || pos.symbol || idx}
                                            pos={pos}
                                            livePrice={getLivePrice(pos)}
                                            closingSymbol={closingSymbol}
                                            onClose={closePosition}
                                            onSymbolSelect={onSymbolSelect}
                                        />
                                    )) : (
                                        <tr>
                                            <td colSpan={11} className="text-center py-8 text-gray-600 italic">
                                                Aktif açık pozisyonunuz yok
                                            </td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                {/* 2. Winning Positions */}
                <div className="bg-binance-gray/30 border border-binance-gray rounded-xl overflow-hidden min-h-[250px]">
                    <div className="p-3 border-b border-binance-gray/50 bg-binance-black/20 flex justify-between items-center">
                        <h3 className="font-bold text-sm text-gray-200 flex items-center gap-2">
                            <div className="w-2 h-2 rounded-full bg-trade-green"></div>
                            Kâr Edilen Pozisyonlar
                        </h3>
                        <span className="text-xs text-trade-green">Net: +{formatCurrency(totalWinPnl)}</span>
                    </div>
                    <div className="p-4">
                        <div className="overflow-x-auto max-h-[200px] overflow-y-auto">
                            <table className="w-full text-left text-xs text-gray-400">
                                <thead className="sticky top-0 bg-binance-black/90 z-10">
                                    <tr className="border-b border-gray-800">
                                        <th className="pb-2">Sembol</th>
                                        <th className="pb-2">Giriş</th>
                                        <th className="pb-2">Kapanış</th>
                                        <th className="pb-2">Miktar</th>
                                        <th className="pb-2 text-right">Kâr</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {/* Requirements: 12.5 - Use memoized rows for incremental updates */}
                                    {winningTrades.length > 0 ? winningTrades.map((t, idx) => (
                                        <TradeRow
                                            key={t.trade_id || idx}
                                            trade={t}
                                            isWinning={true}
                                        />
                                    )) : (
                                        <tr>
                                            <td colSpan={5} className="text-center py-8 text-gray-600 italic">
                                                Kâr edilen pozisyon bulunmuyor
                                            </td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                {/* 3. Losing Positions */}
                <div className="bg-binance-gray/30 border border-binance-gray rounded-xl overflow-hidden min-h-[250px]">
                    <div className="p-3 border-b border-binance-gray/50 bg-binance-black/20 flex justify-between items-center">
                        <h3 className="font-bold text-sm text-gray-200 flex items-center gap-2">
                            <div className="w-2 h-2 rounded-full bg-trade-red"></div>
                            Zarar Edilen Pozisyonlar
                        </h3>
                        <span className="text-xs text-trade-red">Net: {formatCurrency(totalLossPnl)}</span>
                    </div>
                    <div className="p-4">
                        <div className="overflow-x-auto max-h-[200px] overflow-y-auto">
                            <table className="w-full text-left text-xs text-gray-400">
                                <thead className="sticky top-0 bg-binance-black/90 z-10">
                                    <tr className="border-b border-gray-800">
                                        <th className="pb-2">Sembol</th>
                                        <th className="pb-2">Giriş</th>
                                        <th className="pb-2">Kapanış</th>
                                        <th className="pb-2">Miktar</th>
                                        <th className="pb-2 text-right">Zarar</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {/* Requirements: 12.5 - Use memoized rows for incremental updates */}
                                    {losingTrades.length > 0 ? losingTrades.map((t, idx) => (
                                        <TradeRow
                                            key={t.trade_id || idx}
                                            trade={t}
                                            isWinning={false}
                                        />
                                    )) : (
                                        <tr>
                                            <td colSpan={5} className="text-center py-8 text-gray-600 italic">
                                                Zarar edilen pozisyon bulunmuyor
                                            </td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                {/* 4. Pending Orders (Full Width - Bottom) */}
                <div className="col-span-1 md:col-span-2 bg-binance-gray/30 border border-binance-gray rounded-xl overflow-hidden">
                    <div className="p-3 border-b border-binance-gray/50 bg-binance-black/20 flex justify-between items-center">
                        <h3 className="font-bold text-sm text-gray-200 flex items-center gap-2">
                            <div className="w-2 h-2 rounded-full bg-yellow-500"></div>
                            Bekleyen Emirler
                        </h3>
                        <span className="text-xs text-gray-500">{storeOrders.length} Emir</span>
                    </div>
                    <div className="p-4">
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-xs text-gray-400">
                                <thead>
                                    <tr className="border-b border-gray-800">
                                        <th className="pb-2">Sembol</th>
                                        <th className="pb-2">Tür</th>
                                        <th className="pb-2">Yön</th>
                                        <th className="pb-2">Fiyat</th>
                                        <th className="pb-2">Miktar</th>
                                        <th className="pb-2">Değer ($)</th>
                                        <th className="pb-2 text-right">Durum</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {/* Requirements: 12.5 - Use memoized rows for incremental updates */}
                                    {storeOrders.length > 0 ? storeOrders.map((o: any, idx: number) => (
                                        <OrderRow
                                            key={o.order_id || idx}
                                            order={o}
                                        />
                                    )) : (
                                        <tr>
                                            <td colSpan={7} className="text-center py-8 text-gray-600 italic">
                                                {marketType === 'spot' ? 'Spot' : marketType === 'futures' ? 'Vadeli' : marketType} piyasada bekleyen emir yok
                                            </td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

            </div>
        </div>
    );
};
