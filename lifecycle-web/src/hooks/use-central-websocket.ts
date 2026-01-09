/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                    🏛️ LIFECYCLE CENTRAL WEBSOCKET HOOK                       ║
 * ║                    Merkezi WebSocket Yönetimi                                ║
 * ╠══════════════════════════════════════════════════════════════════════════════╣
 * ║  Tüm real-time iletişim bu hook üzerinden yönetilir.                         ║
 * ║  - Auto-reconnect                                                            ║
 * ║  - Message routing                                                           ║
 * ║  - Store integration                                                         ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */

import { useEffect, useCallback, useRef } from "react";
import { WS_BASE_URL } from "@/utils/endpoints";
import { MESSAGE_TYPES } from "@/lib/constants";
import { 
  useTradingStore, 
  useConnectionStore, 
  useUserStore 
} from "@/store/central-store";

// =============================================================================
// TYPES
// =============================================================================
interface WebSocketMessage {
  type: string;
  data: unknown;
  timestamp?: number;
}

interface UseCentralWebSocketOptions {
  autoConnect?: boolean;
  onMessage?: (message: WebSocketMessage) => void;
  onConnect?: () => void;
  onDisconnect?: () => void;
}

// =============================================================================
// CONSTANTS
// =============================================================================
const RECONNECT_DELAYS = [1000, 2000, 4000, 8000, 16000, 30000];
const HEARTBEAT_INTERVAL = 30000;
const MAX_RECONNECT_ATTEMPTS = 10;

// =============================================================================
// HOOK
// =============================================================================
export function useCentralWebSocket(options: UseCentralWebSocketOptions = {}) {
  const { autoConnect = true, onMessage, onConnect, onDisconnect } = options;
  
  const socketRef = useRef<WebSocket | null>(null);
  const reconnectAttemptRef = useRef(0);
  const heartbeatIntervalRef = useRef<NodeJS.Timeout | null>(null);
  
  // Store actions
  const setWsConnected = useConnectionStore((s) => s.setWsConnected);
  const setBinanceConnected = useConnectionStore((s) => s.setBinanceConnected);
  const setHeartbeat = useConnectionStore((s) => s.setHeartbeat);
  const setPositions = useTradingStore((s) => s.setPositions);
  const setOrders = useTradingStore((s) => s.setOrders);
  const setBalances = useTradingStore((s) => s.setBalances);
  const setBotStatus = useTradingStore((s) => s.setBotStatus);
  const token = useUserStore((s) => s.token);

  // ---------------------------------------------------------------------------
  // MESSAGE HANDLER
  // ---------------------------------------------------------------------------
  const handleMessage = useCallback((event: MessageEvent) => {
    try {
      const message: WebSocketMessage = JSON.parse(event.data);
      
      // Route message to appropriate store
      switch (message.type) {
        case MESSAGE_TYPES.STATE_SNAPSHOT:
          const snapshot = message.data as {
            positions?: unknown[];
            orders?: unknown[];
            balances?: unknown[];
            totalBalance?: number;
            botRunning?: boolean;
          };
          if (snapshot.positions) setPositions(snapshot.positions as never[]);
          if (snapshot.orders) setOrders(snapshot.orders as never[]);
          if (snapshot.balances && snapshot.totalBalance !== undefined) {
            setBalances(snapshot.balances as never[], snapshot.totalBalance);
          }
          if (snapshot.botRunning !== undefined) setBotStatus(snapshot.botRunning);
          break;

        case MESSAGE_TYPES.POSITION_UPDATE:
        case MESSAGE_TYPES.POSITION_OPENED:
        case MESSAGE_TYPES.POSITION_CLOSED:
          // Handled by individual position updates
          break;

        case MESSAGE_TYPES.BALANCE_UPDATE:
          const balanceData = message.data as { balances: never[]; totalBalance: number };
          setBalances(balanceData.balances, balanceData.totalBalance);
          break;

        case MESSAGE_TYPES.BOT_STATUS_UPDATE:
          const botData = message.data as { running: boolean; mode?: "spot" | "futures" | "hybrid" };
          setBotStatus(botData.running, botData.mode);
          break;

        case MESSAGE_TYPES.PONG:
          setHeartbeat();
          break;

        case MESSAGE_TYPES.AUTH_SUCCESS:
          setBinanceConnected(true);
          break;

        case MESSAGE_TYPES.AUTH_FAILED:
          setBinanceConnected(false);
          break;
      }

      // Call custom handler
      onMessage?.(message);
      
    } catch (error) {
      console.error("[WS] Parse error:", error);
    }
  }, [setPositions, setOrders, setBalances, setBotStatus, setHeartbeat, setBinanceConnected, onMessage]);

  // ---------------------------------------------------------------------------
  // CONNECTION MANAGEMENT
  // ---------------------------------------------------------------------------
  const connect = useCallback(() => {
    if (socketRef.current?.readyState === WebSocket.OPEN) return;
    if (socketRef.current?.readyState === WebSocket.CONNECTING) return;

    const wsUrl = token ? `${WS_BASE_URL}/ws?token=${token}` : `${WS_BASE_URL}/ws`;
    
    try {
      socketRef.current = new WebSocket(wsUrl);

      socketRef.current.onopen = () => {
        setWsConnected(true);
        reconnectAttemptRef.current = 0;
        onConnect?.();

        // Start heartbeat
        heartbeatIntervalRef.current = setInterval(() => {
          if (socketRef.current?.readyState === WebSocket.OPEN) {
            socketRef.current.send(JSON.stringify({ command: "PING" }));
          }
        }, HEARTBEAT_INTERVAL);
      };

      socketRef.current.onclose = () => {
        setWsConnected(false);
        setBinanceConnected(false);
        onDisconnect?.();

        // Clear heartbeat
        if (heartbeatIntervalRef.current) {
          clearInterval(heartbeatIntervalRef.current);
        }

        // Reconnect with backoff
        if (reconnectAttemptRef.current < MAX_RECONNECT_ATTEMPTS) {
          const delay = RECONNECT_DELAYS[Math.min(reconnectAttemptRef.current, RECONNECT_DELAYS.length - 1)];
          reconnectAttemptRef.current++;
          setTimeout(connect, delay);
        }
      };

      socketRef.current.onerror = () => {
        // Error handling - onclose will be called after
      };

      socketRef.current.onmessage = handleMessage;

    } catch (error) {
      console.error("[WS] Connection error:", error);
    }
  }, [token, setWsConnected, setBinanceConnected, onConnect, onDisconnect, handleMessage]);

  const disconnect = useCallback(() => {
    reconnectAttemptRef.current = MAX_RECONNECT_ATTEMPTS; // Prevent reconnect
    
    if (heartbeatIntervalRef.current) {
      clearInterval(heartbeatIntervalRef.current);
    }
    
    if (socketRef.current) {
      socketRef.current.close();
      socketRef.current = null;
    }
    
    setWsConnected(false);
  }, [setWsConnected]);

  const send = useCallback((command: string, data: Record<string, unknown> = {}) => {
    if (socketRef.current?.readyState === WebSocket.OPEN) {
      socketRef.current.send(JSON.stringify({ command, ...data }));
    }
  }, []);

  // ---------------------------------------------------------------------------
  // LIFECYCLE
  // ---------------------------------------------------------------------------
  useEffect(() => {
    if (autoConnect) {
      connect();
    }

    return () => {
      disconnect();
    };
  }, [autoConnect, connect, disconnect]);

  // Reconnect when token changes
  useEffect(() => {
    if (token && socketRef.current?.readyState !== WebSocket.OPEN) {
      connect();
    }
  }, [token, connect]);

  return {
    connect,
    disconnect,
    send,
    isConnected: useConnectionStore((s) => s.wsConnected),
  };
}

export default useCentralWebSocket;
