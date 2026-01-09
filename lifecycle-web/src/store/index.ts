/**
 * Store Index
 * Lifecycle Sovereign OS - Feature-based State Management
 * 
 * Merkezi konfigürasyon ile entegre edilmiştir.
 * Re-exports all stores for backward compatibility with existing useStore imports.
 * New code should import from specific store modules.
 */

// Feature stores
export { useMarketStore, selectPrice, selectTicker, selectSubscribedSymbols } from './market';
export { 
    usePortfolioStore, 
    selectBalance, 
    selectEquity, 
    selectWalletBalances, 
    selectSovereignState, 
    selectBinanceConnected, 
    selectTotalValue,
    selectAvailableBalance,
    selectReserveBalance 
} from './portfolio';
export { 
    useTradingStore, 
    selectOrders, 
    selectPositions, 
    selectBotRunning, 
    selectMarketType, 
    selectAiStats, 
    selectOpenOrders, 
    selectActivePositions, 
    selectSignalBySymbol,
    selectHighConfidenceSignals,
    selectSpotEligibleSignals,
    selectCanOpenNewPosition
} from './trading';
export { useConnectionStore, selectIsConnected, selectIsReconnecting, selectLatency, selectLogs } from './connection';

// Central store (new unified store)
export { 
    useTradingStore as useCentralTradingStore,
    useUserStore,
    useConnectionStore as useCentralConnectionStore,
    useUIStore
} from './central-store';

// Types
export type { MarketStore, TickerInfo } from './market';
export type { PortfolioStore, WalletBalance, SovereignState } from './portfolio';
export type { TradingStore, Order, Position, Execution, Trade, AISignal } from './trading';
export type { ConnectionStore, LogEntry } from './connection';

// Legacy store for backward compatibility
export { useStore } from './useStore';
