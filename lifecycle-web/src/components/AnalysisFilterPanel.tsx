"use client";

import { useState, useCallback, useEffect, useRef } from "react";
import { Settings2, RotateCcw, ChevronDown, ChevronUp, Filter, Save, Loader2, Check, Cloud, RefreshCw } from "lucide-react";
import { useAnalysisFilters, hasAnyChanges, ANALYSIS_FILTER_DEFAULTS, setCentralDefaults } from "@/store/useAnalysisFilters";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

// =============================================================================
// DUAL RANGE SLIDER COMPONENT
// =============================================================================
interface DualRangeSliderProps {
  label: string;
  minValue: number;
  maxValue: number;
  min: number;
  max: number;
  step?: number;
  unit?: string;
  onMinChange: (value: number) => void;
  onMaxChange: (value: number) => void;
  onChangeComplete?: (min: number, max: number) => void;
  spotThreshold?: number;
  futuresThreshold?: number;
}

function DualRangeSlider({
  label,
  minValue,
  maxValue,
  min,
  max,
  step = 1,
  unit = "",
  onMinChange,
  onMaxChange,
  onChangeComplete,
  spotThreshold,
  futuresThreshold,
}: DualRangeSliderProps) {
  const trackRef = useRef<HTMLDivElement>(null);
  const [isDragging, setIsDragging] = useState<"min" | "max" | null>(null);

  const getPercent = (value: number) => ((value - min) / (max - min)) * 100;

  const handleMouseDown = (thumb: "min" | "max") => (e: React.MouseEvent) => {
    e.preventDefault();
    setIsDragging(thumb);
  };

  const handleMouseMove = useCallback(
    (e: MouseEvent) => {
      if (!isDragging || !trackRef.current) return;

      const rect = trackRef.current.getBoundingClientRect();
      const percent = Math.max(0, Math.min(100, ((e.clientX - rect.left) / rect.width) * 100));
      const rawValue = min + (percent / 100) * (max - min);
      const value = Math.round(rawValue / step) * step;

      if (isDragging === "min") {
        onMinChange(Math.min(value, maxValue - step));
      } else {
        onMaxChange(Math.max(value, minValue + step));
      }
    },
    [isDragging, min, max, step, minValue, maxValue, onMinChange, onMaxChange]
  );

  const handleMouseUp = useCallback(() => {
    if (isDragging && onChangeComplete) {
      onChangeComplete(minValue, maxValue);
    }
    setIsDragging(null);
  }, [isDragging, minValue, maxValue, onChangeComplete]);

  useEffect(() => {
    if (isDragging) {
      window.addEventListener("mousemove", handleMouseMove);
      window.addEventListener("mouseup", handleMouseUp);
      return () => {
        window.removeEventListener("mousemove", handleMouseMove);
        window.removeEventListener("mouseup", handleMouseUp);
      };
    }
  }, [isDragging, handleMouseMove, handleMouseUp]);

  const minPercent = getPercent(minValue);
  const maxPercent = getPercent(maxValue);

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-xs text-gray-400">{label}</span>
        <div className="flex items-center gap-2">
          <span className="px-2 py-0.5 bg-trade-red/20 text-trade-red text-[10px] font-mono rounded">
            Min: {minValue}{unit}
          </span>
          <span className="px-2 py-0.5 bg-trade-green/20 text-trade-green text-[10px] font-mono rounded">
            Max: {maxValue}{unit}
          </span>
        </div>
      </div>

      {/* Track */}
      <div ref={trackRef} className="relative h-8 flex items-center">
        {/* Background Track */}
        <div className="absolute w-full h-2 bg-gray-700 rounded-full" />

        {/* Threshold Markers */}
        {spotThreshold !== undefined && (
          <div
            className="absolute w-0.5 h-4 bg-trade-green/50 rounded-full z-10"
            style={{ left: `${getPercent(spotThreshold)}%` }}
            title={`SPOT: ${spotThreshold}%`}
          />
        )}
        {futuresThreshold !== undefined && (
          <div
            className="absolute w-0.5 h-4 bg-binance-yellow/50 rounded-full z-10"
            style={{ left: `${getPercent(futuresThreshold)}%` }}
            title={`FUTURES: ${futuresThreshold}%`}
          />
        )}

        {/* Active Range */}
        <div
          className="absolute h-2 bg-gradient-to-r from-trade-red via-binance-yellow to-trade-green rounded-full"
          style={{
            left: `${minPercent}%`,
            width: `${maxPercent - minPercent}%`,
          }}
        />

        {/* Min Thumb */}
        <div
          className={`absolute w-5 h-5 bg-white border-2 border-trade-red rounded-full cursor-grab shadow-lg transform -translate-x-1/2 z-20 transition-transform ${
            isDragging === "min" ? "scale-125 cursor-grabbing" : "hover:scale-110"
          }`}
          style={{ left: `${minPercent}%` }}
          onMouseDown={handleMouseDown("min")}
        >
          <div className="absolute -top-6 left-1/2 -translate-x-1/2 px-1.5 py-0.5 bg-trade-red text-white text-[9px] font-bold rounded whitespace-nowrap">
            {minValue}{unit}
          </div>
        </div>

        {/* Max Thumb */}
        <div
          className={`absolute w-5 h-5 bg-white border-2 border-trade-green rounded-full cursor-grab shadow-lg transform -translate-x-1/2 z-20 transition-transform ${
            isDragging === "max" ? "scale-125 cursor-grabbing" : "hover:scale-110"
          }`}
          style={{ left: `${maxPercent}%` }}
          onMouseDown={handleMouseDown("max")}
        >
          <div className="absolute -top-6 left-1/2 -translate-x-1/2 px-1.5 py-0.5 bg-trade-green text-white text-[9px] font-bold rounded whitespace-nowrap">
            {maxValue}{unit}
          </div>
        </div>
      </div>

      {/* Scale Labels */}
      <div className="flex justify-between text-[9px] text-gray-600 px-1">
        <span>{min}{unit}</span>
        <span className="text-trade-green">SPOT ≥{spotThreshold}{unit}</span>
        <span className="text-binance-yellow">FUTURES ≥{futuresThreshold}{unit}</span>
        <span>{max}{unit}</span>
      </div>
    </div>
  );
}

// =============================================================================
// SIMPLE SLIDER
// =============================================================================
interface SliderProps {
  label: string;
  value: number;
  min: number;
  max: number;
  step?: number;
  unit?: string;
  onChange: (value: number) => void;
}

function Slider({ label, value, min, max, step = 1, unit = "", onChange }: SliderProps) {
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <span className="text-xs text-gray-400">{label}</span>
        <span className="text-xs font-mono text-binance-yellow">{value}{unit}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full h-1.5 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-binance-yellow"
      />
    </div>
  );
}

// =============================================================================
// TOGGLE
// =============================================================================
interface ToggleProps {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

function Toggle({ label, checked, onChange }: ToggleProps) {
  return (
    <label className="flex items-center justify-between cursor-pointer group">
      <span className="text-xs text-gray-400 group-hover:text-white transition-colors">{label}</span>
      <div
        onClick={() => onChange(!checked)}
        className={`w-10 h-5 rounded-full transition-colors relative ${
          checked ? "bg-binance-yellow" : "bg-gray-700"
        }`}
      >
        <div
          className={`absolute top-0.5 w-4 h-4 rounded-full bg-white transition-transform ${
            checked ? "translate-x-5" : "translate-x-0.5"
          }`}
        />
      </div>
    </label>
  );
}

// =============================================================================
// MAIN COMPONENT
// =============================================================================
export default function AnalysisFilterPanel() {
  const [isOpen, setIsOpen] = useState(false);
  const [saveStatus, setSaveStatus] = useState<"idle" | "saving" | "saved" | "error">("idle");
  const [centralDefaults, setCentralDefaultsState] = useState(ANALYSIS_FILTER_DEFAULTS);
  const filters = useAnalysisFilters();
  const { sendCommand, connected } = useBackendWebSocket();
  const saveTimeoutRef = useRef<NodeJS.Timeout | undefined>(undefined);
  const hasLoadedFromDb = useRef(false);
  const hasLoadedDefaults = useRef(false);

  // Backend'den merkezi default değerleri yükle
  useEffect(() => {
    if (connected && !hasLoadedDefaults.current) {
      loadDefaultsFromBackend();
      hasLoadedDefaults.current = true;
    }
  }, [connected]);

  // Backend'den default değerleri yükle (shared/config/central_config.py)
  const loadDefaultsFromBackend = useCallback(async () => {
    if (!connected) return;
    
    try {
      const result = await sendCommand<{ 
        success: boolean; 
        defaults: { ANALYSIS_FILTERS: typeof ANALYSIS_FILTER_DEFAULTS } 
      }>("GET_DEFAULT_SETTINGS", {});
      
      if (result?.success && result.defaults?.ANALYSIS_FILTERS) {
        setCentralDefaultsState(result.defaults.ANALYSIS_FILTERS);
        // Global store'u da güncelle
        filters.setCentralDefaults(result.defaults.ANALYSIS_FILTERS);
      }
    } catch (e) {
      // Backend'e ulaşılamazsa fallback değerler kullanılır
    }
  }, [connected, sendCommand]);

  // Threshold değerleri merkezi config'den
  const spotThreshold = centralDefaults.minConfidence;
  const futuresThreshold = 98; // FUTURES_MIN_CONFIDENCE * 100

  // Değişiklik var mı kontrol et
  const hasChanges = hasAnyChanges(filters);

  // Sayfa yüklendiğinde DB'den ayarları çek
  useEffect(() => {
    if (connected && !hasLoadedFromDb.current) {
      loadFromBackend();
      hasLoadedFromDb.current = true;
    }
  }, [connected]);

  // DB'den yükle
  const loadFromBackend = useCallback(async () => {
    if (!connected) return;

    try {
      const result = await sendCommand<{ success: boolean; filters: any }>("GET_ANALYSIS_FILTERS", {});
      
      if (result?.success && result.filters) {
        // Veritabanından gelen değerleri yükle
        filters.loadFromDb({
          minConfidence: Math.round(result.filters.min_confidence * 100),
          maxConfidence: Math.round(result.filters.max_confidence * 100),
          rsiEnabled: result.filters.rsi_enabled,
          rsiBuyMin: result.filters.rsi_buy_min,
          rsiBuyMax: result.filters.rsi_buy_max,
          volatilityEnabled: result.filters.volatility_enabled,
          minVolatility3h: result.filters.min_volatility_3h,
          showBuySignals: result.filters.show_buy_signals,
          showSellSignals: result.filters.show_sell_signals,
          showNeutralSignals: result.filters.show_neutral_signals,
        });
      }
    } catch (e) {
      // DB'de kayıt yoksa default değerler kullanılır
    }
  }, [connected, sendCommand, filters]);

  // Backend'e kaydet
  const saveToBackend = useCallback(async () => {
    if (!connected) return;

    setSaveStatus("saving");
    filters.setSyncing(true);

    try {
      const result = await sendCommand("UPDATE_ANALYSIS_FILTERS", {
        min_confidence: filters.minConfidence / 100,
        max_confidence: filters.maxConfidence / 100,
        rsi_enabled: filters.rsiEnabled,
        rsi_buy_min: filters.rsiBuyMin,
        rsi_buy_max: filters.rsiBuyMax,
        volatility_enabled: filters.volatilityEnabled,
        min_volatility_3h: filters.minVolatility3h,
        show_buy_signals: filters.showBuySignals,
        show_sell_signals: filters.showSellSignals,
        show_neutral_signals: filters.showNeutralSignals,
      });

      if (result?.success) {
        setSaveStatus("saved");
        filters.setLastSyncedAt(new Date().toISOString());
      } else {
        setSaveStatus("error");
      }
    } catch (e) {
      setSaveStatus("error");
    } finally {
      filters.setSyncing(false);
      
      if (saveTimeoutRef.current) clearTimeout(saveTimeoutRef.current);
      saveTimeoutRef.current = setTimeout(() => setSaveStatus("idle"), 2000);
    }
  }, [connected, sendCommand, filters]);

  // Varsayılana dön - backend'den gelen merkezi default değerleri kullan
  const handleResetToDefaults = useCallback(async () => {
    // Store'u merkezi default'lara sıfırla
    filters.resetToDefaults();
    
    // Backend'e de default değerleri kaydet (DB'yi güncelle)
    if (connected) {
      await sendCommand("UPDATE_ANALYSIS_FILTERS", {
        min_confidence: centralDefaults.minConfidence / 100,
        max_confidence: centralDefaults.maxConfidence / 100,
        rsi_enabled: centralDefaults.rsiEnabled,
        rsi_buy_min: centralDefaults.rsiBuyMin,
        rsi_buy_max: centralDefaults.rsiBuyMax,
        volatility_enabled: centralDefaults.volatilityEnabled,
        min_volatility_3h: centralDefaults.minVolatility3h,
        show_buy_signals: centralDefaults.showBuySignals,
        show_sell_signals: centralDefaults.showSellSignals,
        show_neutral_signals: centralDefaults.showNeutralSignals,
      });
    }
  }, [connected, sendCommand, filters, centralDefaults]);

  // Confidence değiştiğinde otomatik kaydet
  const handleConfidenceChangeComplete = useCallback(
    (min: number, max: number) => {
      if (saveTimeoutRef.current) clearTimeout(saveTimeoutRef.current);
      saveTimeoutRef.current = setTimeout(() => {
        saveToBackend();
      }, 500);
    },
    [saveToBackend]
  );

  return (
    <div className="bg-[#181A20] border border-white/5 rounded-2xl overflow-hidden">
      {/* Header */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between p-4 hover:bg-white/5 transition-colors"
      >
        <div className="flex items-center gap-3">
          <div className="p-2 bg-binance-yellow/10 rounded-lg">
            <Filter size={16} className="text-binance-yellow" />
          </div>
          <div className="text-left">
            <div className="text-sm font-bold text-white">Güven Aralığı Filtresi</div>
            <div className="text-[10px] text-gray-500">
              {filters.minConfidence}% - {filters.maxConfidence}% aralığında göster
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {filters.isSyncing && <Loader2 size={14} className="animate-spin text-binance-yellow" />}
          {saveStatus === "saved" && <Check size={14} className="text-trade-green" />}
          {hasChanges && (
            <span className="px-2 py-0.5 bg-binance-yellow/20 text-binance-yellow text-[10px] font-bold rounded">
              Özel
            </span>
          )}
          {isOpen ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
        </div>
      </button>

      {/* Content */}
      {isOpen && (
        <div className="p-4 pt-0 space-y-6 border-t border-white/5">
          {/* Confidence Range - DUAL SLIDER */}
          <div className="space-y-4 pt-4">
            <div className="flex items-center justify-between">
              <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">
                Güven Skoru Aralığı
              </div>
              {connected && (
                <div className="flex items-center gap-1 text-[9px] text-gray-600">
                  <Cloud size={10} />
                  <span>Otomatik Senkronize</span>
                </div>
              )}
            </div>

            <DualRangeSlider
              label="Güven Aralığı"
              minValue={filters.minConfidence}
              maxValue={filters.maxConfidence}
              min={0}
              max={100}
              step={1}
              unit="%"
              onMinChange={filters.setMinConfidence}
              onMaxChange={filters.setMaxConfidence}
              onChangeComplete={handleConfidenceChangeComplete}
              spotThreshold={spotThreshold}
              futuresThreshold={futuresThreshold}
            />

            {/* Quick Presets */}
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => {
                  filters.setConfidenceRange(0, 100);
                  handleConfidenceChangeComplete(0, 100);
                }}
                className="px-3 py-1.5 bg-white/5 hover:bg-white/10 border border-white/10 rounded-lg text-[10px] font-bold text-gray-400 hover:text-white transition-colors"
              >
                Tümü (0-100%)
              </button>
              <button
                onClick={() => {
                  filters.setConfidenceRange(spotThreshold, 100);
                  handleConfidenceChangeComplete(spotThreshold, 100);
                }}
                className="px-3 py-1.5 bg-trade-green/10 hover:bg-trade-green/20 border border-trade-green/30 rounded-lg text-[10px] font-bold text-trade-green transition-colors"
              >
                SPOT+ ({spotThreshold}-100%)
              </button>
              <button
                onClick={() => {
                  filters.setConfidenceRange(futuresThreshold, 100);
                  handleConfidenceChangeComplete(futuresThreshold, 100);
                }}
                className="px-3 py-1.5 bg-binance-yellow/10 hover:bg-binance-yellow/20 border border-binance-yellow/30 rounded-lg text-[10px] font-bold text-binance-yellow transition-colors"
              >
                FUTURES ({futuresThreshold}-100%)
              </button>
              <button
                onClick={() => {
                  filters.setConfidenceRange(50, spotThreshold - 1);
                  handleConfidenceChangeComplete(50, spotThreshold - 1);
                }}
                className="px-3 py-1.5 bg-trade-red/10 hover:bg-trade-red/20 border border-trade-red/30 rounded-lg text-[10px] font-bold text-trade-red transition-colors"
              >
                Düşük (50-{spotThreshold - 1}%)
              </button>
            </div>

            {/* Info Box */}
            <div className="p-3 bg-binance-yellow/5 border border-binance-yellow/20 rounded-xl">
              <div className="text-[10px] text-binance-yellow font-bold mb-1">📊 Filtre Bilgisi</div>
              <div className="text-[10px] text-gray-400 leading-relaxed">
                Minimum altındaki analizler <span className="text-trade-red font-bold">kaydedilmez</span> ve gösterilmez.
                Backend bu değerlere göre filtreleme yapar.
              </div>
            </div>
          </div>

          {/* Signal Types */}
          <div className="space-y-3">
            <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">
              Sinyal Türleri
            </div>
            <div className="space-y-2">
              <Toggle
                label="BUY Sinyalleri"
                checked={filters.showBuySignals}
                onChange={(v) => { filters.setShowBuySignals(v); saveToBackend(); }}
              />
              <Toggle
                label="SELL Sinyalleri"
                checked={filters.showSellSignals}
                onChange={(v) => { filters.setShowSellSignals(v); saveToBackend(); }}
              />
              <Toggle
                label="NEUTRAL Sinyalleri"
                checked={filters.showNeutralSignals}
                onChange={(v) => { filters.setShowNeutralSignals(v); saveToBackend(); }}
              />
            </div>
          </div>

          {/* RSI */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">
                RSI Filtresi
              </div>
              <Toggle
                label=""
                checked={filters.rsiEnabled}
                onChange={(v) => { filters.setRsiEnabled(v); saveToBackend(); }}
              />
            </div>
            {filters.rsiEnabled && (
              <div className="space-y-3 pl-2 border-l-2 border-binance-yellow/30">
                <Slider
                  label="RSI Minimum"
                  value={filters.rsiBuyMin}
                  min={0}
                  max={50}
                  onChange={filters.setRsiBuyMin}
                />
                <Slider
                  label="RSI Maximum"
                  value={filters.rsiBuyMax}
                  min={50}
                  max={100}
                  onChange={filters.setRsiBuyMax}
                />
              </div>
            )}
          </div>

          {/* Volatility */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">
                Volatilite Filtresi
              </div>
              <Toggle
                label=""
                checked={filters.volatilityEnabled}
                onChange={(v) => { filters.setVolatilityEnabled(v); saveToBackend(); }}
              />
            </div>
            {filters.volatilityEnabled && (
              <div className="pl-2 border-l-2 border-binance-yellow/30">
                <Slider
                  label="Min. 3h Volatilite"
                  value={filters.minVolatility3h}
                  min={0}
                  max={5}
                  step={0.05}
                  unit="%"
                  onChange={filters.setMinVolatility3h}
                />
              </div>
            )}
          </div>

          {/* Actions */}
          <div className="flex gap-2">
            <button
              onClick={saveToBackend}
              disabled={!connected || filters.isSyncing}
              className="flex-1 flex items-center justify-center gap-2 py-3 bg-binance-yellow/10 hover:bg-binance-yellow/20 border border-binance-yellow/30 rounded-xl text-sm font-bold text-binance-yellow transition-colors disabled:opacity-50"
            >
              {filters.isSyncing ? (
                <Loader2 size={14} className="animate-spin" />
              ) : saveStatus === "saved" ? (
                <Check size={14} />
              ) : (
                <Save size={14} />
              )}
              {saveStatus === "saved" ? "Kaydedildi" : "Kaydet"}
            </button>
            <button
              onClick={() => { filters.resetToDefaults(); saveToBackend(); }}
              className="flex items-center justify-center gap-2 px-4 py-3 bg-white/5 hover:bg-white/10 border border-white/10 rounded-xl text-sm font-bold text-gray-400 hover:text-white transition-colors"
            >
              <RotateCcw size={14} />
            </button>
          </div>

          {/* Sync Status */}
          {filters.lastSyncedAt && (
            <div className="text-center text-[9px] text-gray-600">
              Son senkronizasyon: {new Date(filters.lastSyncedAt).toLocaleString("tr-TR")}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
