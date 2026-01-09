"use client";

import { useEffect, useRef, useCallback } from 'react';
import { useStore } from '@/store/useStore';
import { toNumber } from "../utils/decimal";
import { BINANCE_CONFIG, WS_CONFIG } from '@/lib/config';

const WS_URL = BINANCE_CONFIG.WS_BASE;

export const WebSocketProvider = ({ children }: { children: React.ReactNode }) => {
    const wsRef = useRef<WebSocket | null>(null);
    const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
    const isMountedRef = useRef(true);
    const reconnectAttemptsRef = useRef(0);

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

    // Connect Function with central config
    const connect = useCallback(() => {
        if (!isMountedRef.current) return;
        
        if (reconnectAttemptsRef.current >= WS_CONFIG.maxReconnectAttempts) {
            console.error('[WS] Max reconnect attempts reached');
            return;
        }

        const ws = new WebSocket(WS_URL);
        wsRef.current = ws;

        ws.onopen = () => {
            setConnected(true);
            reconnectAttemptsRef.current = 0;

            // On re-connect, subscribe to all symbols currently in the global state
            const currentSymbols = useStore.getState().subscribedSymbols;
            if (currentSymbols.length > 0) {
                const params = currentSymbols.map(s => `${s.toLowerCase()}@ticker`);
                ws.send(JSON.stringify({
                    method: "SUBSCRIBE",
                    params: params,
                    id: Date.now()
                }));
                activeSubscriptionsRef.current = new Set(currentSymbols.map(s => s.toUpperCase()));
            }
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);

                if (data.e === '24hrTicker' && data.s) {
                    const symbol = data.s.toUpperCase();
                    const price = toNumber(data.c);
                    const now = Date.now();

                    // Throttle updates to 500ms per symbol
                    if (!lastUpdateRef.current[symbol] || now - lastUpdateRef.current[symbol] > 500) {
                        setPrice(symbol, price);
                        setTicker(symbol, {
                            change: toNumber(data.P || '0'),
                            high: toNumber(data.h || '0'),
                            low: toNumber(data.l || '0'),
                            volume: toNumber(data.q || '0') / 1000000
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

            if (isMountedRef.current) {
                reconnectAttemptsRef.current++;
                if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
                reconnectTimeoutRef.current = setTimeout(connect, WS_CONFIG.reconnectInterval);
            }
        };
    }, [setConnected, setPrice, setTicker]);

    // Effect to manage connection lifecycle
    useEffect(() => {
        isMountedRef.current = true;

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

    // Effect to sync SubscribedSymbols state with WebSocket
    useEffect(() => {
        const ws = wsRef.current;
        if (!ws || ws.readyState !== WebSocket.OPEN) return;

        const desiredSymbols = new Set(subscribedSymbols.map(s => s.toUpperCase()));
        const activeSymbols = activeSubscriptionsRef.current;

        const toAdd = Array.from(desiredSymbols).filter(s => !activeSymbols.has(s));
        const toRemove = Array.from(activeSymbols).filter(s => !desiredSymbols.has(s));

        if (toAdd.length > 0) {
            const params = toAdd.map(s => `${s.toLowerCase()}@ticker`);
            ws.send(JSON.stringify({
                method: "SUBSCRIBE",
                params: params,
                id: Date.now()
            }));
            toAdd.forEach(s => activeSymbols.add(s.toUpperCase()));
        }

        if (toRemove.length > 0) {
            const params = toRemove.map(s => `${s.toLowerCase()}@ticker`);
            ws.send(JSON.stringify({
                method: "UNSUBSCRIBE",
                params: params,
                id: Date.now()
            }));
            toRemove.forEach(s => activeSymbols.delete(s.toUpperCase()));
        }

    }, [subscribedSymbols]);

    return <>{children}</>;
};
