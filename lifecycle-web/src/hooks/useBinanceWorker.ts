/**
 * Binance Worker Hook
 * Lifecycle Sovereign OS - Web Worker Integration for Real-time Data
 */

import { useEffect, useRef, useCallback } from 'react';
import { useMarketStore } from '@/store/market';

interface WorkerMessage {
    type: 'CONNECTED' | 'DISCONNECTED' | 'RECONNECTING' | 'PRICE_BATCH' | 'TICKER_BATCH' | 'ERROR';
    data?: Record<string, number | { change: number; high: number; low: number; volume: number }>;
    attempt?: number;
    reason?: string;
    message?: string;
}

interface UseBinanceWorkerOptions {
    symbols?: string[];
    throttleMs?: number;
    enabled?: boolean;
}

export function useBinanceWorker(options: UseBinanceWorkerOptions = {}) {
    const { symbols = [], throttleMs = 100, enabled = true } = options;
    const workerRef = useRef<Worker | null>(null);
    const { setBatchPrices, setBatchTickers } = useMarketStore();

    // Initialize worker
    useEffect(() => {
        if (!enabled || typeof window === 'undefined') return;

        try {
            workerRef.current = new Worker(
                new URL('../workers/binance-stream.worker.ts', import.meta.url)
            );

            workerRef.current.onmessage = (event: MessageEvent<WorkerMessage>) => {
                const { type, data } = event.data;

                switch (type) {
                    case 'PRICE_BATCH':
                        if (data) setBatchPrices(data as Record<string, number>);
                        break;
                    case 'TICKER_BATCH':
                        if (data) setBatchTickers(data as Record<string, { change: number; high: number; low: number; volume: number }>);
                        break;
                    case 'CONNECTED':
                    case 'DISCONNECTED':
                    case 'RECONNECTING':
                    case 'ERROR':
                        // Connection state handled internally by worker
                        break;
                }
            };

            // Set throttle
            workerRef.current.postMessage({ type: 'SET_THROTTLE', ms: throttleMs });

        } catch (e) {
            // console.warn('[BinanceWorker] Worker initialization failed, falling back to main thread');

        }

        return () => {
            workerRef.current?.postMessage({ type: 'DISCONNECT' });
            workerRef.current?.terminate();
            workerRef.current = null;
        };
    }, [enabled, throttleMs, setBatchPrices, setBatchTickers]);

    // Handle symbol changes
    useEffect(() => {
        if (!workerRef.current || symbols.length === 0) return;

        workerRef.current.postMessage({ type: 'CONNECT', symbols });
    }, [symbols]);

    const subscribe = useCallback((newSymbols: string[]) => {
        workerRef.current?.postMessage({ type: 'SUBSCRIBE', symbols: newSymbols });
    }, []);

    const unsubscribe = useCallback((removeSymbols: string[]) => {
        workerRef.current?.postMessage({ type: 'UNSUBSCRIBE', symbols: removeSymbols });
    }, []);

    return { subscribe, unsubscribe };
}

export default useBinanceWorker;
