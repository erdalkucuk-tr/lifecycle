/**
 * Connection Store Types
 * Lifecycle Sovereign OS - WebSocket & Network State
 */

export interface LogEntry {
    id: string;
    timestamp: number;
    level: string;
    message: string;
    source: string;
}

export interface ConnectionState {
    isConnected: boolean;
    isReconnecting: boolean;
    reconnectAttempt: number;
    lastHeartbeat: number;
    latency: number;
    
    // Logs
    logs: LogEntry[];
    
    // Version tracking for optimistic updates
    dataVersion: number;
    logVersion: number;
}

export interface ConnectionActions {
    setConnected: (status: boolean) => void;
    setReconnecting: (status: boolean, attempt?: number) => void;
    setHeartbeat: (timestamp: number, latency?: number) => void;
    addLog: (log: LogEntry) => void;
    clearLogs: () => void;
    incrementDataVersion: () => void;
    incrementLogVersion: () => void;
}

export type ConnectionStore = ConnectionState & ConnectionActions;
