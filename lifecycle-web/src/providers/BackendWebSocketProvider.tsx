"use client";

import React, { createContext, useContext, useEffect, useRef, useState, useCallback } from 'react';
import { useAuth } from './AuthProvider';
import { useStore } from '@/store/useStore';
import { ENDPOINTS } from '@/utils/endpoints';
import { NETWORK_CONFIG, MESSAGE_TYPES } from '@/lib/constants';
import { useQueryClient } from '@tanstack/react-query';
import { toNumber } from "../utils/decimal";

/**
 * Reconnection Configuration
 * Exponential backoff: 1s, 2s, 4s, 8s, max 30s
 */
const RECONNECT_CONFIG = {
    baseDelay: 1000,
    maxDelay: 30000,
    maxAttempts: NETWORK_CONFIG.MAX_RECONNECT_ATTEMPTS,
};

/**
 * Heartbeat Configuration
 */
const HEARTBEAT_CONFIG = {
    interval: 30000,      // Send ping every 30s
    timeout: 10000,       // Wait 10s for pong
    missedThreshold: 3,   // Reconnect after 3 missed pongs
};

const calculateBackoffDelay = (attempt: number): number => {
    const delay = Math.min(
        RECONNECT_CONFIG.baseDelay * Math.pow(2, attempt),
        RECONNECT_CONFIG.maxDelay
    );
    return delay + Math.random() * 100;
};

interface BackendWebSocketContextType {
    connected: boolean;
    lastMessage: MessageEvent | null;
    sendMessage: (data: any) => void;
    sendCommand: <T = any>(command: string, data: any, timeout?: number) => Promise<T>;
    reconnectAttempt: number;
    isReconnecting: boolean;
    latency: number;
}

const BackendWebSocketContext = createContext<BackendWebSocketContextType>({
    connected: false,
    lastMessage: null,
    sendMessage: () => { },
    sendCommand: async () => { throw new Error("Not connected"); },
    reconnectAttempt: 0,
    isReconnecting: false,
    latency: 0,
});

export const useBackendWebSocket = () => useContext(BackendWebSocketContext);

export const BackendWebSocketProvider = ({ children }: { children: React.ReactNode }) => {
    const [connected, setConnected] = useState(false);
    const [lastMessage, setLastMessage] = useState<MessageEvent | null>(null);
    const [reconnectAttempt, setReconnectAttempt] = useState(0);
    const [isReconnecting, setIsReconnecting] = useState(false);
    const [latency, setLatency] = useState(0);
    
    const wsRef = useRef<WebSocket | null>(null);
    const isMountedRef = useRef(true);
    const reconnectAttemptRef = useRef(0);
    const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
    
    // Heartbeat refs
    const heartbeatIntervalRef = useRef<NodeJS.Timeout | null>(null);
    const heartbeatTimeoutRef = useRef<NodeJS.Timeout | null>(null);
    const missedHeartbeatsRef = useRef(0);
    const lastPingTimeRef = useRef(0);
    
    const { token } = useAuth();
    const queryClient = useQueryClient();
    
    const {
        updateOrder, updatePosition, removePosition, setBalance,
        setPositions, setOrders, setTradeHistory, addTradeToHistory,
        setBotRunning, addLog, incrementDataVersion, incrementLogVersion,
        setAiStats, setBotSettings, setMarketType, setAISignal,
        subscribedSymbols, setPrice, setTicker, setConnected: setStoreConnected,
        setSovereignState
    } = useStore();

    const pendingCommandsRef = useRef<Map<string, {
        resolve: (value: any) => void;
        reject: (error: any) => void;
        timeout: NodeJS.Timeout;
    }>>(new Map());

    const getWsUrl = () => ENDPOINTS.WS.V1;

    /**
     * Start heartbeat mechanism
     */
    const startHeartbeat = useCallback(() => {
        // Clear existing
        if (heartbeatIntervalRef.current) clearInterval(heartbeatIntervalRef.current);
        if (heartbeatTimeoutRef.current) clearTimeout(heartbeatTimeoutRef.current);
        
        missedHeartbeatsRef.current = 0;
        
        heartbeatIntervalRef.current = setInterval(() => {
            if (wsRef.current?.readyState === WebSocket.OPEN) {
                lastPingTimeRef.current = Date.now();
                wsRef.current.send(JSON.stringify({ type: "PING", timestamp: lastPingTimeRef.current }));
                
                // Set timeout for pong response
                heartbeatTimeoutRef.current = setTimeout(() => {
                    missedHeartbeatsRef.current++;
                    
                    if (missedHeartbeatsRef.current >= HEARTBEAT_CONFIG.missedThreshold) {
                        // Force reconnect
                        wsRef.current?.close();
                    }
                }, HEARTBEAT_CONFIG.timeout);
            }
        }, HEARTBEAT_CONFIG.interval);
    }, []);

    /**
     * Stop heartbeat mechanism
     */
    const stopHeartbeat = useCallback(() => {
        if (heartbeatIntervalRef.current) {
            clearInterval(heartbeatIntervalRef.current);
            heartbeatIntervalRef.current = null;
        }
        if (heartbeatTimeoutRef.current) {
            clearTimeout(heartbeatTimeoutRef.current);
            heartbeatTimeoutRef.current = null;
        }
    }, []);

    /**
     * Handle pong response
     */
    const handlePong = useCallback((data: any) => {
        if (heartbeatTimeoutRef.current) {
            clearTimeout(heartbeatTimeoutRef.current);
            heartbeatTimeoutRef.current = null;
        }
        
        missedHeartbeatsRef.current = 0;
        
        // Calculate latency
        if (lastPingTimeRef.current > 0) {
            const currentLatency = Date.now() - lastPingTimeRef.current;
            setLatency(currentLatency);
        }
    }, []);

    const connect = useCallback(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) return;
        if (!isMountedRef.current) return;

        const url = getWsUrl();
        const fullUrl = token ? `${url}?token=${token}` : url;

        const ws = new WebSocket(fullUrl);
        wsRef.current = ws;

        ws.onopen = () => {
            setConnected(true);
            setStoreConnected(true);
            reconnectAttemptRef.current = 0;
            setReconnectAttempt(0);
            setIsReconnecting(false);
            
            // Start heartbeat
            startHeartbeat();

            if (token) {
                ws.send(JSON.stringify({ type: "AUTH", token }));
                ws.send(JSON.stringify({
                    type: "GET_STATE",
                    requestId: "init",
                    timestamp: Date.now()
                }));
            }
        };

        ws.onmessage = (event) => {
            setLastMessage(event);
            try {
                const data = JSON.parse(event.data);

                // Handle pong for heartbeat
                if (data.type === "PONG") {
                    handlePong(data);
                    return;
                }

                // Handle command responses
                if (data.requestId && pendingCommandsRef.current.has(data.requestId)) {
                    const pending = pendingCommandsRef.current.get(data.requestId)!;
                    clearTimeout(pending.timeout);
                    pendingCommandsRef.current.delete(data.requestId);

                    if (data.success === false || data.error) {
                        pending.reject(new Error(data.error || data.message || 'Command failed'));
                        return;
                    } else {
                        pending.resolve(data.data || data);

                        if (data.type === "STATE_SNAPSHOT" && data.data) {
                            if (data.data.positions) setPositions(data.data.positions);
                            if (data.data.orders) setOrders(data.data.orders);
                            if (data.data.balance !== undefined) setBalance(data.data.balance, data.data.equity);
                            if (data.data.tradeHistory) setTradeHistory(data.data.tradeHistory);
                            if (data.data.history) setTradeHistory(data.data.history);
                            if (data.data.bot_running !== undefined) setBotRunning(data.data.bot_running);
                            if (data.data.aiStats) setAiStats(data.data.aiStats);
                            if (data.data.botSettings) setBotSettings(data.data.botSettings);
                            if (data.data.sovereignState) setSovereignState(data.data.sovereignState);
                        }
                        return;
                    }
                }

                // Handle message types
                switch (data.type) {
                    case "MARKET_TICK":
                        if (data.data?.symbol && data.data?.price) {
                            const symbolUpper = data.data.symbol.toUpperCase();
                            setPrice(symbolUpper, data.data.price);
                            setTicker(symbolUpper, {
                                change: data.data.price_change_pct || 0,
                                high: data.data.high_24h || data.data.price,
                                low: data.data.low_24h || data.data.price,
                                volume: data.data.volume_24h || 0
                            });
                        }
                        break;

                    case "TICKER_UPDATE":
                        if (data.data && Array.isArray(data.data)) {
                            data.data.forEach((tick: any) => {
                                if (tick.symbol) {
                                    const symbolUpper = tick.symbol.toUpperCase();
                                    if (tick.price) setPrice(symbolUpper, tick.price);
                                    setTicker(symbolUpper, {
                                        change: toNumber(tick.price_change_pct || 0),
                                        high: toNumber(tick.high_24h || tick.price),
                                        low: toNumber(tick.low_24h || tick.price),
                                        volume: toNumber(tick.volume_24h || 0)
                                    });
                                }
                            });
                        }
                        break;

                    case MESSAGE_TYPES.STATE_SNAPSHOT:
                        if (data.data) {
                            if (data.data.positions) setPositions(data.data.positions);
                            if (data.data.orders) setOrders(data.data.orders);
                            if (data.data.balance !== undefined) setBalance(data.data.balance, data.data.equity);
                            if (data.data.tradeHistory) setTradeHistory(data.data.tradeHistory);
                            if (data.data.history) setTradeHistory(data.data.history);
                            if (data.data.bot_running !== undefined) setBotRunning(data.data.bot_running);
                            if (data.data.aiStats) setAiStats(data.data.aiStats);
                            if (data.data.botSettings) setBotSettings(data.data.botSettings);
                            if (data.data.sovereignState) setSovereignState(data.data.sovereignState);
                        }
                        break;

                    case MESSAGE_TYPES.ORDER_UPDATE:
                        if (data.data) updateOrder(data.data);
                        break;

                    case MESSAGE_TYPES.POSITION_UPDATE:
                        if (data.data) {
                            if (data.data.action === "CLOSED") {
                                removePosition(data.data.position_key || data.data.symbol);
                            } else {
                                updatePosition(data.data);
                            }
                        }
                        break;

                    case MESSAGE_TYPES.POSITION_OPENED:
                        if (data.data) {
                            updatePosition(data.data);
                            incrementDataVersion();
                        }
                        break;

                    case MESSAGE_TYPES.POSITION_CLOSED:
                        if (data.data) {
                            removePosition(data.data.position_key || data.data.symbol);
                            incrementDataVersion();
                        }
                        break;

                    case MESSAGE_TYPES.BOT_STATUS_UPDATE:
                        if (data.data) {
                            if (data.data.is_running !== undefined) setBotRunning(data.data.is_running);
                            if (data.data.market_type) setMarketType(data.data.market_type);
                        }
                        incrementDataVersion();
                        break;

                    case MESSAGE_TYPES.BALANCE_UPDATE:
                        if (data.data) {
                            const bal = toNumber(data.data.balance) || 0;
                            const eq = toNumber(data.data.equity) || bal;
                            setBalance(bal, eq);
                            if (data.data.positions !== undefined) setPositions(data.data.positions);
                            if (data.data.orders !== undefined) setOrders(data.data.orders);
                            if (data.data.tradeHistory !== undefined) setTradeHistory(data.data.tradeHistory);
                        }
                        incrementDataVersion();
                        break;

                    case MESSAGE_TYPES.BOT_CREATED:
                        incrementDataVersion();
                        queryClient.invalidateQueries({ queryKey: ['bots'] });
                        queryClient.invalidateQueries({ queryKey: ['bot-status'] });
                        break;

                    case MESSAGE_TYPES.TRADE_EXECUTED:
                        if (data.data) {
                            addTradeToHistory(data.data);
                            incrementDataVersion();
                        }
                        break;

                    case MESSAGE_TYPES.LIQUIDATION_WARNING:
                        if (data.data) {
                            updatePosition({
                                ...data.data,
                                symbol: data.data.symbol,
                                liquidation_warning: true,
                                distance_to_liquidation_pct: data.data.distance_pct
                            });
                            incrementDataVersion();
                        }
                        break;

                    case MESSAGE_TYPES.MARGIN_UPDATE:
                        if (data.data) {
                            updatePosition({
                                symbol: data.data.symbol,
                                margin: data.data.margin,
                                unrealized_pnl: data.data.unrealized_pnl,
                                roe_pct: data.data.roe_pct
                            });
                            incrementDataVersion();
                        }
                        break;

                    case MESSAGE_TYPES.LOG:
                        if (data.data) {
                            addLog(data.data);
                            incrementLogVersion();
                        }
                        break;

                    case MESSAGE_TYPES.AI_SIGNAL:
                        if (data.data?.symbol) setAISignal(data.data);
                        break;

                    case MESSAGE_TYPES.USER_UPDATE:
                        incrementDataVersion();
                        queryClient.invalidateQueries({ queryKey: ['users'] });
                        break;

                    case MESSAGE_TYPES.AI_STATS_UPDATE:
                        if (data.data) setAiStats(data.data);
                        break;

                    case MESSAGE_TYPES.KYC_UPDATE:
                        incrementDataVersion();
                        queryClient.invalidateQueries({ queryKey: ['kyc-submissions'] });
                        break;

                    case MESSAGE_TYPES.AUDIT_LOG:
                        incrementDataVersion();
                        queryClient.invalidateQueries({ queryKey: ['audit-logs'] });
                        break;
                }
            } catch (e) {
                // Parse error - continue
            }
        };

        ws.onclose = () => {
            setConnected(false);
            setStoreConnected(false);
            wsRef.current = null;
            
            // Stop heartbeat
            stopHeartbeat();

            // Reject pending commands
            pendingCommandsRef.current.forEach((pending) => {
                clearTimeout(pending.timeout);
                if (isMountedRef.current) {
                    pending.reject(new Error('WebSocket disconnected'));
                }
            });
            pendingCommandsRef.current.clear();

            // Reconnect with exponential backoff
            if (isMountedRef.current) {
                if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);

                if (reconnectAttemptRef.current < RECONNECT_CONFIG.maxAttempts) {
                    setIsReconnecting(true);
                    const delay = calculateBackoffDelay(reconnectAttemptRef.current);
                    reconnectAttemptRef.current += 1;
                    setReconnectAttempt(reconnectAttemptRef.current);
                    reconnectTimeoutRef.current = setTimeout(connect, delay);
                } else {
                    setIsReconnecting(false);
                }
            }
        };

        ws.onerror = () => {
            wsRef.current?.close();
        };

    }, [token, startHeartbeat, stopHeartbeat, handlePong, updateOrder, updatePosition, removePosition, setBalance, setPositions, setOrders, setTradeHistory, addTradeToHistory, setBotRunning, addLog, incrementDataVersion, incrementLogVersion, setAiStats, setBotSettings, setMarketType, setAISignal, setPrice, setTicker, setStoreConnected, setSovereignState, queryClient]);

    // Sync subscriptions
    useEffect(() => {
        if (!connected || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;

        const timer = setTimeout(() => {
            if (subscribedSymbols.length > 0) {
                wsRef.current?.send(JSON.stringify({
                    type: "SUBSCRIBE",
                    data: { symbols: subscribedSymbols }
                }));
            }
        }, 500);

        return () => clearTimeout(timer);
    }, [connected, subscribedSymbols]);

    // Reconnect on token change
    useEffect(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.close();
        }
    }, [token]);

    // Initial connection
    useEffect(() => {
        isMountedRef.current = true;

        const connectTimeout = setTimeout(() => {
            if (isMountedRef.current) connect();
        }, 50);

        return () => {
            isMountedRef.current = false;
            clearTimeout(connectTimeout);
            stopHeartbeat();

            if (wsRef.current) {
                wsRef.current.onerror = null;
                wsRef.current.onclose = null;
                wsRef.current.close();
            }
            if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);

            pendingCommandsRef.current.forEach((pending) => clearTimeout(pending.timeout));
            pendingCommandsRef.current.clear();
        };
    }, [connect, stopHeartbeat]);

    const sendMessage = useCallback((data: any) => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify(data));
        }
    }, []);

    const sendCommand = useCallback(<T = any,>(command: string, data: any, timeout = 30000): Promise<T> => {
        return new Promise((resolve, reject) => {
            if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
                reject(new Error('WebSocket not connected'));
                return;
            }

            const requestId = `${command}_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

            const timeoutHandle = setTimeout(() => {
                if (pendingCommandsRef.current.has(requestId)) {
                    pendingCommandsRef.current.delete(requestId);
                    reject(new Error(`Command timeout: ${command}`));
                }
            }, timeout);

            pendingCommandsRef.current.set(requestId, { resolve, reject, timeout: timeoutHandle });

            wsRef.current.send(JSON.stringify({
                type: command,
                requestId,
                data,
                timestamp: Date.now()
            }));
        });
    }, []);

    return (
        <BackendWebSocketContext.Provider value={{
            connected,
            lastMessage,
            sendMessage,
            sendCommand,
            reconnectAttempt,
            isReconnecting,
            latency
        }}>
            {children}
        </BackendWebSocketContext.Provider>
    );
};
