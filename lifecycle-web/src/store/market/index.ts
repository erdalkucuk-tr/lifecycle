/**
 * Market Store
 * Lifecycle Sovereign OS - Real-time Price & Ticker Data
 */

import { create } from 'zustand';
import { subscribeWithSelector } from 'zustand/middleware';
import type { MarketStore, TickerInfo } from './types';

export const useMarketStore = create<MarketStore>()(
    subscribeWithSelector((set) => ({
        // State
        prices: {},
        tickerInfo: {},
        subscribedSymbols: [],

        // Actions
        setPrice: (symbol, price) => set((state) => ({
            prices: { ...state.prices, [symbol.toUpperCase()]: price }
        })),

        setBatchPrices: (prices) => set((state) => {
            const normalized: Record<string, number> = {};
            for (const [symbol, price] of Object.entries(prices)) {
                normalized[symbol.toUpperCase()] = price;
            }
            return { prices: { ...state.prices, ...normalized } };
        }),

        setTicker: (symbol, data) => set((state) => ({
            tickerInfo: { ...state.tickerInfo, [symbol.toUpperCase()]: data }
        })),

        setBatchTickers: (tickers) => set((state) => {
            const normalized: Record<string, TickerInfo> = {};
            for (const [symbol, data] of Object.entries(tickers)) {
                normalized[symbol.toUpperCase()] = data;
            }
            return { tickerInfo: { ...state.tickerInfo, ...normalized } };
        }),

        subscribe: (symbols) => set((state) => {
            const symbolsToSubscribe = symbols.map(s => s.toUpperCase());
            const currentSet = new Set(state.subscribedSymbols);
            const hasNew = symbolsToSubscribe.some(s => !currentSet.has(s));
            if (!hasNew) return state;

            symbolsToSubscribe.forEach(s => currentSet.add(s));
            return { subscribedSymbols: Array.from(currentSet) };
        }),

        unsubscribe: (symbols) => set((state) => {
            const symbolsToUnsubscribe = symbols.map(s => s.toUpperCase());
            const currentSet = new Set(state.subscribedSymbols);
            const hasExisting = symbolsToUnsubscribe.some(s => currentSet.has(s));
            if (!hasExisting) return state;

            symbolsToUnsubscribe.forEach(s => currentSet.delete(s));
            return { subscribedSymbols: Array.from(currentSet) };
        }),
    }))
);

// Selectors for optimized re-renders
export const selectPrice = (symbol: string) => (state: MarketStore) => 
    state.prices[symbol.toUpperCase()];

export const selectTicker = (symbol: string) => (state: MarketStore) => 
    state.tickerInfo[symbol.toUpperCase()];

export const selectSubscribedSymbols = (state: MarketStore) => state.subscribedSymbols;

export * from './types';
