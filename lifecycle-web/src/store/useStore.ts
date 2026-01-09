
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
    filters?: Record<string, { passed: boolean; value: string }>;
    indicators?: Array<{ id: string; signal: string; value: number | string }>;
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
    position_key?: string;
    symbol: string;
    side?: "LONG" | "SHORT";
    quantity?: string;
    amount?: string;
    entry_price?: string;
    avg_entry_price?: string;
    current_price?: number;
    mark_price?: number;
    unrealized_pnl?: string;
    unrealized_pnl_pct?: string;
    liquidation_price?: string;
    leverage?: number;
    opened_at?: string;
    margin?: string;
    roe_pct?: number;
    price_change_24h?: number;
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
    dataVersion: number;
    logVersion: number;
    subscribedSymbols: string[];

    // ✅ Portfolio fields - LIVE ONLY (real Binance balance)
    balance: number;
    equity: number;

    // ✅ Wallet Balances (All coins from Binance)
    walletBalances: Record<string, { free: number; locked: number; total: number }>;

    // ✅ Core state
    tradeHistory: Trade[];
    botRunning: boolean;
    aiStats: { total_symbols: number; scanned_symbols: number; active_symbols: number };
    botSettings: any;

    // ✅ Market Type (LIVE only - no paper trading)
    marketType: "SPOT" | "FUTURES" | "HYBRID";

    // ✅ Absolute Sovereign Data
    sovereignState: {
        reserve: number;
        goalProgress: number;
        latency: number;
        status: string;
    };

    // ✅ Key Status for UI Logic
    hasApiKeys: boolean;

    // ✅ Binance API Connection (Independent of Bot Status)
    binanceConnected: boolean;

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
    setWalletBalances: (balances: Record<string, { free: number; locked: number; total: number }>) => void;

    // ✅ Actions
    setTradeHistory: (trades: Trade[]) => void;
    addTradeToHistory: (trade: Trade) => void;
    setBotRunning: (isRunning: boolean) => void;
    setAiStats: (stats: { total_symbols: number; scanned_symbols: number; active_symbols: number }) => void;
    setBotSettings: (settings: any) => void;
    setMarketType: (type: "SPOT" | "FUTURES" | "HYBRID") => void;
    setSovereignState: (state: { reserve: number; goalProgress: number; latency: number; status: string }) => void;
    setHasApiKeys: (hasKeys: boolean) => void;
    setBinanceConnected: (connected: boolean) => void;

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

    // ✅ LIVE MODE ONLY - Real Binance balance
    balance: 0,
    equity: 0,
    walletBalances: {},

    // Initial values
    tradeHistory: [],
    botRunning: false,
    aiStats: { total_symbols: 0, scanned_symbols: 0, active_symbols: 0 },
    botSettings: {},

    // ✅ LIVE ONLY - No paper trading
    marketType: "HYBRID",

    sovereignState: {
        reserve: 0,
        goalProgress: 0,
        latency: 0,
        status: "INIT"
    },
    hasApiKeys: false,
    binanceConnected: false,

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
        aiSignals: { ...state.aiSignals, [signal.symbol.toUpperCase()]: signal }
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
        const index = state.positions.findIndex(p =>
            (position.position_key && p.position_key === position.position_key) ||
            (!position.position_key && p.symbol === position.symbol)
        );

        if (index >= 0) {
            const newPositions = [...state.positions];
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
    setWalletBalances: (balances) => set({ walletBalances: balances }),
    incrementDataVersion: () => set((state) => ({ dataVersion: state.dataVersion + 1 })),
    incrementLogVersion: () => set((state) => ({ logVersion: state.logVersion + 1 })),

    // Trade History & Bot Status
    setTradeHistory: (trades: Trade[]) => set({ tradeHistory: trades }),
    addTradeToHistory: (trade: Trade) => set((state) => ({ tradeHistory: [trade, ...state.tradeHistory].slice(0, 100) })),
    setBotRunning: (isRunning: boolean) => set({ botRunning: isRunning }),
    setAiStats: (stats) => set({ aiStats: stats }),
    setBotSettings: (settings) => set({ botSettings: settings }),


    setMarketType: (type) => set({ marketType: type }),
    setSovereignState: (sovereignState) => set({ sovereignState }),
    setHasApiKeys: (hasKeys) => set({ hasApiKeys: hasKeys }),
    setBinanceConnected: (connected) => set({ binanceConnected: connected }),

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
