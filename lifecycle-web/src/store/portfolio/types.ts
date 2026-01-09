/**
 * Portfolio Store Types
 * Lifecycle Sovereign OS - Feature-based State Management
 */

export interface WalletBalance {
    free: number;
    locked: number;
    total: number;
}

export interface SovereignState {
    reserve: number;
    goalProgress: number;
    latency: number;
    status: string;
}

export interface PortfolioState {
    // Balances
    balance: number;
    equity: number;
    walletBalances: Record<string, WalletBalance>;
    
    // Connection Status
    hasApiKeys: boolean;
    binanceConnected: boolean;
    
    // Sovereign State
    sovereignState: SovereignState;
}

export interface PortfolioActions {
    setBalance: (balance: number, equity?: number) => void;
    setWalletBalances: (balances: Record<string, WalletBalance>) => void;
    setHasApiKeys: (hasKeys: boolean) => void;
    setBinanceConnected: (connected: boolean) => void;
    setSovereignState: (state: SovereignState) => void;
}

export type PortfolioStore = PortfolioState & PortfolioActions;
