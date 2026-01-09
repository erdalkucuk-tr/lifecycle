"use client";

import { useEffect, useCallback, useRef } from 'react';
import { useAuth } from './AuthProvider';
import { useStore } from '@/store/useStore';
import { useBackendWebSocket } from './BackendWebSocketProvider';
import { ENDPOINTS } from '@/utils/endpoints';
import { BINANCE_SYNC_CONFIG } from '@/lib/constants';

/**
 * BinanceDataProvider
 * 
 * ✅ WebSocket-First Architecture
 * - Positions, Orders, Balance: WebSocket üzerinden STATE_SNAPSHOT ile gelir
 * - Wallet Balances (tüm coinler): REST ile çekilir (WebSocket'te detay yok)
 * 
 * REST polling KALDIRILDI - sadece wallet için kullanılıyor
 */
export const BinanceDataProvider = ({ children }: { children: React.ReactNode }) => {
    const { token, isAuthenticated } = useAuth();
    const { connected } = useBackendWebSocket();
    const { setHasApiKeys, setWalletBalances, setBinanceConnected } = useStore();
    const walletPollingRef = useRef<NodeJS.Timeout | null>(null);
    
    // Wallet sync interval (sadece coin bakiyeleri için)
    const WALLET_SYNC_INTERVAL = BINANCE_SYNC_CONFIG.BALANCE_SYNC_INTERVAL_MS;

    // Sadece wallet balances için REST - diğer veriler WebSocket'ten gelecek
    const syncWalletBalances = useCallback(async () => {
        if (!token || !isAuthenticated) return;

        try {
            const balanceRes = await fetch(ENDPOINTS.LIVE.BALANCE, {
                headers: { Authorization: `Bearer ${token}` }
            }).catch(() => null);

            if (balanceRes?.ok) {
                const data = await balanceRes.json();
                const balances = data.balances || {};
                
                // Tüm coin bakiyelerini store'a kaydet
                const walletData: Record<string, { free: number; locked: number; total: number }> = {};
                for (const [asset, info] of Object.entries(balances)) {
                    const balanceInfo = info as { free: number; locked: number; total: number };
                    if (balanceInfo.total > 0) {
                        walletData[asset] = balanceInfo;
                    }
                }
                setWalletBalances(walletData);
                setHasApiKeys(true);
                setBinanceConnected(true);
            }
        } catch (e) {
            // Silent fail
        }
    }, [token, isAuthenticated, setHasApiKeys, setWalletBalances, setBinanceConnected]);

    // Wallet sync - sadece coin bakiyeleri için
    useEffect(() => {
        if (isAuthenticated && token) {
            // İlk sync
            syncWalletBalances();
            
            // Wallet polling (positions/orders WebSocket'ten gelecek)
            if (walletPollingRef.current) {
                clearInterval(walletPollingRef.current);
            }
            
            walletPollingRef.current = setInterval(() => {
                syncWalletBalances();
            }, WALLET_SYNC_INTERVAL);
        }
        
        return () => {
            if (walletPollingRef.current) {
                clearInterval(walletPollingRef.current);
                walletPollingRef.current = null;
            }
        };
    }, [isAuthenticated, token, syncWalletBalances, WALLET_SYNC_INTERVAL]);

    // WebSocket bağlandığında wallet'ı da güncelle
    useEffect(() => {
        if (connected && isAuthenticated) {
            syncWalletBalances();
        }
    }, [connected, isAuthenticated, syncWalletBalances]);

    return <>{children}</>;
};

export default BinanceDataProvider;
