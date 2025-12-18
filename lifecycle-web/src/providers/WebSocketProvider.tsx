"use client";

import { useEffect, useRef, useCallback } from 'react';
import { useStore } from '@/store/useStore';

const WS_URL = 'wss://stream.binance.com:9443/ws';

export const WebSocketProvider = ({ children }: { children: React.ReactNode }) => {
    const wsRef = useRef<WebSocket | null>(null);
    const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
    const isMountedRef = useRef(true); // Track mount state for React Strict Mode

    // Global Store
    const {
        setConnected,
        setPrice,
        setTicker,
        subscribedSymbols,
        subscribe
    } = useStore();

    // Throttle refs to prevent React render spam
    const lastUpdateRef = useRef<Record<string, number>>({});

    // Track what is currently subscribed on the socket to manage diffs
    const activeSubscriptionsRef = useRef<Set<string>>(new Set());

    // 1. Initial Default Subscription (Run once) removed
    // Subscriptions are now fully dynamic and managed by the DashboardPage or specific components.

    // 2. Connect Function
    const connect = useCallback(() => {
        if (!isMountedRef.current) return; // Don't connect if already unmounted

        const url = WS_URL;
        console.log('[WS] Connecting to Binance WebSocket...');

        const ws = new WebSocket(url);
        wsRef.current = ws;

        ws.onopen = () => {
            console.log('[WS] Connected to Binance');
            setConnected(true);

            // On re-connect, subscribe to all symbols currently in the global state
            const currentSymbols = useStore.getState().subscribedSymbols;
            if (currentSymbols.length > 0) {
                // Binance requires lowercase for stream names
                const params = currentSymbols.map(s => `${s.toLowerCase()}@ticker`);
                ws.send(JSON.stringify({
                    method: "SUBSCRIBE",
                    params: params,
                    id: Date.now()
                }));
                // Store as uppercase for consistent lookup
                activeSubscriptionsRef.current = new Set(currentSymbols.map(s => s.toUpperCase()));
                console.log('[WS] Resubscribed to:', currentSymbols.length, 'symbols:', currentSymbols);
            }
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);

                // Handle ticker events
                // Ticker event type is "24hrTicker"
                if (data.e === '24hrTicker' && data.s) {
                    const symbol = data.s.toUpperCase(); // Use UPPERCASE to match store and position symbols
                    const price = parseFloat(data.c);
                    const now = Date.now();

                    // Throttle updates to 500ms per symbol to reduce React re-renders
                    if (!lastUpdateRef.current[symbol] || now - lastUpdateRef.current[symbol] > 500) {
                        // Debug log for first few updates per symbol
                        if (!lastUpdateRef.current[symbol]) {
                            console.log(`[WS] 📈 First ticker: ${symbol} price=${price} high=${data.h} low=${data.l} quoteVol=${data.q}`);
                        }
                        setPrice(symbol, price);
                        setTicker(symbol, {
                            change: parseFloat(data.P || '0'),
                            high: parseFloat(data.h || '0'),
                            low: parseFloat(data.l || '0'),
                            volume: parseFloat(data.q || '0') / 1000000 // Quote volume in millions (USDT)
                        });
                        lastUpdateRef.current[symbol] = now;
                    }
                }
            } catch (e) {
                console.error('[WS] Parse error:', e);
            }
        };

        ws.onerror = () => {
            // Silently handle - reconnect will happen automatically
        };

        ws.onclose = () => {
            setConnected(false);
            wsRef.current = null;
            activeSubscriptionsRef.current.clear();

            // Only reconnect if still mounted
            if (isMountedRef.current) {
                if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
                reconnectTimeoutRef.current = setTimeout(connect, 3000);
            }
        };
    }, [setConnected, setPrice, setTicker]);

    // 3. Effect to manage connection lifecycle
    useEffect(() => {
        isMountedRef.current = true;

        // Debounce connection to avoid React Strict Mode double-connect issues
        const connectTimeout = setTimeout(() => {
            if (isMountedRef.current) {
                connect();
            }
        }, 50);

        return () => {
            isMountedRef.current = false;
            clearTimeout(connectTimeout);

            if (wsRef.current) {
                wsRef.current.onerror = null;
                wsRef.current.onclose = null;
                wsRef.current.close();
            }
            if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
        };
    }, [connect]);

    // 4. Effect to sync SubscribedSymbols state with WebSocket
    useEffect(() => {
        const ws = wsRef.current;
        if (!ws || ws.readyState !== WebSocket.OPEN) return;

        // Normalize all symbols to uppercase for consistent comparison
        const desiredSymbols = new Set(subscribedSymbols.map(s => s.toUpperCase()));
        const activeSymbols = activeSubscriptionsRef.current; // What socket thinks it has (uppercase)

        // Find symbols to add (in desired but not in active)
        const toAdd = Array.from(desiredSymbols).filter(s => !activeSymbols.has(s));

        // Find symbols to remove (in active but not in desired)
        const toRemove = Array.from(activeSymbols).filter(s => !desiredSymbols.has(s));

        if (toAdd.length > 0) {
            // Binance requires lowercase for stream names
            const params = toAdd.map(s => `${s.toLowerCase()}@ticker`);
            ws.send(JSON.stringify({
                method: "SUBSCRIBE",
                params: params,
                id: Date.now()
            }));
            // Store as uppercase for consistent lookup
            toAdd.forEach(s => activeSymbols.add(s.toUpperCase()));
            console.log(`[WS] +Subscribed to ${toAdd.length} symbols:`, toAdd);
        }

        if (toRemove.length > 0) {
            const params = toRemove.map(s => `${s.toLowerCase()}@ticker`);
            ws.send(JSON.stringify({
                method: "UNSUBSCRIBE",
                params: params,
                id: Date.now()
            }));
            toRemove.forEach(s => activeSymbols.delete(s.toUpperCase()));
            console.log(`[WS] -Unsubscribed from ${toRemove.length} symbols:`, toRemove);
        }

    }, [subscribedSymbols]);

    return <>{children}</>;
};
