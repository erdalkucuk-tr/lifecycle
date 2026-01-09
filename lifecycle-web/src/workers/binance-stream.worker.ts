import { toNumber } from "../utils/decimal";
/**
 * Binance WebSocket Stream Worker
 * Lifecycle Sovereign OS - Dedicated Thread for Real-time Market Data
 * 
 * Handles high-frequency price updates without blocking main thread.
 * Implements batching, throttling, and automatic reconnection.
 */

// Message types from main thread
type WorkerCommand = 
    | { type: 'CONNECT'; symbols: string[] }
    | { type: 'SUBSCRIBE'; symbols: string[] }
    | { type: 'UNSUBSCRIBE'; symbols: string[] }
    | { type: 'DISCONNECT' }
    | { type: 'SET_THROTTLE'; ms: number };

// Message types to main thread
type WorkerMessage =
    | { type: 'CONNECTED' }
    | { type: 'DISCONNECTED'; reason?: string }
    | { type: 'RECONNECTING'; attempt: number }
    | { type: 'PRICE_BATCH'; data: Record<string, number> }
    | { type: 'TICKER_BATCH'; data: Record<string, TickerData> }
    | { type: 'ERROR'; message: string };

interface TickerData {
    change: number;
    high: number;
    low: number;
    volume: number;
}

// Configuration
const BINANCE_WS_BASE = 'wss://stream.binance.com:9443/ws';
const RECONNECT_BASE_DELAY = 1000;
const RECONNECT_MAX_DELAY = 30000;
const DEFAULT_THROTTLE_MS = 100; // Batch updates every 100ms

// State
let ws: WebSocket | null = null;
let subscribedSymbols: Set<string> = new Set();
let reconnectAttempt = 0;
let reconnectTimeout: ReturnType<typeof setTimeout> | null = null;
let throttleMs = DEFAULT_THROTTLE_MS;

// Batching state
let priceBatch: Record<string, number> = {};
let tickerBatch: Record<string, TickerData> = {};
let batchTimeout: ReturnType<typeof setTimeout> | null = null;

/**
 * Calculate exponential backoff delay with jitter
 */
function getReconnectDelay(): number {
    const delay = Math.min(
        RECONNECT_BASE_DELAY * Math.pow(2, reconnectAttempt),
        RECONNECT_MAX_DELAY
    );
    return delay + Math.random() * 100;
}

/**
 * Flush batched data to main thread
 */
function flushBatch(): void {
    if (Object.keys(priceBatch).length > 0) {
        self.postMessage({ type: 'PRICE_BATCH', data: priceBatch } as WorkerMessage);
        priceBatch = {};
    }
    
    if (Object.keys(tickerBatch).length > 0) {
        self.postMessage({ type: 'TICKER_BATCH', data: tickerBatch } as WorkerMessage);
        tickerBatch = {};
    }
    
    batchTimeout = null;
}

/**
 * Schedule batch flush with throttling
 */
function scheduleBatchFlush(): void {
    if (!batchTimeout) {
        batchTimeout = setTimeout(flushBatch, throttleMs);
    }
}

/**
 * Build Binance combined stream URL
 */
function buildStreamUrl(symbols: string[]): string {
    if (symbols.length === 0) return '';
    
    const streams = symbols.flatMap(s => {
        const lower = s.toLowerCase();
        return [`${lower}@trade`, `${lower}@ticker`];
    });
    
    return `${BINANCE_WS_BASE}/${streams.join('/')}`;
}

/**
 * Connect to Binance WebSocket
 */
function connect(symbols: string[]): void {
    if (ws?.readyState === WebSocket.OPEN) {
        ws.close();
    }
    
    symbols.forEach(s => subscribedSymbols.add(s.toUpperCase()));
    
    if (subscribedSymbols.size === 0) return;
    
    const url = buildStreamUrl(Array.from(subscribedSymbols));
    
    try {
        ws = new WebSocket(url);
        
        ws.onopen = () => {
            reconnectAttempt = 0;
            self.postMessage({ type: 'CONNECTED' } as WorkerMessage);
        };
        
        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                
                // Handle combined stream format
                if (data.stream && data.data) {
                    handleStreamData(data.stream, data.data);
                } else if (data.e) {
                    // Direct stream format
                    handleEventData(data);
                }
            } catch (e) {
                // Silent parse error - continue processing
            }
        };
        
        ws.onclose = (event) => {
            self.postMessage({ 
                type: 'DISCONNECTED', 
                reason: event.reason || 'Connection closed' 
            } as WorkerMessage);
            
            // Auto-reconnect
            scheduleReconnect();
        };
        
        ws.onerror = () => {
            // Error will trigger onclose
        };
        
    } catch (e) {
        self.postMessage({ 
            type: 'ERROR', 
            message: `Connection failed: ${e}` 
        } as WorkerMessage);
        scheduleReconnect();
    }
}

/**
 * Handle combined stream data
 */
function handleStreamData(stream: string, data: any): void {
    const [symbol, streamType] = stream.split('@');
    const upperSymbol = symbol.toUpperCase();
    
    if (streamType === 'trade') {
        priceBatch[upperSymbol] = toNumber(data.p);
        scheduleBatchFlush();
    } else if (streamType === 'ticker') {
        tickerBatch[upperSymbol] = {
            change: toNumber(data.P),
            high: toNumber(data.h),
            low: toNumber(data.l),
            volume: toNumber(data.v)
        };
        scheduleBatchFlush();
    }
}

/**
 * Handle direct event data
 */
function handleEventData(data: any): void {
    const symbol = data.s?.toUpperCase();
    if (!symbol) return;
    
    if (data.e === 'trade') {
        priceBatch[symbol] = toNumber(data.p);
        scheduleBatchFlush();
    } else if (data.e === '24hrTicker') {
        tickerBatch[symbol] = {
            change: toNumber(data.P),
            high: toNumber(data.h),
            low: toNumber(data.l),
            volume: toNumber(data.v)
        };
        scheduleBatchFlush();
    }
}

/**
 * Schedule reconnection with exponential backoff
 */
function scheduleReconnect(): void {
    if (reconnectTimeout) {
        clearTimeout(reconnectTimeout);
    }
    
    if (subscribedSymbols.size === 0) return;
    
    reconnectAttempt++;
    const delay = getReconnectDelay();
    
    self.postMessage({ 
        type: 'RECONNECTING', 
        attempt: reconnectAttempt 
    } as WorkerMessage);
    
    reconnectTimeout = setTimeout(() => {
        connect(Array.from(subscribedSymbols));
    }, delay);
}

/**
 * Subscribe to additional symbols (requires reconnect)
 */
function subscribe(symbols: string[]): void {
    const newSymbols = symbols.filter(s => !subscribedSymbols.has(s.toUpperCase()));
    
    if (newSymbols.length === 0) return;
    
    newSymbols.forEach(s => subscribedSymbols.add(s.toUpperCase()));
    
    // Reconnect with new symbols
    if (ws?.readyState === WebSocket.OPEN) {
        ws.close();
    }
    connect(Array.from(subscribedSymbols));
}

/**
 * Unsubscribe from symbols
 */
function unsubscribe(symbols: string[]): void {
    symbols.forEach(s => subscribedSymbols.delete(s.toUpperCase()));
    
    if (subscribedSymbols.size === 0) {
        disconnect();
    } else if (ws?.readyState === WebSocket.OPEN) {
        ws.close();
        connect(Array.from(subscribedSymbols));
    }
}

/**
 * Disconnect and cleanup
 */
function disconnect(): void {
    if (reconnectTimeout) {
        clearTimeout(reconnectTimeout);
        reconnectTimeout = null;
    }
    
    if (batchTimeout) {
        clearTimeout(batchTimeout);
        batchTimeout = null;
    }
    
    if (ws) {
        ws.onclose = null; // Prevent reconnect
        ws.close();
        ws = null;
    }
    
    subscribedSymbols.clear();
    priceBatch = {};
    tickerBatch = {};
    reconnectAttempt = 0;
    
    self.postMessage({ type: 'DISCONNECTED', reason: 'Manual disconnect' } as WorkerMessage);
}

// Message handler from main thread
self.onmessage = (event: MessageEvent<WorkerCommand>) => {
    const { type } = event.data;
    
    switch (type) {
        case 'CONNECT':
            connect(event.data.symbols);
            break;
        case 'SUBSCRIBE':
            subscribe(event.data.symbols);
            break;
        case 'UNSUBSCRIBE':
            unsubscribe(event.data.symbols);
            break;
        case 'DISCONNECT':
            disconnect();
            break;
        case 'SET_THROTTLE':
            throttleMs = event.data.ms;
            break;
    }
};

export {};
