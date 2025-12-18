"use client";

import { useState, useEffect, useCallback } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { useRouter } from "next/navigation";
import {
    Settings, Shield, Zap, TrendingUp, Activity,
    Clock, AlertTriangle, RefreshCw, CheckCircle, Filter,
    Target, Percent, Timer, BarChart3, Bot, Sliders, Save, ArrowLeft, DollarSign,
    Info, HelpCircle, X
} from "lucide-react";



// --- Categories with enhanced descriptions ---
// Requirements: 10.1, 10.2, 10.3 - Group settings by category with clear labels and descriptions
const CATEGORIES = [
    { id: "basic", label: "Temel Ayarlar", icon: Settings, description: "Botun ana çalışma parametreleri - işlem çiftleri, pozisyon sayısı ve büyüklüğü" },
    { id: "risk", label: "Risk Yönetimi", icon: Shield, description: "Stop Loss, Take Profit ve pozisyon kontrolleri - sermaye koruma ayarları" },
    { id: "filters", label: "Filtreler", icon: Filter, description: "Analiz ve işlem filtreleri - AI güven skoru, volatilite ve teknik göstergeler" },
    { id: "strategy", label: "Strateji", icon: TrendingUp, description: "Piyasa koşullarına göre strateji ayarları - trend, volatilite ve yatay piyasa parametreleri" },
    { id: "timing", label: "Zamanlama", icon: Timer, description: "Bot hızı ve soğuma süreleri - analiz döngüsü ve pozisyon bekleme süreleri" },
    { id: "blacklist", label: "Blacklist", icon: AlertTriangle, description: "Düşük güvenli coinlerin yönetimi - otomatik blacklist kuralları" },
];


// --- Complete Field Mapping with enhanced validation ---
// Requirements: 10.5 - Display min/max values for numeric settings
const SETTING_FIELDS: Record<string, Array<{
    key: string;
    label: string;
    type: "number" | "list" | "boolean";
    step?: number;
    description?: string;
    tooltip?: string;
    unit?: string;
    min?: number;
    max?: number;
    defaultValue?: number | string | boolean;
}>> = {
    basic: [
        {
            key: "DEFAULT_TRADING_PAIRS",
            label: "Varsayılan İşlem Çiftleri",
            type: "list",
            description: "Botun takip edeceği coin listesi. Virgülle ayırarak yazın.",
            tooltip: "Örnek: BTCUSDT, ETHUSDT, SOLUSDT. Boş bırakırsanız tüm USDT çiftleri taranır.",
            defaultValue: ""
        },
        {
            key: "MAX_OPEN_POSITIONS",
            label: "Maks. Açık Pozisyon",
            type: "number",
            description: "Aynı anda açık olabilecek maksimum işlem sayısı.",
            tooltip: "Daha fazla pozisyon = daha fazla risk dağılımı, ancak her pozisyon daha küçük olur.",
            min: 1,
            max: 50,
            defaultValue: 10
        },
        {
            key: "POSITION_SIZE_PCT",
            label: "Pozisyon Büyüklüğü",
            type: "number",
            step: 0.5,
            unit: "%",
            description: "Her işlem için kullanılacak bakiye yüzdesi.",
            tooltip: "Önerilen: %2-5. Yüksek değerler riski artırır.",
            min: 0.5,
            max: 100,
            defaultValue: 5
        },
        {
            key: "MIN_TRADE_AMOUNT",
            label: "Min. İşlem Tutarı",
            type: "number",
            unit: "USDT",
            description: "Minimum işlem tutarı.",
            tooltip: "Binance minimum işlem tutarı genellikle 10 USDT'dir.",
            min: 1,
            defaultValue: 10
        },
        {
            key: "TOP_PAIRS_LIMIT",
            label: "Taranacak Coin Sayısı",
            type: "number",
            description: "Her döngüde analiz edilecek maksimum coin sayısı.",
            tooltip: "Daha fazla coin = daha fazla fırsat, ancak analiz süresi artar.",
            min: 10,
            max: 1000,
            defaultValue: 590
        },
    ],
    risk: [
        {
            key: "DEFAULT_SL_MULTIPLIER",
            label: "Varsayılan Stop Loss",
            type: "number",
            step: 0.1,
            unit: "%",
            description: "Genel zarar kesme oranı.",
            tooltip: "Pozisyon bu oranda zarara ulaştığında otomatik kapatılır. Önerilen: %1-5",
            min: 0.1,
            max: 100,
            defaultValue: 30
        },
        {
            key: "DEFAULT_TP_MULTIPLIER",
            label: "Varsayılan Take Profit",
            type: "number",
            step: 0.1,
            unit: "%",
            description: "Genel kar alma oranı.",
            tooltip: "Pozisyon bu oranda kâra ulaştığında otomatik kapatılır. Scalping için: %0.3-1",
            min: 0.1,
            max: 100,
            defaultValue: 0.5
        },
        {
            key: "MAX_POSITIONS_PER_SYMBOL",
            label: "Sembol Başına Maks. Pozisyon",
            type: "number",
            description: "Aynı coin için açılabilecek maksimum pozisyon.",
            tooltip: "Tek bir coine aşırı maruz kalmayı önler.",
            min: 1,
            max: 20,
            defaultValue: 5
        },
        {
            key: "RESERVE_BALANCE_PCT",
            label: "Rezerv Bakiye Oranı",
            type: "number",
            step: 1,
            unit: "%",
            description: "Asla kullanılmayacak bakiye yüzdesi.",
            tooltip: "Bu oran bakiyenizin güvenlik tamponu olarak ayrılır. Önerilen: %33",
            min: 0,
            max: 90,
            defaultValue: 33
        },
        {
            key: "ONLY_CLOSE_PROFITABLE",
            label: "Sadece Kârlı Pozisyonları Kapat",
            type: "boolean",
            description: "SELL sinyalinde sadece kârda olan pozisyonları kapat.",
            tooltip: "Aktif olduğunda, zarardaki pozisyonlar SELL sinyalinde kapatılmaz.",
            defaultValue: false
        },
    ],
    filters: [
        {
            key: "MIN_TRADE_CONFIDENCE",
            label: "Min. Güven Skoru",
            type: "number",
            step: 0.05,
            description: "İşleme girmek için gereken minimum AI güven puanı.",
            tooltip: "0-1 arası. Yüksek değer = daha az işlem, daha yüksek kalite. Önerilen: 0.70",
            min: 0,
            max: 1,
            defaultValue: 0.70
        },
        {
            key: "VOL_3H_THRESHOLD",
            label: "3 Saatlik Volatilite Eşiği",
            type: "number",
            step: 0.01,
            unit: "%",
            description: "Son 3 saatte minimum fiyat değişimi.",
            tooltip: "Bu eşiğin altındaki düşük volatiliteli coinler filtrelenir.",
            min: 0,
            max: 10,
            defaultValue: 0.15
        },
        {
            key: "VOL_1M_THRESHOLD",
            label: "1 Aylık Volatilite Eşiği",
            type: "number",
            step: 0.01,
            unit: "%",
            description: "Yüksek volatilite tespiti için günlük ortalama hareket.",
            tooltip: "Bu eşiğin üzerindeki coinler yüksek volatilite stratejisi kullanır.",
            min: 0,
            max: 50,
            defaultValue: 5
        },
        {
            key: "RSI_BUY_MIN",
            label: "RSI Alt Sınırı (Alış)",
            type: "number",
            description: "RSI bu değerin altındaysa alış riskli.",
            tooltip: "Aşırı satım bölgesi. Genellikle 30 altı aşırı satım kabul edilir.",
            min: 0,
            max: 100,
            defaultValue: 15
        },
        {
            key: "RSI_BUY_MAX",
            label: "RSI Üst Sınırı (Alış)",
            type: "number",
            description: "RSI bu değerin üzerindeyse alış riskli.",
            tooltip: "Aşırı alım bölgesi. Genellikle 70 üstü aşırı alım kabul edilir.",
            min: 0,
            max: 100,
            defaultValue: 85
        },
        {
            key: "ENABLE_BACKTEST_FILTER",
            label: "Backtest Filtresi",
            type: "boolean",
            description: "3 aylık backtest sonucu negatifse işlem yapma.",
            tooltip: "Geçmiş performansı kötü olan coinleri otomatik filtreler.",
            defaultValue: true
        },
        {
            key: "ENABLE_NEWS_FILTER",
            label: "Haber Filtresi",
            type: "boolean",
            description: "AI haber analizi sonucuna göre filtrele.",
            tooltip: "Olumsuz haber akışı olan coinlerde işlem yapmaz.",
            defaultValue: true
        },
        {
            key: "ENABLE_CALENDAR_FILTER",
            label: "Takvim Filtresi",
            type: "boolean",
            description: "Önemli ekonomik etkinliklerde işlem yapma.",
            tooltip: "Fed toplantıları, CPI açıklamaları gibi önemli günlerde işlem yapmaz.",
            defaultValue: true
        },
        {
            key: "ENABLE_TREND_FILTER",
            label: "Trend Filtresi",
            type: "boolean",
            description: "Çoklu zaman dilimi trend analizi filtresi.",
            tooltip: "Ana trende karşı işlem yapmayı engeller.",
            defaultValue: true
        },
    ],
    strategy: [
        {
            key: "MIN_POSITION_PERCENT",
            label: "Min. Pozisyon Oranı",
            type: "number",
            step: 1,
            unit: "%",
            description: "Bakiyenin minimum kaçıyla işlem açılır.",
            tooltip: "Düşük güvenli sinyallerde kullanılacak minimum pozisyon büyüklüğü.",
            min: 1,
            max: 50,
            defaultValue: 2
        },
        {
            key: "MAX_POSITION_PERCENT",
            label: "Maks. Pozisyon Oranı",
            type: "number",
            step: 1,
            unit: "%",
            description: "Bakiyenin maksimum kaçıyla işlem açılır.",
            tooltip: "Yüksek güvenli sinyallerde kullanılacak maksimum pozisyon büyüklüğü.",
            min: 5,
            max: 100,
            defaultValue: 20
        },
        {
            key: "BASE_POSITION_PERCENT",
            label: "Baz Pozisyon Oranı",
            type: "number",
            step: 1,
            unit: "%",
            description: "Varsayılan pozisyon büyüklüğü.",
            tooltip: "Normal koşullarda kullanılacak standart pozisyon büyüklüğü.",
            min: 1,
            max: 50,
            defaultValue: 5
        },
        {
            key: "TREND_SL_MULTIPLIER",
            label: "Trend SL",
            type: "number",
            step: 0.1,
            unit: "%",
            description: "Trend piyasalarında Stop Loss oranı.",
            tooltip: "Güçlü trendlerde daha geniş stop loss kullanılır.",
            min: 0.1,
            max: 100,
            defaultValue: 30
        },
        {
            key: "TREND_TP_MULTIPLIER",
            label: "Trend TP",
            type: "number",
            step: 0.1,
            unit: "%",
            description: "Trend piyasalarında Take Profit oranı.",
            tooltip: "Güçlü trendlerde daha yüksek kar hedefi belirlenir.",
            min: 0.1,
            max: 100,
            defaultValue: 0.5
        },
        {
            key: "VOLATILITY_SL_MULTIPLIER",
            label: "Volatilite SL",
            type: "number",
            step: 0.1,
            unit: "%",
            description: "Yüksek volatilite dönemlerinde Stop Loss oranı.",
            tooltip: "Volatil piyasalarda daha geniş stop loss gerekir.",
            min: 0.1,
            max: 100,
            defaultValue: 30
        },
        {
            key: "VOLATILITY_TP_MULTIPLIER",
            label: "Volatilite TP",
            type: "number",
            step: 0.1,
            unit: "%",
            description: "Yüksek volatilite dönemlerinde Take Profit oranı.",
            tooltip: "Volatil piyasalarda daha yüksek kar potansiyeli vardır.",
            min: 0.1,
            max: 100,
            defaultValue: 0.5
        },
        {
            key: "RANGING_SL_MULTIPLIER",
            label: "Yatay Piyasa SL",
            type: "number",
            step: 0.1,
            unit: "%",
            description: "Yatay (ranging) piyasalarda Stop Loss oranı.",
            tooltip: "Yatay piyasalarda daha sıkı stop loss kullanılır.",
            min: 0.1,
            max: 100,
            defaultValue: 30
        },
        {
            key: "RANGING_TP_MULTIPLIER",
            label: "Yatay Piyasa TP",
            type: "number",
            step: 0.1,
            unit: "%",
            description: "Yatay (ranging) piyasalarda Take Profit oranı.",
            tooltip: "Yatay piyasalarda daha düşük kar hedefi belirlenir.",
            min: 0.1,
            max: 100,
            defaultValue: 0.5
        },
        {
            key: "BACKTEST_DAYS",
            label: "Backtest Süresi",
            type: "number",
            unit: "gün",
            description: "Geçmişe dönük test süresi.",
            tooltip: "Coin performansının değerlendirildiği geçmiş süre.",
            min: 7,
            max: 365,
            defaultValue: 90
        },
    ],
    timing: [
        {
            key: "SCHEDULER_HEDGE_FUND_INTERVAL",
            label: "Analiz Döngü Hızı",
            type: "number",
            unit: "saniye",
            description: "Bot analiz sıklığı.",
            tooltip: "Daha düşük değer = daha hızlı tepki, ancak daha fazla API kullanımı.",
            min: 30,
            max: 3600,
            defaultValue: 60
        },
        {
            key: "POSITION_COOLDOWN_MINUTES",
            label: "Pozisyon Bekleme Süresi",
            type: "number",
            unit: "dakika",
            description: "Aynı coine yeni pozisyon açmak için bekleme.",
            tooltip: "Aynı coine art arda pozisyon açmayı önler.",
            min: 0,
            max: 60,
            defaultValue: 1
        },
        {
            key: "ANALYSIS_CONCURRENCY",
            label: "Eşzamanlı Analiz Sayısı",
            type: "number",
            description: "Aynı anda analiz edilecek coin sayısı.",
            tooltip: "Yüksek değer = daha hızlı tarama, ancak daha fazla kaynak kullanımı.",
            min: 1,
            max: 100,
            defaultValue: 50
        },
    ],
    blacklist: [
        {
            key: "BLACKLIST_CONFIDENCE_THRESHOLD",
            label: "Blacklist Güven Eşiği",
            type: "number",
            step: 0.05,
            description: "Bu puanın altındaki coinler blacklist'e alınır.",
            tooltip: "AI güven skoru bu değerin altına düşen coinler otomatik blacklist'e eklenir.",
            min: 0,
            max: 1,
            defaultValue: 0.50
        },
        {
            key: "BLACKLIST_COOLDOWN_MINUTES",
            label: "Soğuma Süresi",
            type: "number",
            unit: "dakika",
            description: "Blacklist'ten çıkış için bekleme süresi.",
            tooltip: "Blacklist'e alınan coin bu süre sonunda tekrar değerlendirilir.",
            min: 1,
            defaultValue: 1440
        },
        {
            key: "BLACKLIST_MAX_CONSECUTIVE_FAILS",
            label: "Maks. Ardışık Başarısızlık",
            type: "number",
            description: "Uzun soğuma süresini tetikleyen ardışık başarısızlık sayısı.",
            tooltip: "Bu sayıda ardışık başarısız işlem sonrası uzatılmış soğuma süresi uygulanır.",
            min: 1,
            defaultValue: 1
        },
        {
            key: "BLACKLIST_EXTENDED_COOLDOWN_MINUTES",
            label: "Uzatılmış Soğuma Süresi",
            type: "number",
            unit: "dakika",
            description: "Tekrarlayan başarısızlıklarda uygulanan uzun süre.",
            tooltip: "Ardışık başarısızlık limitine ulaşıldığında uygulanan ceza süresi.",
            min: 1,
            defaultValue: 4320
        },
    ]
};


// Tooltip Component
// Requirements: 10.1, 10.2, 10.3 - Add tooltips for each setting
const Tooltip = ({ content, children }: { content: string; children: React.ReactNode }) => {
    const [isVisible, setIsVisible] = useState(false);

    return (
        <div className="relative inline-flex items-center">
            <div
                onMouseEnter={() => setIsVisible(true)}
                onMouseLeave={() => setIsVisible(false)}
                className="cursor-help"
            >
                {children}
            </div>
            {isVisible && (
                <div className="absolute z-50 bottom-full left-1/2 -translate-x-1/2 mb-2 px-3 py-2 text-xs text-white bg-gray-800 rounded-lg shadow-lg max-w-xs whitespace-normal border border-gray-700">
                    {content}
                    <div className="absolute top-full left-1/2 -translate-x-1/2 -mt-1">
                        <div className="border-4 border-transparent border-t-gray-800"></div>
                    </div>
                </div>
            )}
        </div>
    );
};

// Validation helper
// Requirements: 10.5 - Show inline validation errors
const validateValue = (value: any, field: typeof SETTING_FIELDS["basic"][0]): { valid: boolean; error?: string } => {
    if (field.type === "number") {
        const numValue = parseFloat(value);
        if (isNaN(numValue)) {
            return { valid: false, error: "Geçerli bir sayı giriniz" };
        }
        if (field.min !== undefined && numValue < field.min) {
            return { valid: false, error: `Minimum değer: ${field.min}${field.unit ? ` ${field.unit}` : ''}` };
        }
        if (field.max !== undefined && numValue > field.max) {
            return { valid: false, error: `Maksimum değer: ${field.max}${field.unit ? ` ${field.unit}` : ''}` };
        }
    }
    return { valid: true };
};

// Toast notification component for confirmation messages
// Requirements: 10.4 - Show confirmation messages
const Toast = ({ message, type, onClose }: { message: string; type: "success" | "error"; onClose: () => void }) => {
    useEffect(() => {
        const timer = setTimeout(onClose, 3000);
        return () => clearTimeout(timer);
    }, [onClose]);

    return (
        <div className={`fixed bottom-4 right-4 z-50 flex items-center gap-2 px-4 py-3 rounded-lg shadow-lg animate-slide-up ${type === "success" ? "bg-trade-green/90 text-white" : "bg-trade-red/90 text-white"
            }`}>
            {type === "success" ? <CheckCircle size={18} /> : <AlertTriangle size={18} />}
            <span className="text-sm font-medium">{message}</span>
            <button onClick={onClose} className="ml-2 hover:opacity-70">
                <X size={16} />
            </button>
        </div>
    );
};


// Enhanced Setting Input Component with validation
// Requirements: 10.5 - Display min/max values and show inline validation errors
const SettingInput = ({ field, initialValue, onSave, onSaveSuccess, onSaveError }: {
    field: typeof SETTING_FIELDS["basic"][0];
    initialValue: any;
    onSave: (key: string, value: any) => Promise<void>;
    onSaveSuccess?: (key: string) => void;
    onSaveError?: (key: string, error: string) => void;
}) => {
    const [localValue, setLocalValue] = useState(initialValue);
    const [isDirty, setIsDirty] = useState(false);
    const [isSaving, setIsSaving] = useState(false);
    const [validationError, setValidationError] = useState<string | null>(null);

    useEffect(() => {
        if (!isDirty) {
            setLocalValue(initialValue ?? field.defaultValue ?? "");
        }
    }, [initialValue, isDirty, field.defaultValue]);

    const handleCommit = async () => {
        // Validate before saving
        const validation = validateValue(localValue, field);
        if (!validation.valid) {
            setValidationError(validation.error || "Geçersiz değer");
            onSaveError?.(field.key, validation.error || "Geçersiz değer");
            return;
        }
        setValidationError(null);

        const currentStr = JSON.stringify(localValue);
        const initialStr = JSON.stringify(initialValue);

        if (currentStr !== initialStr) {
            let valToSend = localValue;
            if (field.type === "list" && typeof localValue === "string") {
                valToSend = localValue.split(",").map((s: string) => s.trim()).filter((s: string) => s);
            } else if (field.type === "number") {
                valToSend = parseFloat(localValue);
            } else if (field.type === "boolean") {
                valToSend = localValue === true || localValue === "true";
            }

            setIsSaving(true);
            try {
                await onSave(field.key, valToSend);
                onSaveSuccess?.(field.key);
            } catch (error: any) {
                onSaveError?.(field.key, error.message || "Kaydetme hatası");
            } finally {
                setIsSaving(false);
            }
        }
        setIsDirty(false);
    };

    const handleChange = (val: any) => {
        setLocalValue(val);
        setIsDirty(true);
        // Clear validation error on change
        if (validationError) {
            const validation = validateValue(val, field);
            if (validation.valid) {
                setValidationError(null);
            }
        }
    };

    if (field.type === "boolean") {
        const isChecked = localValue === true || localValue === "true";
        return (
            <div className="flex items-center gap-3">
                <button
                    onClick={async () => {
                        const newVal = !isChecked;
                        handleChange(newVal);
                        setIsSaving(true);
                        try {
                            await onSave(field.key, newVal);
                            onSaveSuccess?.(field.key);
                        } catch (error: any) {
                            onSaveError?.(field.key, error.message || "Kaydetme hatası");
                        } finally {
                            setIsSaving(false);
                            setIsDirty(false);
                        }
                    }}
                    disabled={isSaving}
                    className={`relative w-12 h-6 rounded-full transition-colors ${isChecked ? "bg-binance-yellow" : "bg-gray-600"} ${isSaving ? "opacity-50" : ""}`}
                >
                    <div className={`absolute top-0.5 w-5 h-5 rounded-full bg-white transition-transform ${isChecked ? "translate-x-6" : "translate-x-0.5"}`} />
                </button>
                <span className={`text-sm ${isChecked ? "text-binance-yellow" : "text-gray-400"}`}>
                    {isSaving ? "Kaydediliyor..." : isChecked ? "Aktif" : "Pasif"}
                </span>
            </div>
        );
    }


    if (field.type === "list") {
        const displayVal = Array.isArray(localValue) ? localValue.join(", ") : localValue;
        return (
            <div className="space-y-2">
                <div className="flex gap-2">
                    <textarea
                        value={displayVal}
                        onChange={(e) => handleChange(e.target.value)}
                        placeholder="BTCUSDT, ETHUSDT, SOLUSDT..."
                        className="flex-1 bg-binance-black border border-gray-700 rounded-lg p-3 text-sm text-gray-200 focus:border-binance-yellow focus:ring-1 focus:ring-binance-yellow/30 outline-none min-h-[80px] font-mono resize-none"
                    />
                    <button
                        onClick={handleCommit}
                        disabled={!isDirty || isSaving}
                        className={`flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-bold transition-all shrink-0 h-fit ${isDirty && !isSaving
                            ? "bg-binance-yellow text-binance-black hover:bg-binance-yellow/90"
                            : "bg-gray-700 text-gray-400 cursor-not-allowed"
                            }`}
                    >
                        {isSaving ? <RefreshCw size={14} className="animate-spin" /> : <Save size={14} />}
                        {isSaving ? "Kaydediliyor" : isDirty ? "Kaydet" : "Güncelle"}
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className="space-y-1">
            <div className="flex items-center gap-2">
                <div className="relative flex-1">
                    <input
                        type="number"
                        step={field.step || 1}
                        min={field.min}
                        max={field.max}
                        value={localValue}
                        onChange={(e) => handleChange(e.target.value)}
                        onKeyDown={(e) => e.key === "Enter" && handleCommit()}
                        className={`w-full bg-binance-black border rounded-lg p-3 text-sm text-gray-200 focus:border-binance-yellow focus:ring-1 focus:ring-binance-yellow/30 outline-none h-11 font-mono pr-16 ${validationError ? "border-trade-red" : "border-gray-700"
                            }`}
                    />
                    {field.unit && (
                        <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-gray-500 font-medium">
                            {field.unit}
                        </span>
                    )}
                </div>
                <button
                    onClick={handleCommit}
                    disabled={!isDirty || isSaving}
                    className={`flex items-center gap-1.5 px-3 py-2.5 rounded-lg text-sm font-bold transition-all shrink-0 ${isDirty && !isSaving
                        ? "bg-binance-yellow text-binance-black hover:bg-binance-yellow/90"
                        : "bg-gray-700 text-gray-400 cursor-not-allowed"
                        }`}
                >
                    {isSaving ? <RefreshCw size={14} className="animate-spin" /> : <Save size={14} />}
                    {isSaving ? "..." : isDirty ? "Kaydet" : "Güncelle"}
                </button>
            </div>
            {/* Validation error display - Requirements: 10.5 */}
            {validationError && (
                <p className="text-xs text-trade-red flex items-center gap-1">
                    <AlertTriangle size={12} />
                    {validationError}
                </p>
            )}
            {/* Min/Max hint display - Requirements: 10.5 */}
            {field.type === "number" && (field.min !== undefined || field.max !== undefined) && !validationError && (
                <p className="text-[10px] text-gray-600">
                    {field.min !== undefined && field.max !== undefined
                        ? `Aralık: ${field.min} - ${field.max}${field.unit ? ` ${field.unit}` : ''}`
                        : field.min !== undefined
                            ? `Min: ${field.min}${field.unit ? ` ${field.unit}` : ''}`
                            : `Max: ${field.max}${field.unit ? ` ${field.unit}` : ''}`
                    }
                </p>
            )}
        </div>
    );
};


export default function BotSettingsPage() {
    const { token } = useAuth();
    const router = useRouter();
    const { botSettings, tradingMode, setBotSettings } = useStore();
    const { sendCommand, lastMessage } = useBackendWebSocket();

    const [activeTab, setActiveTab] = useState("basic");
    const settings = botSettings || {};
    const loading = !botSettings;

    const [saving, setSaving] = useState<string | null>(null);
    const [isModeLoading, setIsModeLoading] = useState(false);

    // Toast state for confirmation messages
    // Requirements: 10.4 - Show confirmation messages
    const [toast, setToast] = useState<{ message: string; type: "success" | "error" } | null>(null);

    // Handle SETTINGS_UPDATE events from WebSocket
    // Requirements: 10.4, 10.6 - Handle SETTINGS_UPDATE events
    useEffect(() => {
        if (lastMessage) {
            try {
                const data = JSON.parse(lastMessage.data);
                if (data.type === "SETTINGS_UPDATE" && data.data) {
                    // Update local settings state
                    const { key, value } = data.data;
                    setBotSettings({
                        ...settings,
                        [key]: { value, updated_at: new Date().toISOString() }
                    });
                }
            } catch (e) {
                // Ignore parse errors
            }
        }
    }, [lastMessage, settings, setBotSettings]);

    const handleToggleTradingMode = async () => {
        const newMode = tradingMode === "PAPER" ? "LIVE" : "PAPER";

        if (newMode === "LIVE") {
            if (!confirm("⚠️ UYARI!\n\nGerçek Para moduna geçmek üzeresiniz.\nBu moddaki tüm işlemler gerçek fonlarınızı kullanır.\n\nDevam etmek istiyor musunuz?")) {
                return;
            }
        }

        setIsModeLoading(true);
        try {
            await sendCommand("SET_TRADING_MODE", { mode: newMode });
            setToast({ message: `${newMode === "PAPER" ? "Simülasyon" : "Gerçek Para"} moduna geçildi`, type: "success" });
        } catch (e: any) {
            console.error("Failed to update trading mode:", e);
            setToast({ message: "Mod değiştirilemedi: " + e.message, type: "error" });
        } finally {
            setIsModeLoading(false);
        }
    };

    // Enhanced save handler with confirmation
    // Requirements: 10.4, 10.6 - Settings persistence via WebSocket
    const handleSave = async (key: string, value: any): Promise<void> => {
        setSaving(key);
        try {
            await sendCommand("UPDATE_SETTINGS", { key, value });
            // Optimistic update
            setBotSettings({
                ...settings,
                [key]: { value, updated_at: new Date().toISOString() }
            });
        } finally {
            setTimeout(() => setSaving(null), 300);
        }
    };

    const handleSaveSuccess = (key: string) => {
        const field = Object.values(SETTING_FIELDS).flat().find(f => f.key === key);
        setToast({ message: `${field?.label || key} başarıyla kaydedildi`, type: "success" });
    };

    const handleSaveError = (key: string, error: string) => {
        setToast({ message: `Hata: ${error}`, type: "error" });
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center h-screen bg-binance-black">
                <div className="flex flex-col items-center gap-4">
                    <RefreshCw className="animate-spin text-binance-yellow" size={40} />
                    <p className="text-gray-400">Ayarlar yükleniyor...</p>
                </div>
            </div>
        );
    }

    const currentCategory = CATEGORIES.find(c => c.id === activeTab);


    return (
        <div className="flex h-screen bg-binance-black text-white overflow-hidden">
            {/* Toast notification */}
            {toast && (
                <Toast
                    message={toast.message}
                    type={toast.type}
                    onClose={() => setToast(null)}
                />
            )}

            {/* Sidebar */}
            <div className="w-72 border-r border-gray-800 bg-gradient-to-b from-binance-black to-gray-900/50 flex flex-col">
                <div className="p-6 border-b border-gray-800">
                    {/* Back Button */}
                    <button
                        onClick={() => router.push("/dashboard")}
                        className="flex items-center gap-2 text-gray-400 hover:text-white transition-colors mb-4 text-sm"
                    >
                        <ArrowLeft size={16} />
                        <span>Dashboard'a Dön</span>
                    </button>

                    <div className="flex items-center gap-3 mb-2">
                        <div className="w-10 h-10 rounded-xl bg-binance-yellow/20 flex items-center justify-center">
                            <Bot size={24} className="text-binance-yellow" />
                        </div>
                        <div>
                            <h2 className="text-lg font-bold text-white">Bot Ayarları</h2>
                            <p className="text-xs text-gray-500">Gelişmiş Konfigürasyon</p>
                        </div>
                    </div>
                </div>
                <div className="flex-1 overflow-y-auto py-2">
                    {CATEGORIES.map(cat => (
                        <button
                            key={cat.id}
                            onClick={() => setActiveTab(cat.id)}
                            className={`w-full text-left px-4 py-3 flex items-center gap-3 transition-all relative mx-2 rounded-lg my-0.5
                                ${activeTab === cat.id
                                    ? "bg-binance-yellow/10 text-binance-yellow"
                                    : "text-gray-400 hover:bg-gray-800/50 hover:text-gray-200"
                                }`}
                            style={{ width: "calc(100% - 16px)" }}
                        >
                            <cat.icon size={18} />
                            <div className="flex-1 min-w-0">
                                <span className="font-medium text-sm block">{cat.label}</span>
                                <span className="text-[10px] text-gray-500 truncate block">{cat.description.split(' - ')[0]}</span>
                            </div>
                            {activeTab === cat.id && (
                                <div className="absolute left-0 top-1 bottom-1 w-1 bg-binance-yellow rounded-r" />
                            )}
                        </button>
                    ))}
                </div>
                <div className="p-4 border-t border-gray-800">
                    <p className="text-[10px] text-gray-600 text-center">
                        Değişiklikler otomatik kaydedilir ve<br />bir sonraki döngüde aktif olur.
                    </p>
                </div>
            </div>


            {/* Main Content */}
            <div className="flex-1 overflow-y-auto">
                <div className="flex gap-6 p-8 max-w-7xl mx-auto">
                    {/* Settings Form */}
                    <div className="flex-1 min-w-0">
                        <header className="mb-8">
                            <div className="flex items-center gap-4 mb-2">
                                {currentCategory && <currentCategory.icon size={28} className="text-binance-yellow" />}
                                <h1 className="text-2xl font-bold text-white">
                                    {currentCategory?.label}
                                </h1>
                            </div>
                            <p className="text-gray-400 text-sm ml-11">
                                {currentCategory?.description}
                            </p>
                        </header>

                        {/* Trading Mode Toggle */}
                        <div className={`p-5 rounded-xl border transition-all duration-300 mb-6 ${tradingMode === "PAPER"
                            ? "bg-gradient-to-r from-blue-900/40 to-cyan-900/40 border-blue-500/40"
                            : "bg-gradient-to-r from-red-900/50 to-orange-900/50 border-red-500/50 shadow-[0_0_20px_rgba(239,68,68,0.2)]"
                            }`}>
                            <div className="flex items-center justify-between">
                                <div className="flex items-center gap-4">
                                    <div className={`w-12 h-12 rounded-full flex items-center justify-center ${tradingMode === "PAPER"
                                        ? "bg-blue-500/20"
                                        : "bg-red-500/20 animate-pulse"
                                        }`}>
                                        {tradingMode === "PAPER" ? (
                                            <Shield size={24} className="text-blue-400" />
                                        ) : (
                                            <DollarSign size={24} className="text-red-400" />
                                        )}
                                    </div>
                                    <div>
                                        <div className={`font-bold text-lg ${tradingMode === "PAPER" ? "text-blue-200" : "text-red-200"}`}>
                                            {tradingMode === "PAPER" ? "Simülasyon Modu" : "Gerçek Para Modu"}
                                        </div>
                                        <div className="text-sm text-gray-400">
                                            {tradingMode === "PAPER"
                                                ? "Sanal para ile güvenli test ortamı"
                                                : "⚠️ Gerçek fonlarınız kullanılıyor!"}
                                        </div>
                                    </div>
                                </div>

                                {/* Toggle Button */}
                                <button
                                    onClick={handleToggleTradingMode}
                                    disabled={isModeLoading}
                                    className={`relative w-20 h-10 rounded-full transition-all duration-300 ${tradingMode === "PAPER"
                                        ? "bg-blue-600 hover:bg-blue-500"
                                        : "bg-red-600 hover:bg-red-500"
                                        } ${isModeLoading ? "opacity-50 cursor-not-allowed" : ""}`}
                                >
                                    <div className={`absolute top-1 w-8 h-8 rounded-full bg-white shadow-lg transition-all duration-300 flex items-center justify-center ${tradingMode === "PAPER" ? "left-1" : "left-11"
                                        }`}>
                                        {isModeLoading ? (
                                            <RefreshCw size={16} className="text-gray-600 animate-spin" />
                                        ) : tradingMode === "PAPER" ? (
                                            <Shield size={14} className="text-blue-600" />
                                        ) : (
                                            <DollarSign size={14} className="text-red-600" />
                                        )}
                                    </div>
                                </button>
                            </div>
                        </div>


                        <div className="grid grid-cols-1 gap-4">
                            {SETTING_FIELDS[activeTab]?.map((field) => (
                                <div
                                    key={field.key}
                                    className="bg-gray-900/40 border border-gray-800 rounded-xl p-5 hover:border-gray-700 hover:bg-gray-900/60 transition-all"
                                >
                                    <div className="flex justify-between items-start gap-4 mb-3">
                                        <div className="flex-1">
                                            <div className="flex items-center gap-2 mb-1">
                                                <label className="text-sm font-semibold text-gray-200">
                                                    {field.label}
                                                </label>
                                                {field.unit && (
                                                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-gray-700 text-gray-400">
                                                        {field.unit}
                                                    </span>
                                                )}
                                                {/* Tooltip - Requirements: 10.1, 10.2, 10.3 */}
                                                {field.tooltip && (
                                                    <Tooltip content={field.tooltip}>
                                                        <HelpCircle size={14} className="text-gray-500 hover:text-binance-yellow transition-colors" />
                                                    </Tooltip>
                                                )}
                                            </div>
                                            <code className="text-[10px] text-gray-600 font-mono">
                                                {field.key}
                                            </code>
                                        </div>
                                        <div className="text-right shrink-0">
                                            {saving === field.key ? (
                                                <span className="flex items-center gap-1.5 text-xs text-binance-yellow">
                                                    <RefreshCw size={12} className="animate-spin" />
                                                    Kaydediliyor
                                                </span>
                                            ) : (
                                                <span className="flex items-center gap-1.5 text-xs text-trade-green">
                                                    <CheckCircle size={12} />
                                                    Güncel
                                                </span>
                                            )}
                                        </div>
                                    </div>

                                    <SettingInput
                                        field={field}
                                        initialValue={settings[field.key]?.value ?? field.defaultValue ?? ""}
                                        onSave={handleSave}
                                        onSaveSuccess={handleSaveSuccess}
                                        onSaveError={handleSaveError}
                                    />

                                    {field.description && (
                                        <p className="mt-2 text-xs text-gray-500">
                                            {field.description}
                                        </p>
                                    )}
                                </div>
                            ))}
                        </div>
                    </div>


                    {/* Live Preview Panel - Enhanced */}
                    <div className="w-96 shrink-0 sticky top-8 h-fit space-y-4">
                        {/* Main Bot Info Card */}
                        <div className="bg-gradient-to-br from-purple-500/10 via-blue-500/10 to-cyan-500/10 border border-purple-500/30 rounded-xl p-5 backdrop-blur-sm">
                            <div className="flex items-center gap-3 mb-4">
                                <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-purple-500/30 to-blue-500/30 flex items-center justify-center border border-purple-500/20">
                                    <Bot size={24} className="text-purple-400" />
                                </div>
                                <div>
                                    <div className="font-bold text-white">Lifecycle Scalping AI</div>
                                    <div className="text-xs text-gray-400">Hızlı kâr, sıkı risk yönetimi</div>
                                </div>
                                <div className="ml-auto">
                                    <div className="w-2 h-2 rounded-full bg-trade-green animate-pulse"></div>
                                </div>
                            </div>

                            {/* Core Values Grid */}
                            <div className="grid grid-cols-2 gap-3 mb-4">
                                <div className="bg-binance-black/50 rounded-lg p-3 border border-gray-800">
                                    <div className="text-[10px] text-gray-500 mb-1">TAKE PROFIT</div>
                                    <div className="text-lg font-bold text-trade-green">%{settings?.DEFAULT_TP_MULTIPLIER?.value || 0.5}</div>
                                </div>
                                <div className="bg-binance-black/50 rounded-lg p-3 border border-gray-800">
                                    <div className="text-[10px] text-gray-500 mb-1">STOP LOSS</div>
                                    <div className="text-lg font-bold text-trade-red">%{settings?.DEFAULT_SL_MULTIPLIER?.value || 30}</div>
                                </div>
                                <div className="bg-binance-black/50 rounded-lg p-3 border border-gray-800">
                                    <div className="text-[10px] text-gray-500 mb-1">GÜven Eşiği</div>
                                    <div className="text-lg font-bold text-binance-yellow">%{((settings?.MIN_TRADE_CONFIDENCE?.value || 0.70) * 100).toFixed(0)}</div>
                                </div>
                                <div className="bg-binance-black/50 rounded-lg p-3 border border-gray-800">
                                    <div className="text-[10px] text-gray-500 mb-1">BACKTEST</div>
                                    <div className="text-lg font-bold text-purple-400">{settings?.BACKTEST_DAYS?.value || 90}g</div>
                                </div>
                            </div>

                            {/* Detailed Settings */}
                            <div className="space-y-2 text-xs">
                                <div className="flex items-center justify-between py-1.5 border-b border-gray-800">
                                    <span className="text-gray-400">1M Volatilite Eşiği</span>
                                    <span className="text-white font-bold">%{((settings?.VOL_1M_THRESHOLD?.value || 0.05) * 100).toFixed(0)}+</span>
                                </div>
                                <div className="flex items-center justify-between py-1.5 border-b border-gray-800">
                                    <span className="text-gray-400">3H Volatilite Eşiği</span>
                                    <span className="text-white font-bold">%{settings?.VOL_3H_THRESHOLD?.value || 0.15}+</span>
                                </div>
                                <div className="flex items-center justify-between py-1.5 border-b border-gray-800">
                                    <span className="text-gray-400">RSI Aralığı</span>
                                    <span className="text-white font-bold">{settings?.RSI_BUY_MIN?.value || 15} - {settings?.RSI_BUY_MAX?.value || 85}</span>
                                </div>
                                <div className="flex items-center justify-between py-1.5">
                                    <span className="text-gray-400">Döngü Hızı</span>
                                    <span className="text-white font-bold">{settings?.SCHEDULER_HEDGE_FUND_INTERVAL?.value || 60}sn</span>
                                </div>
                            </div>
                        </div>


                        {/* Filters Card */}
                        <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-4">
                            <div className="text-xs font-bold text-gray-400 mb-3 flex items-center gap-2">
                                <Filter size={12} />
                                AKTİF FİLTRELER
                            </div>
                            <div className="grid grid-cols-2 gap-2">
                                <div className={`flex items-center gap-2 p-2 rounded-lg ${settings?.ENABLE_BACKTEST_FILTER?.value !== false ? 'bg-trade-green/10 border border-trade-green/30' : 'bg-gray-800/50 border border-gray-700'}`}>
                                    <div className={`w-2 h-2 rounded-full ${settings?.ENABLE_BACKTEST_FILTER?.value !== false ? 'bg-trade-green' : 'bg-gray-600'}`}></div>
                                    <span className={`text-xs ${settings?.ENABLE_BACKTEST_FILTER?.value !== false ? 'text-trade-green' : 'text-gray-500'}`}>Backtest</span>
                                </div>
                                <div className={`flex items-center gap-2 p-2 rounded-lg ${settings?.ENABLE_NEWS_FILTER?.value !== false ? 'bg-cyan-500/10 border border-cyan-500/30' : 'bg-gray-800/50 border border-gray-700'}`}>
                                    <div className={`w-2 h-2 rounded-full ${settings?.ENABLE_NEWS_FILTER?.value !== false ? 'bg-cyan-500' : 'bg-gray-600'}`}></div>
                                    <span className={`text-xs ${settings?.ENABLE_NEWS_FILTER?.value !== false ? 'text-cyan-400' : 'text-gray-500'}`}>AI Haber</span>
                                </div>
                                <div className={`flex items-center gap-2 p-2 rounded-lg ${settings?.ENABLE_CALENDAR_FILTER?.value !== false ? 'bg-orange-500/10 border border-orange-500/30' : 'bg-gray-800/50 border border-gray-700'}`}>
                                    <div className={`w-2 h-2 rounded-full ${settings?.ENABLE_CALENDAR_FILTER?.value !== false ? 'bg-orange-500' : 'bg-gray-600'}`}></div>
                                    <span className={`text-xs ${settings?.ENABLE_CALENDAR_FILTER?.value !== false ? 'text-orange-400' : 'text-gray-500'}`}>Takvim</span>
                                </div>
                                <div className={`flex items-center gap-2 p-2 rounded-lg ${settings?.ENABLE_TREND_FILTER?.value !== false ? 'bg-pink-500/10 border border-pink-500/30' : 'bg-gray-800/50 border border-gray-700'}`}>
                                    <div className={`w-2 h-2 rounded-full ${settings?.ENABLE_TREND_FILTER?.value !== false ? 'bg-pink-500' : 'bg-gray-600'}`}></div>
                                    <span className={`text-xs ${settings?.ENABLE_TREND_FILTER?.value !== false ? 'text-pink-400' : 'text-gray-500'}`}>Trend</span>
                                </div>
                            </div>
                        </div>

                        {/* Blacklist Card */}
                        <div className="bg-red-500/5 border border-red-500/20 rounded-xl p-4">
                            <div className="text-xs font-bold text-red-400 mb-3 flex items-center gap-2">
                                <AlertTriangle size={12} />
                                BLACKLIST KURALLARI
                            </div>
                            <div className="space-y-2 text-xs">
                                <div className="flex items-center justify-between">
                                    <span className="text-gray-400">Güven Eşiği</span>
                                    <span className="text-red-400 font-bold">%{((settings?.BLACKLIST_CONFIDENCE_THRESHOLD?.value || 0.50) * 100).toFixed(0)} altı</span>
                                </div>
                                <div className="flex items-center justify-between">
                                    <span className="text-gray-400">Soğuma Süresi</span>
                                    <span className="text-red-400 font-bold">{Math.round((settings?.BLACKLIST_COOLDOWN_MINUTES?.value || 1440) / 60)} saat</span>
                                </div>
                                <div className="flex items-center justify-between">
                                    <span className="text-gray-400">Maks. Ardışık Hata</span>
                                    <span className="text-red-400 font-bold">{settings?.BLACKLIST_MAX_CONSECUTIVE_FAILS?.value || 1}</span>
                                </div>
                            </div>
                        </div>


                        {/* Strategy Card */}
                        <div className="bg-blue-500/5 border border-blue-500/20 rounded-xl p-4">
                            <div className="text-xs font-bold text-blue-400 mb-3 flex items-center gap-2">
                                <TrendingUp size={12} />
                                PİYASA STRATEJİLERİ
                            </div>
                            <div className="space-y-2 text-xs">
                                <div className="flex items-center justify-between">
                                    <span className="text-gray-400">📈 Trend</span>
                                    <span className="text-white">TP: <span className="text-trade-green">%{settings?.TREND_TP_MULTIPLIER?.value || 0.5}</span> | SL: <span className="text-trade-red">%{settings?.TREND_SL_MULTIPLIER?.value || 30}</span></span>
                                </div>
                                <div className="flex items-center justify-between">
                                    <span className="text-gray-400">⚡ Volatilite</span>
                                    <span className="text-white">TP: <span className="text-trade-green">%{settings?.VOLATILITY_TP_MULTIPLIER?.value || 0.5}</span> | SL: <span className="text-trade-red">%{settings?.VOLATILITY_SL_MULTIPLIER?.value || 30}</span></span>
                                </div>
                                <div className="flex items-center justify-between">
                                    <span className="text-gray-400">↔️ Yatay</span>
                                    <span className="text-white">TP: <span className="text-trade-green">%{settings?.RANGING_TP_MULTIPLIER?.value || 0.5}</span> | SL: <span className="text-trade-red">%{settings?.RANGING_SL_MULTIPLIER?.value || 30}</span></span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
