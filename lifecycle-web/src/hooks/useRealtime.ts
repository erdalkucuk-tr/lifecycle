"use client";

import { useEffect, useRef } from 'react';
import { useStore } from '@/store/useStore';

interface UseRealtimeOptions {
    /** Listen to dataVersion changes from WebSocket */
    listenToData?: boolean;
    /** Listen to logVersion changes from WebSocket */
    listenToLogs?: boolean;
}

/**
 * Custom hook for real-time data fetching with WebSocket support.
 * Fetches data on mount and when WebSocket events trigger version changes.
 * NO POLLING - purely event-driven updates.
 * 
 * @param fetchFn - The async function to fetch data
 * @param options - Configuration options
 * 
 * @example
 * useRealtime(fetchTrades, { listenToData: true });
 */
export function useRealtime(
    fetchFn: () => Promise<void>,
    options: UseRealtimeOptions = {}
) {
    const {
        listenToData = false,
        listenToLogs = false,
    } = options;

    const { dataVersion, logVersion } = useStore();
    const fetchRef = useRef(fetchFn);
    fetchRef.current = fetchFn;

    // Initial fetch on mount
    useEffect(() => {
        fetchRef.current();
    }, []);

    // WebSocket-triggered updates for data changes
    useEffect(() => {
        if (listenToData && dataVersion > 0) {
            fetchRef.current();
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [dataVersion, listenToData]);

    // WebSocket-triggered updates for log changes
    useEffect(() => {
        if (listenToLogs && logVersion > 0) {
            fetchRef.current();
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [logVersion, listenToLogs]);
}

export default useRealtime;
