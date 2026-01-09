/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                    🏛️ LIFECYCLE CENTRAL STORE                                ║
 * ║                    Merkezi State Yönetimi (Zustand)                          ║
 * ╠══════════════════════════════════════════════════════════════════════════════╣
 * ║  Tüm global state bu merkezi store üzerinden yönetilir.                      ║
 * ║  - Trading state                                                             ║
 * ║  - User state                                                                ║
 * ║  - WebSocket connection state                                                ║
 * ║  - UI state                                                                  ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */

import { create } from "zustand";
import { devtools, persist } from "zustand/middleware";
import { TRADING } from "@/lib/constants";

// =============================================================================
// TYPES
// =============================================================================
interface Position {
  id: string;
  symbol: string;
  side: "LONG" | "SHORT";
  entryPrice: number;
  currentPrice: number;
  quantity: number;
  pnl: number;
  pnlPercent: number;
  leverage?: number;
  liquidationPrice?: number;
}

interface Order {
  id: string;
  symbol: string;
  side: "BUY" | "SELL";
  type: "MARKET" | "LIMIT" | "STOP_LOSS" | "TAKE_PROFIT";
  price?: number;
  quantity: number;
  status: "NEW" | "FILLED" | "PARTIALLY_FILLED" | "CANCELED";
  createdAt: string;
}

interface Balance {
  asset: string;
  free: number;
  locked: number;
  usdValue: number;
}

interface User {
  id: string;
  email: string;
  name: string;
  role: "user" | "admin" | "superadmin";
  kycStatus: "pending" | "approved" | "rejected";
  tier: "free" | "basic" | "pro" | "enterprise";
}

interface TradingState {
  // Balances
  totalBalance: number;
  availableBalance: number;
  reserveBalance: number;
  balances: Balance[];
  
  // Positions & Orders
  positions: Position[];
  orders: Order[];
  
  // Trading Stats
  dailyPnl: number;
  dailyPnlPercent: number;
  totalTrades: number;
  winRate: number;
  
  // Bot Status
  botRunning: boolean;
  botMode: "spot" | "futures" | "hybrid";
  
  // Actions
  setBalances: (balances: Balance[], totalUsd: number) => void;
  setPositions: (positions: Position[]) => void;
  setOrders: (orders: Order[]) => void;
  updatePosition: (position: Position) => void;
  removePosition: (positionId: string) => void;
  setBotStatus: (running: boolean, mode?: "spot" | "futures" | "hybrid") => void;
  setDailyStats: (pnl: number, pnlPercent: number, trades: number, winRate: number) => void;
}

interface UserState {
  user: User | null;
  isAuthenticated: boolean;
  token: string | null;
  
  // Actions
  setUser: (user: User, token: string) => void;
  clearUser: () => void;
  updateUser: (updates: Partial<User>) => void;
}

interface ConnectionState {
  wsConnected: boolean;
  binanceConnected: boolean;
  lastHeartbeat: number | null;
  
  // Actions
  setWsConnected: (connected: boolean) => void;
  setBinanceConnected: (connected: boolean) => void;
  setHeartbeat: () => void;
}

interface UIState {
  sidebarOpen: boolean;
  activeModal: string | null;
  notifications: Array<{ id: string; type: "success" | "error" | "warning" | "info"; message: string }>;
  
  // Actions
  toggleSidebar: () => void;
  openModal: (modalId: string) => void;
  closeModal: () => void;
  addNotification: (type: "success" | "error" | "warning" | "info", message: string) => void;
  removeNotification: (id: string) => void;
}

// =============================================================================
// TRADING STORE
// =============================================================================
export const useTradingStore = create<TradingState>()(
  devtools(
    (set) => ({
      // Initial State
      totalBalance: 0,
      availableBalance: 0,
      reserveBalance: 0,
      balances: [],
      positions: [],
      orders: [],
      dailyPnl: 0,
      dailyPnlPercent: 0,
      totalTrades: 0,
      winRate: 0,
      botRunning: false,
      botMode: "spot",

      // Actions
      setBalances: (balances, totalUsd) => set({
        balances,
        totalBalance: totalUsd,
        availableBalance: totalUsd * TRADING.USABLE_RATIO,
        reserveBalance: totalUsd * TRADING.RESERVE_RATIO,
      }),

      setPositions: (positions) => set({ positions }),
      
      setOrders: (orders) => set({ orders }),

      updatePosition: (position) => set((state) => ({
        positions: state.positions.map((p) => 
          p.id === position.id ? position : p
        ),
      })),

      removePosition: (positionId) => set((state) => ({
        positions: state.positions.filter((p) => p.id !== positionId),
      })),

      setBotStatus: (running, mode) => set((state) => ({
        botRunning: running,
        botMode: mode ?? state.botMode,
      })),

      setDailyStats: (pnl, pnlPercent, trades, winRate) => set({
        dailyPnl: pnl,
        dailyPnlPercent: pnlPercent,
        totalTrades: trades,
        winRate,
      }),
    }),
    { name: "trading-store" }
  )
);

// =============================================================================
// USER STORE
// =============================================================================
export const useUserStore = create<UserState>()(
  devtools(
    persist(
      (set) => ({
        user: null,
        isAuthenticated: false,
        token: null,

        setUser: (user, token) => set({
          user,
          token,
          isAuthenticated: true,
        }),

        clearUser: () => set({
          user: null,
          token: null,
          isAuthenticated: false,
        }),

        updateUser: (updates) => set((state) => ({
          user: state.user ? { ...state.user, ...updates } : null,
        })),
      }),
      { name: "user-store", partialize: (state) => ({ token: state.token }) }
    ),
    { name: "user-store" }
  )
);

// =============================================================================
// CONNECTION STORE
// =============================================================================
export const useConnectionStore = create<ConnectionState>()(
  devtools(
    (set) => ({
      wsConnected: false,
      binanceConnected: false,
      lastHeartbeat: null,

      setWsConnected: (connected) => set({ wsConnected: connected }),
      setBinanceConnected: (connected) => set({ binanceConnected: connected }),
      setHeartbeat: () => set({ lastHeartbeat: Date.now() }),
    }),
    { name: "connection-store" }
  )
);

// =============================================================================
// UI STORE
// =============================================================================
export const useUIStore = create<UIState>()(
  devtools(
    (set) => ({
      sidebarOpen: true,
      activeModal: null,
      notifications: [],

      toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
      
      openModal: (modalId) => set({ activeModal: modalId }),
      
      closeModal: () => set({ activeModal: null }),

      addNotification: (type, message) => set((state) => ({
        notifications: [
          ...state.notifications,
          { id: crypto.randomUUID(), type, message },
        ],
      })),

      removeNotification: (id) => set((state) => ({
        notifications: state.notifications.filter((n) => n.id !== id),
      })),
    }),
    { name: "ui-store" }
  )
);

// =============================================================================
// SELECTORS (Performance Optimized)
// =============================================================================
export const selectTotalBalance = (state: TradingState) => state.totalBalance;
export const selectPositions = (state: TradingState) => state.positions;
export const selectOpenPositionsCount = (state: TradingState) => state.positions.length;
export const selectBotRunning = (state: TradingState) => state.botRunning;
export const selectIsAuthenticated = (state: UserState) => state.isAuthenticated;
export const selectUser = (state: UserState) => state.user;
export const selectWsConnected = (state: ConnectionState) => state.wsConnected;
