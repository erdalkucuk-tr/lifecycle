/**
 * Trading Store
 * Lifecycle Sovereign OS - Orders, Positions & Bot State
 * 
 * Merkezi konfigürasyon ile entegre edilmiştir.
 * Trading thresholds: shared/config/frontend_config.ts
 */

import { create } from 'zustand';
import { subscribeWithSelector } from 'zustand/middleware';
import type { TradingStore, Order, Position, Execution, Trade, AISignal } from './types';
import { toNumber } from "../../utils/decimal";
import { TRADING } from '@/lib/constants';

export const useTradingStore = create<TradingStore>()(
    subscribeWithSelector((set) => ({
        // State
        orders: [],
        positions: [],
        executions: [],
        tradeHistory: [],
        aiSignals: {},
        aiStats: { total_symbols: 0, scanned_symbols: 0, active_symbols: 0 },
        botRunning: false,
        botSettings: {},
        marketType: "HYBRID",

        // Order Actions
        setOrders: (orders) => set({ orders }),
        
        updateOrder: (order) => set((state) => {
            const index = state.orders.findIndex(o => o.order_id === order.order_id);
            if (index >= 0) {
                const newOrders = [...state.orders];
                newOrders[index] = order;
                return { orders: newOrders };
            }
            return { orders: [order, ...state.orders] };
        }),

        // Position Actions
        setPositions: (positions) => set({ positions }),
        
        updatePosition: (position) => set((state) => {
            const index = state.positions.findIndex(p =>
                (position.position_key && p.position_key === position.position_key) ||
                (!position.position_key && p.symbol === position.symbol)
            );

            if (index >= 0) {
                const newPositions = [...state.positions];
                newPositions[index] = { ...newPositions[index], ...position };
                return { positions: newPositions };
            }
            return { positions: [position as Position, ...state.positions] };
        }),
        
        removePosition: (positionKeyOrSymbol) => set((state) => ({
            positions: state.positions.filter(p => 
                p.position_key !== positionKeyOrSymbol && p.symbol !== positionKeyOrSymbol
            )
        })),

        // Execution Actions
        addExecution: (exec) => set((state) => ({
            executions: [exec, ...state.executions].slice(0, 50)
        })),

        // Trade History Actions
        setTradeHistory: (trades) => set({ tradeHistory: trades }),
        
        addTradeToHistory: (trade) => set((state) => ({
            tradeHistory: [trade, ...state.tradeHistory].slice(0, 100)
        })),

        // AI Signal Actions
        setAISignal: (signal) => set((state) => ({
            aiSignals: { ...state.aiSignals, [signal.symbol.toUpperCase()]: signal }
        })),
        
        setAiStats: (stats) => set({ aiStats: stats }),

        // Bot Control Actions
        setBotRunning: (isRunning) => set({ botRunning: isRunning }),
        setBotSettings: (settings) => set({ botSettings: settings }),
        setMarketType: (type) => set({ marketType: type }),
    }))
);

// Selectors
export const selectOrders = (state: TradingStore) => state.orders;
export const selectPositions = (state: TradingStore) => state.positions;
export const selectBotRunning = (state: TradingStore) => state.botRunning;
export const selectMarketType = (state: TradingStore) => state.marketType;
export const selectAiStats = (state: TradingStore) => state.aiStats;

// Computed selectors
export const selectOpenOrders = (state: TradingStore) => 
    state.orders.filter(o => o.status === 'OPEN' || o.status === 'NEW');

export const selectActivePositions = (state: TradingStore) => 
    state.positions.filter(p => toNumber(p.amount || '0') > 0);

export const selectSignalBySymbol = (symbol: string) => (state: TradingStore) => 
    state.aiSignals[symbol.toUpperCase()];

// Confidence-based selectors (using central config thresholds)
export const selectHighConfidenceSignals = (state: TradingStore) => 
    Object.values(state.aiSignals).filter(s => s.confidence_score >= TRADING.FUTURES_MIN_CONFIDENCE);

export const selectSpotEligibleSignals = (state: TradingStore) => 
    Object.values(state.aiSignals).filter(s => 
        s.confidence_score >= TRADING.SPOT_MIN_CONFIDENCE && 
        s.confidence_score < TRADING.FUTURES_MIN_CONFIDENCE
    );

// Position limit check
export const selectCanOpenNewPosition = (state: TradingStore) => 
    state.positions.length < TRADING.MAX_POSITIONS;

export * from './types';
