export interface Position {
    position_key?: string;  // Unique key for closing specific position
    symbol: string;
    side: "BUY" | "SELL";
    quantity: number;
    entry_price: number;
    current_price?: number;
    leverage?: number;
    unrealized_pnl?: number;
    unrealized_pnl_pct?: number;
    liquidation_price?: number;
    stop_loss?: number | null;
    take_profit?: number | null;
    market_condition?: string | null;
    opened_at?: string | null;
}

export interface Trade {
    id?: string;
    trade_id?: string;
    symbol: string;
    side: "BUY" | "SELL";
    quantity: number;
    entry_price: number;
    exit_price: number;
    leverage?: number;
    pnl: number;
    pnl_pct: number;
    timestamp?: number;
    opened_at?: string;
    closed_at?: string;
}

export interface Order {
    order_id: string;
    symbol: string;
    side: "BUY" | "SELL";
    order_type?: "MARKET" | "LIMIT";
    price: number;
    quantity: number;
    status: string;
    created_at: number;
}

export interface TickerData {
    price: string;
    priceChangePercent: string;
    high24h: string;
    low24h: string;
    volume24h: string;
}
