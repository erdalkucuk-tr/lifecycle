"use client";

import { useEffect, useCallback, useRef } from 'react';
import { useAuth } from '@/providers/AuthProvider';
import { useStore } from '@/store/useStore';
import { useBackendWebSocket } from '@/providers/BackendWebSocketProvider';
import { ENDPOINTS } from '@/utils/endpoints';
import { BINANCE_SYNC_CONFIG } from '@/lib/constants';

/**
 * Binance Account Hook
 * 
 * ✅ ALWAYS CONNECTED - Bot durumundan BAĞIMSIZ
 * Binance API bağlantısı login sonrası otomatik kurulur ve sürekli aktif kalır.
 * Bot başlatılsa da başlatılmasa da balance, positions ve market data erişilebilir.
 */
export function useBinanceAccount() {
    const { token, isAuthenticated } = useAuth();
    const { connected, sendCommand } = useBackendWebSocket();
    const { 
        balance, 
        equity, 
        positions, 
        setBalance, 
        setPositions, 
        setHasApiKeys,
        setBinanceConnected,
        binanceConnected
    } = useStore();
    
    // Polling interval ref for continuous sync
    const pollingRef = useRef<NodeJS.Timeout | null>(null);
    const connectionCheckRef = useRef<NodeJS.Timeout | null>(null);
    
    // Config from constants
    const POLLING_INTERVAL = BINANCE_SYNC_CONFIG.BALANCE_SYNC_INTERVAL_MS;
    const CONNECTION_CHECK_INTERVAL = BINANCE_SYNC_CONFIG.CONNECTION_CHECK_INTERVAL_MS;

    // ✅ Binance API Connection Health Check (Bot'tan bağımsız)
    const checkBinanceConnection = useCallback(async () => {
        if (!token) return false;
        
        try {
            const res = await fetch(ENDPOINTS.LIVE.TEST, {
                headers: { Authorization: `Bearer ${token}` }
            });
            
            if (res.ok) {
                const data = await res.json();
                const isConnected = data.status === 'connected';
                setBinanceConnected(isConnected);
                if (isConnected) {
                    setHasApiKeys(true);
                }
                return isConnected;
            }
            setBinanceConnected(false);
            return false;
        } catch (e) {
            setBinanceConnected(false);
            return false;
        }
    }, [token, setBinanceConnected, setHasApiKeys]);

    // Fetch account balance from backend
    const fetchBalance = useCallback(async () => {
        if (!token) return false;
        
        try {
            const res = await fetch(ENDPOINTS.LIVE.BALANCE, {
                headers: { Authorization: `Bearer ${token}` }
            });
            
            if (res.ok) {
                const data = await res.json();
                const balances = data.balances || {};
                const usdtBalance = balances.USDT?.total || 0;
                setBalance(usdtBalance, usdtBalance);
                setHasApiKeys(true);
                setBinanceConnected(true);
                return true;
            }
            return false;
        } catch (e) {
            return false;
        }
    }, [token, setBalance, setHasApiKeys, setBinanceConnected]);

    // Fetch positions from backend
    const fetchPositions = useCallback(async (forceRefresh: boolean = false) => {
        if (!token) return;
        
        try {
            // Add force_refresh parameter to bypass cache after manual trades
            const url = forceRefresh 
                ? `${ENDPOINTS.LIVE.POSITIONS}?force_refresh=true`
                : ENDPOINTS.LIVE.POSITIONS;
            
            const res = await fetch(url, {
                headers: { Authorization: `Bearer ${token}` }
            });
            
            if (res.ok) {
                const data = await res.json();
                setPositions(data.positions || []);
            }
        } catch (e) {
            // Silent fail - connection status handled by checkBinanceConnection
        }
    }, [token, setPositions]);

    // Request full state via WebSocket
    const requestState = useCallback((forceRefresh: boolean = false) => {
        if (connected) {
            sendCommand('GET_STATE', { 
                include: ['balance', 'positions', 'orders'],
                force_refresh: forceRefresh 
            });
        }
    }, [connected, sendCommand]);

    // ✅ ALWAYS CONNECTED: Initial fetch on auth - bot durumundan bağımsız
    useEffect(() => {
        if (isAuthenticated && token) {
            // İlk bağlantı kontrolü
            checkBinanceConnection();
            fetchBalance();
            fetchPositions();
            
            // ✅ Sürekli polling başlat - bot durumundan BAĞIMSIZ
            if (pollingRef.current) {
                clearInterval(pollingRef.current);
            }
            
            pollingRef.current = setInterval(() => {
                fetchBalance();
                fetchPositions();
            }, POLLING_INTERVAL);
            
            // ✅ Binance API health check - sürekli bağlantı garantisi
            if (connectionCheckRef.current) {
                clearInterval(connectionCheckRef.current);
            }
            
            connectionCheckRef.current = setInterval(() => {
                checkBinanceConnection();
            }, CONNECTION_CHECK_INTERVAL);
        }
        
        return () => {
            if (pollingRef.current) {
                clearInterval(pollingRef.current);
                pollingRef.current = null;
            }
            if (connectionCheckRef.current) {
                clearInterval(connectionCheckRef.current);
                connectionCheckRef.current = null;
            }
        };
    }, [isAuthenticated, token, fetchBalance, fetchPositions, checkBinanceConnection]);

    // Request state when WS connects
    useEffect(() => {
        if (connected && isAuthenticated) {
            requestState();
        }
    }, [connected, isAuthenticated, requestState]);

    return {
        balance,
        equity,
        positions,
        isConnected: connected,
        binanceConnected, // ✅ Binance API bağlantı durumu (bot'tan bağımsız)
        hasApiKeys: true, // System keys always available
        refresh: useCallback((forceRefresh: boolean = true) => {
            checkBinanceConnection();
            fetchBalance();
            fetchPositions(forceRefresh); // Force refresh to bypass cache after manual trades
            if (connected) {
                requestState(forceRefresh);
            }
        }, [connected, checkBinanceConnection, fetchBalance, fetchPositions, requestState])
    };
}

export default useBinanceAccount;
