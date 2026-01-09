/**
 * Connection Store
 * Lifecycle Sovereign OS - WebSocket & Network State Management
 */

import { create } from 'zustand';
import { subscribeWithSelector } from 'zustand/middleware';
import type { ConnectionStore, LogEntry } from './types';

export const useConnectionStore = create<ConnectionStore>()(
    subscribeWithSelector((set) => ({
        // State
        isConnected: false,
        isReconnecting: false,
        reconnectAttempt: 0,
        lastHeartbeat: 0,
        latency: 0,
        logs: [],
        dataVersion: 0,
        logVersion: 0,

        // Actions
        setConnected: (status) => set({ 
            isConnected: status,
            isReconnecting: status ? false : undefined,
            reconnectAttempt: status ? 0 : undefined
        }),

        setReconnecting: (status, attempt = 0) => set({ 
            isReconnecting: status,
            reconnectAttempt: attempt
        }),

        setHeartbeat: (timestamp, latency) => set((state) => ({
            lastHeartbeat: timestamp,
            latency: latency ?? state.latency
        })),

        addLog: (log) => set((state) => ({
            logs: [log, ...state.logs].slice(0, 100)
        })),

        clearLogs: () => set({ logs: [] }),

        incrementDataVersion: () => set((state) => ({ 
            dataVersion: state.dataVersion + 1 
        })),

        incrementLogVersion: () => set((state) => ({ 
            logVersion: state.logVersion + 1 
        })),
    }))
);

// Selectors
export const selectIsConnected = (state: ConnectionStore) => state.isConnected;
export const selectIsReconnecting = (state: ConnectionStore) => state.isReconnecting;
export const selectLatency = (state: ConnectionStore) => state.latency;
export const selectLogs = (state: ConnectionStore) => state.logs;

export * from './types';
