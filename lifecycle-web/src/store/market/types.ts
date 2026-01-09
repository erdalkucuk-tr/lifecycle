/**
 * Market Store Types
 * Lifecycle Sovereign OS - Feature-based State Management
 */

export interface TickerInfo {
    change: number;
    high: number;
    low: number;
    volume: number;
}

export interface MarketState {
    // Price Data
    prices: Record<string, number>;
    tickerInfo: Record<string, TickerInfo>;
    
    // Subscriptions
    subscribedSymbols: string[];
}

export interface MarketActions {
    setPrice: (symbol: string, price: number) => void;
    setBatchPrices: (prices: Record<string, number>) => void;
    setTicker: (symbol: string, data: TickerInfo) => void;
    setBatchTickers: (tickers: Record<string, TickerInfo>) => void;
    subscribe: (symbols: string[]) => void;
    unsubscribe: (symbols: string[]) => void;
}

export type MarketStore = MarketState & MarketActions;
