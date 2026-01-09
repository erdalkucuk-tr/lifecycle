"use client";

import { useEffect, useState, useCallback, useRef } from 'react';
import { useBackendWebSocket } from '@/providers/BackendWebSocketProvider';
import { useStore } from '@/store/useStore';

// =============================================================================
// FEATURE FLAGS HOOK
// =============================================================================

/**
 * Feature Flags State Shape
 */
export interface FeatureFlags {
    // Trading Features
    spot_trading_enabled: boolean;
    futures_trading_enabled: boolean;
    live_mode_enabled: boolean;

    // AI Features
    ai_analysis_enabled: boolean;
    ai_auto_trade_enabled: boolean;

    // System Features
    websocket_streaming: boolean;
    maintenance_mode: boolean;
    system_healthy: boolean;

    // UI Features
    advanced_charts_enabled: boolean;
    telegram_alerts_enabled: boolean;

    // Timestamp of last update
    last_updated: number;
}

const DEFAULT_FLAGS: FeatureFlags = {
    spot_trading_enabled: true,
    futures_trading_enabled: true,
    live_mode_enabled: true,
    ai_analysis_enabled: true,
    ai_auto_trade_enabled: false,
    websocket_streaming: true,
    maintenance_mode: false,
    system_healthy: true,
    advanced_charts_enabled: true,
    telegram_alerts_enabled: false,
    last_updated: Date.now(),
};

/**
 * useFeatureFlags - Reactive hook that subscribes to backend feature flag changes.
 * 
 * When the backend broadcasts a feature_flags update via WebSocket,
 * this hook automatically updates the local state, triggering UI re-renders.
 * 
 * @example
 * ```tsx
 * function TradingPage() {
 *   const { flags, isLoading } = useFeatureFlags();
 *   
 *   if (flags.maintenance_mode) {
 *     return <MaintenanceOverlay />;
 *   }
 *   
 *   if (!flags.spot_trading_enabled) {
 *     return <FeatureDisabledBanner feature="Spot Trading" />;
 *   }
 *   
 *   return <TradingUI />;
 * }
 * ```
 */
export function useFeatureFlags() {
    const [flags, setFlags] = useState<FeatureFlags>(DEFAULT_FLAGS);
    const [isLoading, setIsLoading] = useState(true);
    const { lastMessage, connected } = useBackendWebSocket();

    // Process feature flags from WebSocket messages
    useEffect(() => {
        if (!lastMessage) return;

        try {
            const data = typeof lastMessage.data === 'string'
                ? JSON.parse(lastMessage.data)
                : lastMessage.data;

            // Check if this is a feature_flags message
            if (data.type === 'feature_flags' || data.event === 'feature_flags') {
                const newFlags: FeatureFlags = {
                    ...DEFAULT_FLAGS,
                    ...data.payload,
                    ...data.flags,
                    last_updated: Date.now(),
                };

                setFlags(newFlags);
                setIsLoading(false);

                // Log flag changes for debugging
                // console.debug('[useFeatureFlags] Updated:', newFlags);

            }

            // Also check for system_state messages
            if (data.type === 'system_state' || data.event === 'system_state') {
                setFlags(prev => ({
                    ...prev,
                    system_healthy: data.healthy ?? data.status === 'healthy',
                    maintenance_mode: data.maintenance ?? false,
                    last_updated: Date.now(),
                }));
            }
        } catch {
            // Ignore parse errors - not all messages are JSON
        }
    }, [lastMessage]);

    // Request initial flags on connect
    useEffect(() => {
        if (connected) {
            // Initial flags will come from the welcome/init message
            setIsLoading(false);
        }
    }, [connected]);

    return {
        flags,
        isLoading,
        isConnected: connected,
    };
}

// =============================================================================
// SYSTEM STATE HOOK
// =============================================================================

export interface SystemState {
    status: 'healthy' | 'degraded' | 'offline' | 'maintenance';
    cpu_usage: number;
    memory_usage: number;
    active_connections: number;
    redis_connected: boolean;
    database_connected: boolean;
    rust_core_connected: boolean;
    last_heartbeat: number;
}

const DEFAULT_SYSTEM_STATE: SystemState = {
    status: 'healthy',
    cpu_usage: 0,
    memory_usage: 0,
    active_connections: 0,
    redis_connected: true,
    database_connected: true,
    rust_core_connected: true,
    last_heartbeat: Date.now(),
};

/**
 * useSystemState - Real-time system health awareness.
 * 
 * Monitors backend health broadcasts and updates local state.
 * Useful for showing system status indicators and triggering alerts.
 */
export function useSystemState() {
    const [state, setState] = useState<SystemState>(DEFAULT_SYSTEM_STATE);
    const { lastMessage, connected } = useBackendWebSocket();

    useEffect(() => {
        if (!lastMessage) return;

        try {
            const data = typeof lastMessage.data === 'string'
                ? JSON.parse(lastMessage.data)
                : lastMessage.data;

            if (data.type === 'health' || data.type === 'system_health' || data.event === 'health') {
                setState({
                    status: data.status ?? 'healthy',
                    cpu_usage: data.cpu_usage ?? data.cpu ?? 0,
                    memory_usage: data.memory_usage ?? data.memory ?? 0,
                    active_connections: data.connections ?? data.active_connections ?? 0,
                    redis_connected: data.redis_connected ?? data.redis ?? true,
                    database_connected: data.database_connected ?? data.db ?? true,
                    rust_core_connected: data.rust_core_connected ?? data.rust ?? true,
                    last_heartbeat: Date.now(),
                });
            }
        } catch {
            // Ignore
        }
    }, [lastMessage]);

    // Check for stale heartbeat (offline detection)
    useEffect(() => {
        const interval = setInterval(() => {
            const age = Date.now() - state.last_heartbeat;
            if (age > 30000 && connected) { // 30 seconds without heartbeat
                setState(prev => ({
                    ...prev,
                    status: 'degraded',
                }));
            }
        }, 5000);

        return () => clearInterval(interval);
    }, [state.last_heartbeat, connected]);

    return {
        state,
        isHealthy: state.status === 'healthy',
        isDegraded: state.status === 'degraded',
        isOffline: state.status === 'offline' || !connected,
        isMaintenance: state.status === 'maintenance',
    };
}

// =============================================================================
// ATOMIC EXECUTION HOOK
// =============================================================================

export interface ExecutionState {
    // Current execution
    is_executing: boolean;
    current_execution_id: string | null;

    // Last execution result
    last_result: 'success' | 'failed' | 'rollback' | null;
    last_error: string | null;

    // Statistics
    total_executions: number;
    successful_executions: number;
    failed_executions: number;

    // Circuit breaker
    circuit_breaker_active: boolean;
    circuit_breaker_remaining_secs: number;
}

const DEFAULT_EXECUTION_STATE: ExecutionState = {
    is_executing: false,
    current_execution_id: null,
    last_result: null,
    last_error: null,
    total_executions: 0,
    successful_executions: 0,
    failed_executions: 0,
    circuit_breaker_active: false,
    circuit_breaker_remaining_secs: 0,
};

/**
 * useAtomicExecution - Tracks atomic execution state and errors.
 * 
 * Provides real-time visibility into the execution pipeline,
 * including circuit breaker status and error tracking.
 */
export function useAtomicExecution() {
    const [state, setState] = useState<ExecutionState>(DEFAULT_EXECUTION_STATE);
    const { lastMessage, sendCommand } = useBackendWebSocket();

    useEffect(() => {
        if (!lastMessage) return;

        try {
            const data = typeof lastMessage.data === 'string'
                ? JSON.parse(lastMessage.data)
                : lastMessage.data;

            // Execution started
            if (data.type === 'execution_started' || data.event === 'execution_started') {
                setState(prev => ({
                    ...prev,
                    is_executing: true,
                    current_execution_id: data.execution_id ?? null,
                }));
            }

            // Execution completed
            if (data.type === 'execution_completed' || data.event === 'execution_completed') {
                const success = data.success ?? data.status === 'success';
                setState(prev => ({
                    ...prev,
                    is_executing: false,
                    current_execution_id: null,
                    last_result: success ? 'success' : 'failed',
                    last_error: data.error ?? null,
                    total_executions: prev.total_executions + 1,
                    successful_executions: success ? prev.successful_executions + 1 : prev.successful_executions,
                    failed_executions: !success ? prev.failed_executions + 1 : prev.failed_executions,
                }));
            }

            // Rollback
            if (data.type === 'execution_rollback' || data.event === 'execution_rollback') {
                setState(prev => ({
                    ...prev,
                    is_executing: false,
                    current_execution_id: null,
                    last_result: 'rollback',
                    last_error: data.reason ?? 'Execution rolled back',
                    failed_executions: prev.failed_executions + 1,
                }));
            }

            // Circuit breaker
            if (data.type === 'circuit_breaker' || data.event === 'circuit_breaker') {
                setState(prev => ({
                    ...prev,
                    circuit_breaker_active: data.active ?? true,
                    circuit_breaker_remaining_secs: data.remaining_secs ?? 30,
                }));
            }
        } catch {
            // Ignore
        }
    }, [lastMessage]);

    // Countdown for circuit breaker
    useEffect(() => {
        if (!state.circuit_breaker_active || state.circuit_breaker_remaining_secs <= 0) return;

        const interval = setInterval(() => {
            setState(prev => {
                const remaining = prev.circuit_breaker_remaining_secs - 1;
                return {
                    ...prev,
                    circuit_breaker_remaining_secs: remaining,
                    circuit_breaker_active: remaining > 0,
                };
            });
        }, 1000);

        return () => clearInterval(interval);
    }, [state.circuit_breaker_active, state.circuit_breaker_remaining_secs]);

    // Reset circuit breaker (admin only)
    const resetCircuitBreaker = useCallback(async () => {
        try {
            await sendCommand('reset_circuit_breaker', {});
        } catch (error) {
            // console.error('Failed to reset circuit breaker:', error);

        }
    }, [sendCommand]);

    return {
        state,
        isExecuting: state.is_executing,
        hasError: state.last_result === 'failed' || state.last_result === 'rollback',
        isCircuitBreakerActive: state.circuit_breaker_active,
        resetCircuitBreaker,
    };
}

// =============================================================================
// OPTIMISTIC UPDATE HOOK
// =============================================================================

interface PendingUpdate<T> {
    id: string;
    optimisticValue: T;
    timestamp: number;
}

/**
 * useOptimisticState - Provides optimistic updates with automatic rollback.
 * 
 * Apply changes immediately to the UI, then confirm/rollback on WebSocket response.
 * 
 * @example
 * ```tsx
 * function OrderButton() {
 *   const { value, update, isPending } = useOptimisticState<Order | null>(null);
 *   
 *   const placeOrder = async () => {
 *     const optimisticOrder = { id: 'temp', status: 'pending', ... };
 *     update('order_123', optimisticOrder);
 *     // Real order will be confirmed/rejected via WebSocket
 *   };
 *   
 *   return (
 *     <button onClick={placeOrder} disabled={isPending}>
 *       {isPending ? 'Placing...' : 'Place Order'}
 *     </button>
 *   );
 * }
 * ```
 */
export function useOptimisticState<T>(initialValue: T) {
    const [value, setValue] = useState<T>(initialValue);
    const [pending, setPending] = useState<PendingUpdate<T> | null>(null);
    const { lastMessage } = useBackendWebSocket();
    const previousValue = useRef<T>(initialValue);

    // Listen for confirmation/rejection
    useEffect(() => {
        if (!lastMessage || !pending) return;

        try {
            const data = typeof lastMessage.data === 'string'
                ? JSON.parse(lastMessage.data)
                : lastMessage.data;

            const correlationId = data.correlation_id ?? data.request_id ?? data.id;

            if (correlationId === pending.id) {
                if (data.success || data.status === 'success' || data.type === 'confirmed') {
                    // Confirmed - keep the optimistic value
                    previousValue.current = pending.optimisticValue;
                    setPending(null);
                } else {
                    // Rejected - rollback to previous value
                    setValue(previousValue.current);
                    setPending(null);
                }
            }
        } catch {
            // Ignore
        }
    }, [lastMessage, pending]);

    // Timeout for pending updates (auto-rollback after 10s)
    useEffect(() => {
        if (!pending) return;

        const timeout = setTimeout(() => {
            if (Date.now() - pending.timestamp > 10000) {
                setValue(previousValue.current);
                setPending(null);
                // console.warn('[useOptimisticState] Update timed out, rolled back:', pending.id);

            }
        }, 10000);

        return () => clearTimeout(timeout);
    }, [pending]);

    const update = useCallback((id: string, optimisticValue: T) => {
        previousValue.current = value;
        setValue(optimisticValue);
        setPending({
            id,
            optimisticValue,
            timestamp: Date.now(),
        });
    }, [value]);

    const reset = useCallback(() => {
        setValue(initialValue);
        setPending(null);
        previousValue.current = initialValue;
    }, [initialValue]);

    return {
        value,
        update,
        reset,
        isPending: pending !== null,
        pendingId: pending?.id ?? null,
    };
}

// =============================================================================
// STATE RECONCILIATION HOOK
// =============================================================================

/**
 * useStateReconciliation - Re-syncs state on WebSocket reconnection.
 * 
 * Automatically requests fresh state from backend after reconnecting,
 * ensuring the UI is always synchronized with the server.
 */
export function useStateReconciliation(onReconcile: () => void) {
    const { connected } = useBackendWebSocket();
    const wasConnected = useRef(false);

    useEffect(() => {
        // Detect reconnection (was disconnected, now connected)
        if (!wasConnected.current && connected) {
            // Small delay to let WebSocket stabilize
            const timeout = setTimeout(() => {
                // console.info('[useStateReconciliation] Reconnected, triggering reconciliation');

                onReconcile();
            }, 500);

            return () => clearTimeout(timeout);
        }

        wasConnected.current = connected;
    }, [connected, onReconcile]);
}

export default {
    useFeatureFlags,
    useSystemState,
    useAtomicExecution,
    useOptimisticState,
    useStateReconciliation,
};
