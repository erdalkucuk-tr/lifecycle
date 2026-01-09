/**
 * Portfolio Store
 * Lifecycle Sovereign OS - Balance & Wallet Management
 * 
 * Merkezi konfigürasyon ile entegre edilmiştir.
 * Trading thresholds: shared/config/frontend_config.ts
 */

import { create } from 'zustand';
import { subscribeWithSelector } from 'zustand/middleware';
import type { PortfolioStore, WalletBalance, SovereignState } from './types';
import { TRADING } from '@/lib/constants';

const DEFAULT_SOVEREIGN_STATE: SovereignState = {
    reserve: 0,
    goalProgress: 0,
    latency: 0,
    status: "INIT"
};

export const usePortfolioStore = create<PortfolioStore>()(
    subscribeWithSelector((set) => ({
        // State
        balance: 0,
        equity: 0,
        walletBalances: {},
        hasApiKeys: false,
        binanceConnected: false,
        sovereignState: DEFAULT_SOVEREIGN_STATE,

        // Actions
        setBalance: (balance, equity) => set((state) => ({
            balance,
            equity: equity !== undefined ? equity : state.equity
        })),

        setWalletBalances: (balances) => set({ walletBalances: balances }),

        setHasApiKeys: (hasKeys) => set({ hasApiKeys: hasKeys }),

        setBinanceConnected: (connected) => set({ binanceConnected: connected }),

        setSovereignState: (sovereignState) => set({ sovereignState }),
    }))
);

// Selectors
export const selectBalance = (state: PortfolioStore) => state.balance;
export const selectEquity = (state: PortfolioStore) => state.equity;
export const selectWalletBalances = (state: PortfolioStore) => state.walletBalances;
export const selectSovereignState = (state: PortfolioStore) => state.sovereignState;
export const selectBinanceConnected = (state: PortfolioStore) => state.binanceConnected;

// Computed selector for total portfolio value
export const selectTotalValue = (state: PortfolioStore) => {
    let total = state.balance;
    for (const balance of Object.values(state.walletBalances)) {
        total += balance.total;
    }
    return total;
};

// Computed selector for available balance (respecting 1/3 reserve rule)
export const selectAvailableBalance = (state: PortfolioStore) => {
    const total = selectTotalValue(state);
    return total * TRADING.USABLE_RATIO; // 66.67% usable
};

// Computed selector for reserve balance
export const selectReserveBalance = (state: PortfolioStore) => {
    const total = selectTotalValue(state);
    return total * TRADING.RESERVE_RATIO; // 33.33% reserved
};

export * from './types';
