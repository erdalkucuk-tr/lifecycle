
import { create } from 'zustand';

interface Execution {
    execution_id: string;
    symbol: string;
    side: "BUY" | "SELL";
    filled_quantity: string;
    filled_price: string;
    status: string;
    timestamp: number;
}

interface AISignal {
    signal_id: string;
    symbol: string;
    side: "BUY" | "SELL";
    confidence_score: number;
    created_at: number;
    stop_loss?: number | string;
    take_profit?: number | string;
}

interface Order {
    order_id: string;
    symbol: string;
    side: "BUY" | "SELL";
    quantity: string;
    price: string;
    status: string;
    type: string;
    created_at: number;
}

interface Position {
    symbol: string;
    amount?: string;
    entry_price?: string;
    unrealized_pnl?: string;
    liquidation_price?: string;
    leverage?: number;
    opened_at?: string;
    margin?: string;
    roe_pct?: number;
    liquidation_warning?: boolean;
    distance_to_liquidation_pct?: number;
}

interface LogEntry {
    id: string;
    timestamp: number;
    level: string;
    message: string;
    source: string;
}

// Use any for flexibility with backend payload
export type Trade = any;

interface WebSocketState {
    isConnected: boolean;
    prices: Record<string, number>;
    tickerInfo: Record<string, {
        change: number;
        high: number;
        low: number;
        volume: number;
    }>;
    executions: Execution[];
    aiSignals: Record<string, AISignal>;
    orders: Order[];
    positions: Position[];
    logs: LogEntry[];
    dataVersion: number; // Trigger re-fetch
    logVersion: number;
    subscribedSymbols: string[]; // List of symbols we want to listen to

    // ✅ New Portfolio fields
    balance: number;
    equity: number;
    simulationBalance: number;
    realBalance: number;

    // ✅ New Full WS Migration fields
    tradeHistory: Trade[];
    botRunning: boolean;
    aiStats: { total_symbols: number; scanned_symbols: number; active_symbols: number };
    botSettings: any;
    tradingMode: "PAPER" | "LIVE";
    marketType: "SPOT" | "FUTURES";

    setConnected: (status: boolean) => void;
    setPrice: (symbol: string, price: number) => void;
    setTicker: (symbol: string, data: { change: number; high: number; low: number; volume: number }) => void;
    addExecution: (exec: Execution) => void;
    setAISignal: (signal: AISignal) => void;
    setOrders: (orders: Order[]) => void;
    updateOrder: (order: Order) => void;
    setPositions: (positions: Position[]) => void;
    updatePosition: (position: Partial<Position> & { symbol: string }) => void;
    removePosition: (key: string) => void;
    addLog: (log: LogEntry) => void;
    setBalance: (balance: number, equity?: number) => void;

    // ✅ Actions for Full WS Migration
    setTradeHistory: (trades: Trade[]) => void;
    addTradeToHistory: (trade: Trade) => void;
    setBotRunning: (isRunning: boolean) => void;
    setAiStats: (stats: { total_symbols: number; scanned_symbols: number; active_symbols: number }) => void;
    setBotSettings: (settings: any) => void;
    setTradingMode: (mode: "PAPER" | "LIVE") => void;
    setMarketType: (type: "SPOT" | "FUTURES") => void;

    incrementDataVersion: () => void;
    incrementLogVersion: () => void;
    subscribe: (symbols: string[]) => void;
    unsubscribe: (symbols: string[]) => void;
}

export const useStore = create<WebSocketState>((set) => ({
    isConnected: false,
    prices: {},
    tickerInfo: {},
    executions: [],
    aiSignals: {},
    orders: [],
    positions: [],
    logs: [],
    dataVersion: 0,
    logVersion: 0,
    subscribedSymbols: [],

    balance: 300, // Default simulation balance (300 USDT)
    equity: 300,
    simulationBalance: 300,
    realBalance: 0,

    // Initial values
    tradeHistory: [],
    botRunning: false,
    aiStats: { total_symbols: 0, scanned_symbols: 0, active_symbols: 0 },
    botSettings: {},
    tradingMode: "PAPER",
    marketType: "SPOT",

    setConnected: (status) => set({ isConnected: status }),
    setPrice: (symbol, price) => set((state) => ({
        prices: { ...state.prices, [symbol.toUpperCase()]: price }
    })),
    setTicker: (symbol, data) => set((state) => ({
        tickerInfo: { ...state.tickerInfo, [symbol.toUpperCase()]: data }
    })),
    addExecution: (exec) => set((state) => ({
        executions: [exec, ...state.executions].slice(0, 50)
    })),
    setAISignal: (signal) => set((state) => ({
        aiSignals: { ...state.aiSignals, [signal.symbol]: signal }
    })),
    setOrders: (orders) => set({ orders }),
    updateOrder: (order) => set((state) => {
        const index = state.orders.findIndex(o => o.order_id === order.order_id);
        if (index >= 0) {
            const newOrders = [...state.orders];
            newOrders[index] = order;
            return { orders: newOrders };
        } else {
            return { orders: [order, ...state.orders] };
        }
    }),
    setPositions: (positions) => set({ positions }),
    updatePosition: (position) => set((state) => {
        const index = state.positions.findIndex(p => p.symbol === position.symbol);
        if (index >= 0) {
            const newPositions = [...state.positions];
            // Merge partial update with existing position
            newPositions[index] = { ...newPositions[index], ...position };
            return { positions: newPositions };
        } else {
            return { positions: [position, ...state.positions] };
        }
    }),
    removePosition: (positionKeyOrSymbol) => set((state) => ({
        positions: state.positions.filter(p => (p as any).position_key !== positionKeyOrSymbol && p.symbol !== positionKeyOrSymbol)
    })),
    addLog: (log) => set((state) => ({
        logs: [log, ...state.logs].slice(0, 100)
    })),
    setBalance: (balance, equity) => set((state) => ({
        balance: balance,
        equity: equity !== undefined ? equity : state.equity
    })),
    incrementDataVersion: () => set((state) => ({ dataVersion: state.dataVersion + 1 })),
    incrementLogVersion: () => set((state) => ({ logVersion: state.logVersion + 1 })),

    // Trade History & Bot Status
    setTradeHistory: (trades: Trade[]) => set({ tradeHistory: trades }),
    addTradeToHistory: (trade: Trade) => set((state) => ({ tradeHistory: [trade, ...state.tradeHistory].slice(0, 100) })),
    setBotRunning: (isRunning: boolean) => set({ botRunning: isRunning }),
    setAiStats: (stats) => set({ aiStats: stats }),
    setBotSettings: (settings) => set({ botSettings: settings }),
    setTradingMode: (mode) => set({ tradingMode: mode }),
    setMarketType: (type) => set({ marketType: type }),

    subscribe: (symbols: string[]) => set((state) => {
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
}));
