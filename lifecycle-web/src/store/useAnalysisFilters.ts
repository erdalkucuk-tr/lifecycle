import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { toNumber } from "../utils/decimal";

// Default değerler - backend'den yüklenene kadar kullanılır
// Gerçek default'lar shared/config/central_config.py'den gelir
const FALLBACK_DEFAULTS = {
  minConfidence: 75,
  maxConfidence: 100,
  rsiEnabled: false,
  rsiBuyMin: 15,
  rsiBuyMax: 85,
  volatilityEnabled: false,
  minVolatility3h: 0.15,
  marketConditionEnabled: false,
  allowLowVolatility: true,
  showBuySignals: true,
  showSellSignals: true,
  showNeutralSignals: true,
};

// Backend'den yüklenen merkezi default değerler
let CENTRAL_DEFAULTS = { ...FALLBACK_DEFAULTS };

export interface AnalysisFilterSettings {
  // Confidence Range (0-100)
  minConfidence: number;
  maxConfidence: number;
  
  // RSI
  rsiEnabled: boolean;
  rsiBuyMin: number;
  rsiBuyMax: number;
  
  // Volatility
  volatilityEnabled: boolean;
  minVolatility3h: number;
  
  // Market Condition
  marketConditionEnabled: boolean;
  allowLowVolatility: boolean;
  
  // Signal Type
  showBuySignals: boolean;
  showSellSignals: boolean;
  showNeutralSignals: boolean;
  
  // Coin Filter
  coinFilterEnabled: boolean;
  selectedCoins: string[];
  
  // Sync status
  isSyncing: boolean;
  lastSyncedAt: string | null;
  isLoadedFromDb: boolean;
}

interface AnalysisFiltersState extends AnalysisFilterSettings {
  // Actions
  setMinConfidence: (value: number) => void;
  setMaxConfidence: (value: number) => void;
  setConfidenceRange: (min: number, max: number) => void;
  setRsiEnabled: (enabled: boolean) => void;
  setRsiBuyMin: (value: number) => void;
  setRsiBuyMax: (value: number) => void;
  setVolatilityEnabled: (enabled: boolean) => void;
  setMinVolatility3h: (value: number) => void;
  setMarketConditionEnabled: (enabled: boolean) => void;
  setAllowLowVolatility: (allow: boolean) => void;
  setShowBuySignals: (show: boolean) => void;
  setShowSellSignals: (show: boolean) => void;
  setShowNeutralSignals: (show: boolean) => void;
  setCoinFilterEnabled: (enabled: boolean) => void;
  setSelectedCoins: (coins: string[]) => void;
  resetToDefaults: () => void;
  setSyncing: (syncing: boolean) => void;
  setLastSyncedAt: (date: string | null) => void;
  setLoadedFromDb: (loaded: boolean) => void;
  loadFromDb: (data: Partial<AnalysisFilterSettings>) => void;
  setCentralDefaults: (defaults: typeof FALLBACK_DEFAULTS) => void;
}

// Backend'den merkezi default'ları yükle
export function setCentralDefaults(defaults: typeof FALLBACK_DEFAULTS) {
  CENTRAL_DEFAULTS = { ...defaults };
}

// Merkezi default'ları al
export function getCentralDefaults() {
  return CENTRAL_DEFAULTS;
}

// Varsayılan değerler - merkezi config'den (backend'den yüklenir)
const getDefaultSettings = (): AnalysisFilterSettings => ({
  minConfidence: CENTRAL_DEFAULTS.minConfidence,
  maxConfidence: CENTRAL_DEFAULTS.maxConfidence,
  rsiEnabled: CENTRAL_DEFAULTS.rsiEnabled,
  rsiBuyMin: CENTRAL_DEFAULTS.rsiBuyMin,
  rsiBuyMax: CENTRAL_DEFAULTS.rsiBuyMax,
  volatilityEnabled: CENTRAL_DEFAULTS.volatilityEnabled,
  minVolatility3h: CENTRAL_DEFAULTS.minVolatility3h,
  marketConditionEnabled: CENTRAL_DEFAULTS.marketConditionEnabled,
  allowLowVolatility: CENTRAL_DEFAULTS.allowLowVolatility,
  showBuySignals: CENTRAL_DEFAULTS.showBuySignals,
  showSellSignals: CENTRAL_DEFAULTS.showSellSignals,
  showNeutralSignals: CENTRAL_DEFAULTS.showNeutralSignals,
  coinFilterEnabled: false,
  selectedCoins: [],
  isSyncing: false,
  lastSyncedAt: null,
  isLoadedFromDb: false,
});

export const useAnalysisFilters = create<AnalysisFiltersState>()(
  persist(
    (set, get) => ({
      ...getDefaultSettings(),
      
      setMinConfidence: (value) => set((state) => ({ 
        minConfidence: Math.min(value, state.maxConfidence) 
      })),
      setMaxConfidence: (value) => set((state) => ({ 
        maxConfidence: Math.max(value, state.minConfidence) 
      })),
      setConfidenceRange: (min, max) => set({ 
        minConfidence: min, 
        maxConfidence: max 
      }),
      setRsiEnabled: (enabled) => set({ rsiEnabled: enabled }),
      setRsiBuyMin: (value) => set({ rsiBuyMin: value }),
      setRsiBuyMax: (value) => set({ rsiBuyMax: value }),
      setVolatilityEnabled: (enabled) => set({ volatilityEnabled: enabled }),
      setMinVolatility3h: (value) => set({ minVolatility3h: value }),
      setMarketConditionEnabled: (enabled) => set({ marketConditionEnabled: enabled }),
      setAllowLowVolatility: (allow) => set({ allowLowVolatility: allow }),
      setShowBuySignals: (show) => set({ showBuySignals: show }),
      setShowSellSignals: (show) => set({ showSellSignals: show }),
      setShowNeutralSignals: (show) => set({ showNeutralSignals: show }),
      setCoinFilterEnabled: (enabled) => set({ coinFilterEnabled: enabled }),
      setSelectedCoins: (coins) => set({ selectedCoins: coins }),
      
      // Varsayılana dön - merkezi config değerlerini kullan (dosyadan)
      resetToDefaults: () => set({
        ...getDefaultSettings(),
        isSyncing: get().isSyncing,
        lastSyncedAt: null,
        isLoadedFromDb: false,
      }),
      
      setSyncing: (syncing) => set({ isSyncing: syncing }),
      setLastSyncedAt: (date) => set({ lastSyncedAt: date }),
      setLoadedFromDb: (loaded) => set({ isLoadedFromDb: loaded }),
      
      // Veritabanından yükle (kullanıcının değiştirdiği değerler)
      loadFromDb: (data) => set({
        ...data,
        isLoadedFromDb: true,
      }),
      setCentralDefaults: (defaults) => {
        CENTRAL_DEFAULTS = { ...defaults };
      },
    }),
    {
      name: 'lifecycle-analysis-filters',
    }
  )
);

// Değerin default'tan farklı olup olmadığını kontrol et
export function isValueChanged<K extends keyof typeof CENTRAL_DEFAULTS>(key: K, value: typeof CENTRAL_DEFAULTS[K]): boolean {
  return value !== CENTRAL_DEFAULTS[key];
}

// Tüm değerlerin default olup olmadığını kontrol et
export function hasAnyChanges(settings: AnalysisFilterSettings): boolean {
  return (
    settings.minConfidence !== CENTRAL_DEFAULTS.minConfidence ||
    settings.maxConfidence !== CENTRAL_DEFAULTS.maxConfidence ||
    settings.rsiEnabled !== CENTRAL_DEFAULTS.rsiEnabled ||
    settings.rsiBuyMin !== CENTRAL_DEFAULTS.rsiBuyMin ||
    settings.rsiBuyMax !== CENTRAL_DEFAULTS.rsiBuyMax ||
    settings.volatilityEnabled !== CENTRAL_DEFAULTS.volatilityEnabled ||
    settings.minVolatility3h !== CENTRAL_DEFAULTS.minVolatility3h ||
    settings.showBuySignals !== CENTRAL_DEFAULTS.showBuySignals ||
    settings.showSellSignals !== CENTRAL_DEFAULTS.showSellSignals ||
    settings.showNeutralSignals !== CENTRAL_DEFAULTS.showNeutralSignals
  );
}

// Default değerleri export et (diğer componentler için)
export const ANALYSIS_FILTER_DEFAULTS = CENTRAL_DEFAULTS;

// Helper function to filter logs based on user settings
export function filterLogsByUserSettings(
  logs: any[],
  settings: AnalysisFilterSettings
): any[] {
  return logs.filter((log) => {
    // 1. Confidence range filter (min AND max)
    const confidence = Math.abs(log.score || 0) * 100;
    if (confidence < settings.minConfidence) return false;
    if (confidence > settings.maxConfidence) return false;
    
    // 2. Signal type filter
    const signal = log.signal || '';
    const isBuy = signal.includes('BUY');
    const isSell = signal.includes('SELL');
    const isNeutral = !isBuy && !isSell;
    
    if (isBuy && !settings.showBuySignals) return false;
    if (isSell && !settings.showSellSignals) return false;
    if (isNeutral && !settings.showNeutralSignals) return false;
    
    // 3. Coin filter
    if (settings.coinFilterEnabled && settings.selectedCoins.length > 0) {
      if (!settings.selectedCoins.includes(log.symbol)) return false;
    }
    
    // 4. Parse message for detailed filters
    const message = log.message || '';
    
    // RSI filter
    if (settings.rsiEnabled) {
      const rsiMatch = message.match(/rsi:(\d+)/i);
      if (rsiMatch) {
        const rsi = parseInt(rsiMatch[1]);
        if (isBuy && (rsi < settings.rsiBuyMin || rsi > settings.rsiBuyMax)) return false;
      }
    }
    
    // Volatility filter
    if (settings.volatilityEnabled) {
      const volMatch = message.match(/volatility_3h:%?([\d.]+)/i);
      if (volMatch) {
        const vol = toNumber(volMatch[1]);
        if (vol < settings.minVolatility3h) return false;
      }
    }
    
    // Market condition filter
    if (settings.marketConditionEnabled && !settings.allowLowVolatility) {
      if (message.toLowerCase().includes('low_vola')) return false;
    }
    
    return true;
  });
}
