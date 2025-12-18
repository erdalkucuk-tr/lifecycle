"use client";

import React, { createContext, useContext, useEffect, useRef, useState, useCallback } from 'react';
import { useAuth } from './AuthProvider';
import { useStore } from '@/store/useStore';
import { WS_BASE_URL, ENDPOINTS } from '@/utils/endpoints';

import { useQueryClient } from '@tanstack/react-query';

/**
 * Exponential Backoff Configuration
 * Requirements: 11.4 - Reconnection with exponential backoff (1s, 2s, 4s, 8s, max 30s)
 */
const RECONNECT_CONFIG = {
    baseDelay: 1000,      // 1 second initial delay
    maxDelay: 30000,      // 30 seconds max delay
    maxAttempts: 10,      // Max reconnection attempts before giving up
};

/**
 * Calculate exponential backoff delay
 * Requirements: 11.4
 */
const calculateBackoffDelay = (attempt: number): number => {
    const delay = Math.min(
        RECONNECT_CONFIG.baseDelay * Math.pow(2, attempt),
        RECONNECT_CONFIG.maxDelay
    );
    // Add small jitter to prevent thundering herd
    return delay + Math.random() * 100;
};

// Enhanced WebSocket Context with command support
interface BackendWebSocketContextType {
    connected: boolean;
    lastMessage: MessageEvent | null;
    sendMessage: (data: any) => void;
    // Command-response pattern support
    sendCommand: <T = any>(command: string, data: any, timeout?: number) => Promise<T>;
    // Reconnection info
    reconnectAttempt: number;
    isReconnecting: boolean;
}

const BackendWebSocketContext = createContext<BackendWebSocketContextType>({
    connected: false,
    lastMessage: null,
    sendMessage: () => { },
    sendCommand: async () => { throw new Error("Not connected"); },
    reconnectAttempt: 0,
    isReconnecting: false,
});

export const useBackendWebSocket = () => useContext(BackendWebSocketContext);

export const BackendWebSocketProvider = ({ children }: { children: React.ReactNode }) => {
    const [connected, setConnected] = useState(false);
    const [lastMessage, setLastMessage] = useState<MessageEvent | null>(null);
    const [reconnectAttempt, setReconnectAttempt] = useState(0);
    const [isReconnecting, setIsReconnecting] = useState(false);
    const wsRef = useRef<WebSocket | null>(null);
    const isMountedRef = useRef(true); // Track mount state for React Strict Mode
    const reconnectAttemptRef = useRef(0); // Track attempts for backoff calculation
    const { token } = useAuth();
    const {
        updateOrder, updatePosition, removePosition, setBalance,
        setPositions, setOrders, setTradeHistory, addTradeToHistory,
        setBotRunning, addLog, incrementDataVersion, incrementLogVersion,
        setAiStats, setBotSettings, setTradingMode, setMarketType,
        subscribedSymbols, setPrice, setTicker, setConnected: setStoreConnected
    } = useStore();

    const queryClient = useQueryClient();
    const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);

    // Command-response callback registry
    const pendingCommandsRef = useRef<Map<string, {
        resolve: (value: any) => void;
        reject: (error: any) => void;
        timeout: NodeJS.Timeout;
    }>>(new Map());

    // Explicitly set the URL - In dev it's usually localhost:8000
    // In prod, it should be derived from window.location or env
    // Explicitly set the URL - In dev it's usually localhost:8000
    // In prod, it should be derived from window.location or env
    const getWsUrl = () => {
        return ENDPOINTS.WS.V1;
    };

    const connect = useCallback(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) return;
        if (!isMountedRef.current) return; // Don't connect if already unmounted

        const url = getWsUrl();
        // Append token if available for initial query (optional, or use auth message)
        const fullUrl = token ? `${url}?token=${token}` : url;

        console.log(`[Backend WS] Connecting to ${url} (Token: ${token ? 'YES' : 'NO'})`);
        const ws = new WebSocket(fullUrl);
        wsRef.current = ws;

        ws.onopen = () => {
            console.log('[Backend WS] Connected');
            setConnected(true);
            setStoreConnected(true);

            // Reset reconnection state on successful connection
            // Requirements: 11.4, 11.5
            reconnectAttemptRef.current = 0;
            setReconnectAttempt(0);
            setIsReconnecting(false);

            // If we have a token, we can also send an AUTH message to be sure
            if (token) {
                ws.send(JSON.stringify({ type: "AUTH", token }));
                // ✅ Request Initial State Snapshot over WS
                // Requirements: 11.5 - Request state snapshot on reconnection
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

                // Handle command responses first (if requestId exists)
                if (data.requestId) {
                    console.log('[Backend WS] 📥 Response received:', data.requestId, 'success:', data.success, 'pending:', pendingCommandsRef.current.has(data.requestId));
                }
                if (data.requestId && pendingCommandsRef.current.has(data.requestId)) {
                    const pending = pendingCommandsRef.current.get(data.requestId)!;
                    clearTimeout(pending.timeout);
                    pendingCommandsRef.current.delete(data.requestId);

                    if (data.success === false || data.error) {
                        const errMsg = data.error || data.message || 'Command failed';
                        console.error(`[Backend WS] ❌ Command ${data.requestId} failed:`, errMsg);
                        pending.reject(new Error(errMsg));
                    } else {
                        pending.resolve(data.data || data);
                    }
                    return;
                }

                // Handle different message types
                switch (data.type) {
                    case "PONG":
                        // Heartbeat response
                        break;

                    case "MARKET_TICK":
                        if (data.data) {
                            // data.data should be { symbol, price, ... }
                            // Update store price
                            if (data.data.symbol && data.data.price) {
                                const symbolUpper = data.data.symbol.toUpperCase();
                                setPrice(symbolUpper, data.data.price);
                            }
                            // Update ticker info if available
                            if (data.data.symbol) {
                                const symbolUpper = data.data.symbol.toUpperCase();
                                setTicker(symbolUpper, {
                                    change: data.data.price_change_pct || 0,
                                    high: data.data.high_24h || data.data.price,
                                    low: data.data.low_24h || data.data.price,
                                    volume: data.data.volume_24h || 0
                                });
                            }
                        }
                        break;

                    case "STATE_SNAPSHOT":
                        // ✅ Initial State Load (Full Store Hydration)
                        console.log('[Backend WS] State Snapshot:', data.data);
                        console.log('[Backend WS] bot_running value:', data.data?.bot_running);
                        if (data.data) {
                            if (data.data.positions) setPositions(data.data.positions);
                            if (data.data.orders) setOrders(data.data.orders);
                            if (data.data.balance !== undefined) setBalance(data.data.balance, data.data.equity);
                            if (data.data.tradeHistory) setTradeHistory(data.data.tradeHistory);
                            if (data.data.history) setTradeHistory(data.data.history);
                            if (data.data.bot_running !== undefined) {
                                console.log('[Backend WS] Setting bot running to:', data.data.bot_running);
                                setBotRunning(data.data.bot_running);
                            }
                            if (data.data.aiStats) setAiStats(data.data.aiStats);
                            if (data.data.botSettings) setBotSettings(data.data.botSettings);
                            if (data.data.tradingMode) setTradingMode(data.data.tradingMode);
                        }
                        break;

                    case "ORDER_UPDATE":
                        if (data.data) {
                            updateOrder(data.data);
                        }
                        break;

                    case "POSITION_UPDATE":
                        if (data.data) {
                            if (data.data.action === "CLOSED") {
                                removePosition(data.data.position_key || data.data.symbol);
                            } else {
                                updatePosition(data.data);
                            }
                        }
                        break;

                    case "POSITION_OPENED":
                        // New position opened - direct store update
                        // Requirements: 2.1, 2.5 - Handle POSITION_OPENED events for spot trading
                        console.log('[Backend WS] Position opened:', data.data);
                        if (data.data) {
                            updatePosition(data.data);
                            incrementDataVersion();
                        }
                        break;

                    case "POSITION_CLOSED":
                        // Position closed - direct store remove
                        // Requirements: 2.2, 2.5 - Handle POSITION_CLOSED events for spot trading
                        console.log('[Backend WS] Position closed:', data.data);
                        if (data.data) {
                            removePosition(data.data.position_key || data.data.symbol);
                            // Add trade to history if PnL data is provided
                            if (data.data.pnl !== undefined) {
                                addTradeToHistory({
                                    trade_id: data.data.position_key || `trade_${Date.now()}`,
                                    symbol: data.data.symbol,
                                    side: data.data.side,
                                    quantity: data.data.quantity,
                                    entry_price: data.data.entry_price,
                                    exit_price: data.data.exit_price,
                                    pnl: data.data.pnl,
                                    pnl_pct: data.data.pnl_pct,
                                    closed_at: new Date().toISOString()
                                });
                            }
                            incrementDataVersion();
                        }
                        break;

                    case "BOT_STATUS_UPDATE":
                        // Bot status changed (Event Driven)
                        // Requirements: 8.3 - Update UI immediately via WebSocket
                        console.log('[Backend WS] Bot status update:', data.data);
                        if (data.data) {
                            if (data.data.is_running !== undefined) {
                                setBotRunning(data.data.is_running);
                            }
                            // Handle market_type if provided
                            if (data.data.market_type) {
                                setMarketType(data.data.market_type);
                            }
                            // Log performance metrics if available
                            if (data.data.startup_time_ms) {
                                console.log(`[Backend WS] Bot started in ${data.data.startup_time_ms}ms`);
                            }
                            if (data.data.shutdown_time_ms) {
                                console.log(`[Backend WS] Bot stopped in ${data.data.shutdown_time_ms}ms`);
                            }
                        }
                        incrementDataVersion();
                        break;

                    case "BALANCE_UPDATE":
                        // Balance changed (from UPDATE_BALANCE or RESET_BALANCE)
                        console.log('[Backend WS] Balance update:', data.data);
                        if (data.data) {
                            const bal = parseFloat(data.data.balance) || 0;
                            const eq = parseFloat(data.data.equity) || bal;
                            setBalance(bal, eq);

                            // Also update positions/orders if provided (from reset)
                            if (data.data.positions !== undefined) {
                                setPositions(data.data.positions);
                            }
                            if (data.data.orders !== undefined) {
                                setOrders(data.data.orders);
                            }
                            if (data.data.tradeHistory !== undefined) {
                                setTradeHistory(data.data.tradeHistory);
                            }
                        }
                        incrementDataVersion();
                        break;

                    case "BOT_CREATED":
                        // New bot created
                        console.log('[Backend WS] Bot created:', data.data);
                        incrementDataVersion();
                        queryClient.invalidateQueries({ queryKey: ['bots'] });
                        queryClient.invalidateQueries({ queryKey: ['bot-status'] });
                        break;

                    case "TRADE_EXECUTED":
                        // Trade execution notification and History Update
                        // Requirements: 4.2, 4.5 - Handle futures position closed with PnL
                        console.log('[Backend WS] Trade executed:', data.data);
                        if (data.data) {
                            addTradeToHistory(data.data);
                            incrementDataVersion();
                        }
                        break;

                    case "LIQUIDATION_WARNING":
                        // Futures position approaching liquidation
                        // Requirements: 3.6, 4.5 - Handle liquidation warning events
                        console.log('[Backend WS] Liquidation warning:', data.data);
                        if (data.data) {
                            // Update position with current liquidation info
                            updatePosition({
                                ...data.data,
                                symbol: data.data.symbol,
                                liquidation_warning: true,
                                distance_to_liquidation_pct: data.data.distance_pct
                            });
                            incrementDataVersion();
                        }
                        break;

                    case "MARGIN_UPDATE":
                        // Futures margin and unrealized PnL update
                        // Requirements: 4.5 - Handle margin and unrealized PnL updates
                        console.log('[Backend WS] Margin update:', data.data);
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

                    case "LOG":
                        if (data.data) {
                            addLog(data.data);
                            incrementLogVersion();
                        }
                        break;

                    case "USER_UPDATE":
                        incrementDataVersion();
                        queryClient.invalidateQueries({ queryKey: ['users'] });
                        break;

                    case "KYC_UPDATE":
                        incrementDataVersion();
                        queryClient.invalidateQueries({ queryKey: ['kyc-submissions'] });
                        break;

                    case "AUDIT_LOG":
                        incrementDataVersion();
                        queryClient.invalidateQueries({ queryKey: ['audit-logs'] });
                        break;

                    default:
                        // console.log('[Backend WS] Unknown message:', data);
                        break;
                }
            } catch (e) {
                console.error('[Backend WS] Parse error:', e);
            }
        };

        ws.onclose = () => {
            // Only log if component is still mounted (not during React Strict Mode cleanup)
            if (isMountedRef.current) {
                console.log('[Backend WS] Disconnected');
            }
            setConnected(false);
            setStoreConnected(false);
            wsRef.current = null;

            // Reject all pending commands
            pendingCommandsRef.current.forEach((pending) => {
                clearTimeout(pending.timeout);
                // Only reject with error if still mounted
                if (isMountedRef.current) {
                    pending.reject(new Error('WebSocket disconnected'));
                }
            });
            pendingCommandsRef.current.clear();

            // Reconnect logic with exponential backoff - only if still mounted
            // Requirements: 11.4 - Exponential backoff (1s, 2s, 4s, 8s, max 30s)
            if (isMountedRef.current) {
                if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);

                // Check if we should attempt reconnection
                if (reconnectAttemptRef.current < RECONNECT_CONFIG.maxAttempts) {
                    setIsReconnecting(true);
                    const delay = calculateBackoffDelay(reconnectAttemptRef.current);

                    console.log(`[Backend WS] Reconnecting in ${Math.round(delay)}ms (attempt ${reconnectAttemptRef.current + 1}/${RECONNECT_CONFIG.maxAttempts})`);

                    reconnectAttemptRef.current += 1;
                    setReconnectAttempt(reconnectAttemptRef.current);

                    reconnectTimeoutRef.current = setTimeout(connect, delay);
                } else {
                    console.error('[Backend WS] Max reconnection attempts reached');
                    setIsReconnecting(false);
                }
            }
        };

        ws.onerror = () => {
            // Silently handle - reconnect will happen automatically (if mounted)
            if (wsRef.current) {
                wsRef.current.close();
            }
        };

    }, [token, updateOrder, updatePosition, addLog, incrementDataVersion, incrementLogVersion, queryClient, setPrice, setTicker, setStoreConnected]);

    // ✅ Sync subscriptions with backend
    useEffect(() => {
        console.log('[Backend WS] Subscription Effect Triggered - connected:', connected, 'subscribedSymbols:', subscribedSymbols);

        if (!connected || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
            console.log('[Backend WS] Skipping subscription - not connected or WS not ready');
            return;
        }

        // Debounce slightly to collect multiple simple adds
        const timer = setTimeout(() => {
            if (subscribedSymbols.length > 0) {
                console.log('[Backend WS] ✅ Sending SUBSCRIBE command:', subscribedSymbols);
                wsRef.current?.send(JSON.stringify({
                    type: "SUBSCRIBE",
                    data: { symbols: subscribedSymbols }
                }));
            }
        }, 500);

        return () => clearTimeout(timer);
    }, [connected, subscribedSymbols]);

    // ✅ Reconnect WebSocket when token changes (login/logout)
    // This ensures authenticated commands work correctly after login
    useEffect(() => {
        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
            console.log('[Backend WS] Token changed, reconnecting...');
            // Close current connection - onclose will trigger reconnect
            wsRef.current.close();
        }
    }, [token]);

    useEffect(() => {
        isMountedRef.current = true;

        // Debounce connection to avoid React Strict Mode double-connect issues
        const connectTimeout = setTimeout(() => {
            if (isMountedRef.current) {
                connect();
            }
        }, 50);

        return () => {
            // Mark as unmounted first to prevent connection attempt
            isMountedRef.current = false;
            clearTimeout(connectTimeout);

            // Silently close - this is expected during React Strict Mode remounts
            if (wsRef.current) {
                wsRef.current.onerror = null;
                wsRef.current.onclose = null;
                wsRef.current.close();
            }
            if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);

            // Clean up pending commands silently
            pendingCommandsRef.current.forEach((pending) => {
                clearTimeout(pending.timeout);
            });
            pendingCommandsRef.current.clear();
        };
    }, [connect]);

    // KeepAlive / Ping
    useEffect(() => {
        const interval = setInterval(() => {
            if (wsRef.current?.readyState === WebSocket.OPEN) {
                wsRef.current.send(JSON.stringify({ type: "PING" }));
            }
        }, 30000);
        return () => clearInterval(interval);
    }, []);

    const sendMessage = useCallback((data: any) => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify(data));
        } else {
            console.warn('[Backend WS] Cannot send message - not connected');
        }
    }, []);

    // Command-response pattern: send a command and wait for response
    // Increased default timeout from 15s to 30s to handle slow backend responses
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
                    console.error(`[Backend WS] ⏱️ Command timeout: ${command} (${requestId}) after ${timeout}ms`);
                    reject(new Error(`Command timeout: ${command}`));
                }
            }, timeout);

            pendingCommandsRef.current.set(requestId, {
                resolve,
                reject,
                timeout: timeoutHandle
            });

            const message = {
                type: command,
                requestId,
                data,
                timestamp: Date.now()
            };

            console.log('[Backend WS] Sending command:', command, requestId);
            wsRef.current.send(JSON.stringify(message));
        });
    }, []);

    return (
        <BackendWebSocketContext.Provider value={{
            connected,
            lastMessage,
            sendMessage,
            sendCommand,
            reconnectAttempt,
            isReconnecting
        }}>
            {children}
        </BackendWebSocketContext.Provider>
    );
};
