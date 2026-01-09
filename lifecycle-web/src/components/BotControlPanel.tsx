"use client";

import { useState, useEffect } from "react";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { useStore } from "@/store/useStore";
import { TRADING } from "@/lib/constants";
import {
    Bot, Settings, Play, Square, Save, RefreshCw,
    Zap, Shield, AlertTriangle, ChevronRight, Sliders,
    TrendingUp, BarChart2, DollarSign
} from "lucide-react";
import { toNumber } from "../utils/decimal";

export default function BotControlPanel() {
    const { sendCommand, connected } = useBackendWebSocket();
    const {
        botRunning, setBotRunning, botSettings, setBotSettings,
        marketType, setMarketType, balance
    } = useStore();

    const [loading, setLoading] = useState(false);
    const [saveLoading, setSaveLoading] = useState(false);
    const [localSettings, setLocalSettings] = useState<any>({});

    useEffect(() => {
        if (botSettings) {
            setLocalSettings(botSettings);
        }
    }, [botSettings]);

    const handleStartStop = async () => {
        setLoading(true);
        try {
            if (botRunning) {
                await sendCommand("STOP_BOT", {});
                setBotRunning(false);
            } else {
                await sendCommand("START_BOT", { market_type: marketType });
                setBotRunning(true);
            }
        } catch (error) {
            // console.error("Bot action failed:", error);

            alert("Bot işlemi başarısız: " + (error as any).message);
        } finally {
            setLoading(false);
        }
    };

    const handleSaveSettings = async () => {
        setSaveLoading(true);
        try {
            await sendCommand("UPDATE_SETTINGS", { settings: localSettings });
            setBotSettings(localSettings);
            alert("✅ Ayarlar başarıyla kaydedildi!");
        } catch (error) {
            // console.error("Save failed:", error);

            alert("Kaydetme failed: " + (error as any).message);
        } finally {
            setSaveLoading(false);
        }
    };

    const handleChange = (key: string, value: any) => {
        setLocalSettings((prev: any) => ({ ...prev, [key]: value }));
    };


    return (
        <div className="bg-[#181A20] border border-white/5 rounded-[2.5rem] p-8 shadow-2xl relative overflow-hidden group">
            {/* Background Glow */}
            <div className={`absolute -top-24 -right-24 w-64 h-64 blur-[100px] transition-colors duration-1000 bg-trade-green/10`} />

            {/* Header */}
            <div className="flex justify-between items-start mb-10 relative z-10">
                <div className="flex items-center gap-4">
                    <div className="w-14 h-14 rounded-2xl flex items-center justify-center border transition-all bg-trade-green/10 border-trade-green/30 text-trade-green animate-pulse">
                        <Bot size={28} />
                    </div>
                    <div>
                        <h2 className="text-2xl font-black uppercase tracking-tight italic text-binance-yellow">Sovereign Mind</h2>
                        <div className="flex items-center gap-2 mt-1">
                            <div className="w-2 h-2 rounded-full bg-trade-green animate-pulse" />
                            <span className="text-[10px] text-gray-500 font-bold uppercase tracking-widest">
                                OTONOM - BACKEND YÖNETİMİNDE
                            </span>
                        </div>
                    </div>
                </div>

                <div className="flex gap-3">
                    <div className="px-4 py-2 bg-trade-green/10 border border-trade-green/20 rounded-full flex items-center gap-2 shadow-inner">
                        <Shield className="text-trade-green" size={14} />
                        <span className="text-[10px] font-black text-trade-green uppercase tracking-tighter">Full Autonomy</span>
                    </div>
                </div>
            </div>

            {/* Main Action - Purely Informational or Auto-Sync */}
            <div className="grid grid-cols-1 gap-4 mb-10 relative z-10">
                <div className="p-6 rounded-[2rem] bg-white/5 border border-white/10 flex flex-col gap-3">
                    <p className="text-xs text-gray-400 leading-relaxed italic">
                        "Portföy ulaşılamaz denilen rakamlar için backend tarafında 7/24 otonom çalışmaktadır. Siz sadece izleyin."
                    </p>
                    <div className="flex items-center gap-2 mt-2">
                        <div className="px-3 py-1 bg-binance-yellow/10 text-binance-yellow border border-binance-yellow/20 rounded-lg text-[10px] font-bold">
                            SOVEREIGN V3.0
                        </div>
                        <div className="px-3 py-1 bg-white/5 text-gray-400 border border-white/10 rounded-lg text-[10px] font-bold uppercase">
                            LIVE ONLY
                        </div>
                    </div>
                </div>
            </div>

            {/* Config Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-8 relative z-10">
                {/* Symbol & Pair */}
                <div className="space-y-4">
                    <label className="text-[10px] text-gray-500 font-black uppercase tracking-widest flex items-center gap-2">
                        <Zap size={12} className="text-binance-yellow" /> İŞLEM ÇİFTİ & STRATEJİ
                    </label>
                    <div className="grid grid-cols-2 gap-4">
                        <div className="bg-black/20 border border-white/5 rounded-2xl p-4 focus-within:border-binance-yellow/30 transition-all">
                            <span className="text-[8px] text-gray-600 font-black block mb-1">SEMBOL</span>
                            <input
                                type="text"
                                value={localSettings.DEFAULT_TRADING_PAIRS?.[0] || 'BTCUSDT'}
                                onChange={(e) => handleChange('DEFAULT_TRADING_PAIRS', [e.target.value.toUpperCase()])}
                                className="bg-transparent text-white font-bold w-full outline-none"
                            />
                        </div>
                        <div className="bg-black/20 border border-white/5 rounded-2xl p-4">
                            <span className="text-[8px] text-gray-600 font-black block mb-1">KALDIRAÇ</span>
                            <div className="flex items-center gap-2">
                                <input
                                    type="number"
                                    value={localSettings.DEFAULT_LEVERAGE || 125}
                                    onChange={(e) => handleChange('DEFAULT_LEVERAGE', parseInt(e.target.value))}
                                    className="bg-transparent text-white font-bold w-20 outline-none"
                                />
                                <span className="text-xs text-binance-yellow font-black">x</span>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Risk Parameters */}
                <div className="space-y-4">
                    <label className="text-[10px] text-gray-500 font-black uppercase tracking-widest flex items-center gap-2">
                        <Shield size={12} className="text-trade-green" /> RİSK VE PARA YÖNETİMİ
                    </label>
                    <div className="grid grid-cols-2 gap-4">
                        <div className="bg-black/20 border border-white/5 rounded-2xl p-4">
                            <span className="text-[8px] text-gray-600 font-black block mb-1">GÜVEN EŞİĞİ</span>
                            <div className="flex items-center justify-between">
                                <input
                                    type="number"
                                    step="0.01"
                                    value={localSettings.MIN_TRADE_CONFIDENCE || TRADING.FUTURES_MIN_CONFIDENCE}
                                    onChange={(e) => handleChange('MIN_TRADE_CONFIDENCE', toNumber(e.target.value))}
                                    className="bg-transparent text-white font-bold w-full outline-none"
                                />
                                <span className="text-xs text-gray-600">%</span>
                            </div>
                        </div>
                        <div className="bg-black/20 border border-white/5 rounded-2xl p-4">
                            <span className="text-[8px] text-gray-600 font-black block mb-1">STOP LOSS (ATR)</span>
                            <div className="flex items-center justify-between">
                                <input
                                    type="number"
                                    step="0.1"
                                    value={localSettings.DEFAULT_SL_MULTIPLIER || 2.0}
                                    onChange={(e) => handleChange('DEFAULT_SL_MULTIPLIER', toNumber(e.target.value))}
                                    className="bg-transparent text-white font-bold w-full outline-none"
                                />
                                <span className="text-xs text-gray-600">x</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Advanced Toggle */}
            <div className="mt-10 pt-8 border-t border-white/5">
                <div className="flex flex-wrap gap-4">
                    <div className="flex items-center gap-4 bg-white/5 px-6 py-4 rounded-2xl border border-white/5">
                        <div className="flex flex-col">
                            <span className="text-[8px] text-gray-500 font-black uppercase">Aktif Bakiye</span>
                            <span className="text-sm font-black text-white">${balance?.toLocaleString()}</span>
                        </div>
                        <div className="w-px h-8 bg-white/10" />
                        <div className="flex flex-col">
                            <span className="text-[8px] text-gray-500 font-black uppercase">Mod</span>
                            <span className={`text-sm font-black text-binance-yellow`}>
                                GERÇEK HESAP
                            </span>
                        </div>
                    </div>

                    <div className="flex-1" />

                    <div className="flex gap-2">
                        {['SPOT', 'FUTURES'].map(m => (
                            <button
                                key={m}
                                onClick={() => setMarketType(m as any)}
                                className={`px-6 py-4 rounded-2xl text-[10px] font-black uppercase tracking-widest transition-all ${marketType === m
                                    ? 'bg-white/10 text-white border border-white/20'
                                    : 'text-gray-600 hover:text-gray-400'
                                    }`}
                            >
                                {m}
                            </button>
                        ))}
                    </div>
                </div>
            </div>

            {/* Sovereign Warning - Live Only */}
            <div className="mt-8 bg-trade-red/10 border border-trade-red/20 rounded-2xl p-6 flex items-center gap-6">
                <div className="w-12 h-12 bg-trade-red/20 rounded-xl flex items-center justify-center text-trade-red shrink-0">
                    <AlertTriangle size={24} />
                </div>
                <div className="space-y-1">
                    <h4 className="text-sm font-black text-white uppercase tracking-tight">Kritik Uyarı: Gerçek İşlem Modu</h4>
                    <p className="text-xs text-red-500/80 leading-relaxed font-medium">
                        Bot şu an gerçek bakiyenizle işlem yapmaya hazır. Tüm algoritmik kararlar anında borsaya iletilecektir.
                        Lütfen risk parametrelerini (SL/TP) doğruladığınızdan emin olun.
                    </p>
                </div>
            </div>
        </div>
    );
}
