/**
 * Trading Store Types
 * Lifecycle Sovereign OS - Feature-based State Management
 */

export interface Execution {
    execution_id: string;
    symbol: string;
    side: "BUY" | "SELL";
    filled_quantity: string;
    filled_price: string;
    status: string;
    timestamp: number;
}

export interface AISignal {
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

export interface Order {
    order_id: string;
    symbol: string;
    side: "BUY" | "SELL";
    quantity: string;
    price: string;
    status: string;
    type: string;
    created_at: number;
}

export interface Position {
    position_key?: string;
    symbol: string;
    side?: "LONG" | "SHORT";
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

export type Trade = {
    trade_id: string;
    symbol: string;
    side: "BUY" | "SELL";
    quantity: string;
    price: string;
    pnl?: string;
    timestamp: number;
};

export interface TradingState {
    // Orders & Positions
    orders: Order[];
    positions: Position[];
    executions: Execution[];
    tradeHistory: Trade[];
    
    // AI Signals
    aiSignals: Record<string, AISignal>;
    aiStats: { total_symbols: number; scanned_symbols: number; active_symbols: number };
    
    // Bot State
    botRunning: boolean;
    botSettings: Record<string, unknown>;
    marketType: "SPOT" | "FUTURES" | "HYBRID";
}

export interface TradingActions {
    // Orders
    setOrders: (orders: Order[]) => void;
    updateOrder: (order: Order) => void;
    
    // Positions
    setPositions: (positions: Position[]) => void;
    updatePosition: (position: Partial<Position> & { symbol: string }) => void;
    removePosition: (key: string) => void;
    
    // Executions
    addExecution: (exec: Execution) => void;
    
    // Trade History
    setTradeHistory: (trades: Trade[]) => void;
    addTradeToHistory: (trade: Trade) => void;
    
    // AI Signals
    setAISignal: (signal: AISignal) => void;
    setAiStats: (stats: { total_symbols: number; scanned_symbols: number; active_symbols: number }) => void;
    
    // Bot Control
    setBotRunning: (isRunning: boolean) => void;
    setBotSettings: (settings: Record<string, unknown>) => void;
    setMarketType: (type: "SPOT" | "FUTURES" | "HYBRID") => void;
}

export type TradingStore = TradingState & TradingActions;
