"use client";
import { useState, useEffect } from 'react';
import { Sliders, Brain, ShieldAlert, Clock, Save, RefreshCcw, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';

import { useAuth } from '@/providers/AuthProvider';
import { toNumber } from "../../../utils/decimal";

interface Setting {
    value: any;
    description: string;
}

export default function BotSettingsPage() {
    const { token } = useAuth();
    const [activeTab, setActiveTab] = useState('strategy');
    const [settings, setSettings] = useState<Record<string, Setting>>({});
    const [isLoading, setIsLoading] = useState(true);
    const [isSaving, setIsSaving] = useState(false);
    const [message, setMessage] = useState<{ text: string, type: 'success' | 'error' } | null>(null);

    const tabs = [
        { id: 'strategy', label: 'Strateji Skorları', icon: Brain },
        { id: 'risk', label: 'Risk & Limitler', icon: ShieldAlert },
        { id: 'general', label: 'Sistem Ayarları', icon: Sliders },
        { id: 'timing', label: 'Zamanlama', icon: Clock },
    ];

    const fetchSettings = async () => {
        if (!token) return;
        setIsLoading(true);
        try {
            const res = await fetch('/api/settings', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setSettings(data);
            }
        } catch (error) {
            setMessage({ text: "Ayarlar yüklenemedi.", type: 'error' });
        } finally {
            setIsLoading(false);
        }
    };

    useEffect(() => {
        if (token) fetchSettings();
    }, [token]);

    const handleUpdateSetting = async (key: string, value: any) => {
        if (!token) return;
        setIsSaving(true);
        try {
            const res = await fetch(`/api/settings/${key}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({ value })
            });
            if (res.ok) {
                setSettings(prev => ({
                    ...prev,
                    [key]: { ...prev[key], value }
                }));
                setMessage({ text: `${key} başarıyla güncellendi.`, type: 'success' });
                setTimeout(() => setMessage(null), 3000);
            } else {
                setMessage({ text: "Güncelleme başarısız.", type: 'error' });
            }
        } catch (error) {
            setMessage({ text: "Sunucu hatası.", type: 'error' });
        } finally {
            setIsSaving(false);
        }
    };

    const SettingInput = ({ label, sdkKey, type = "number", step = "0.01" }: { label: string, sdkKey: string, type?: string, step?: string }) => {
        const item = settings[sdkKey];
        // Use nullish coalescing to handle undefined/null but allow 0
        const [localValue, setLocalValue] = useState(item?.value ?? "");

        useEffect(() => {
            if (item) setLocalValue(item.value);
        }, [item]);

        return (
            <div className="p-4 bg-white/5 border border-white/5 rounded-xl flex items-center justify-between gap-4 group hover:border-white/10 transition-all">
                <div className="flex-1">
                    <label className="text-[10px] font-black text-gray-500 uppercase tracking-widest block mb-1">{label}</label>
                    <div className="text-[11px] text-gray-400 font-mono italic">{item?.description || sdkKey}</div>
                </div>
                <div className="flex items-center gap-2">
                    <input
                        type={type}
                        step={step}
                        value={localValue}
                        onChange={(e) => setLocalValue(e.target.value)}
                        className="w-24 bg-black/40 border border-white/10 rounded-lg px-3 py-2 text-sm text-binance-yellow font-mono text-right focus:border-binance-yellow outline-none transition-all"
                    />
                    <button
                        onClick={() => handleUpdateSetting(sdkKey, type === "number" ? toNumber(localValue) : localValue)}
                        disabled={isSaving || localValue === item?.value}
                        className="p-2 bg-binance-yellow/10 hover:bg-binance-yellow text-binance-yellow hover:text-black rounded-lg transition-all disabled:opacity-0"
                    >
                        <Save size={16} />
                    </button>
                </div>
            </div>
        );
    };

    return (
        <div className="p-6 max-w-5xl mx-auto space-y-6">
            <header className="flex justify-between items-end">
                <div>
                    <h1 className="text-2xl font-black text-white uppercase tracking-tight">Bot Ayarları</h1>
                    <p className="text-gray-400 text-sm">Sovereign OS trading parametrelerini anlık olarak yönetin.</p>
                </div>
                <div className="flex gap-2">
                    {message && (
                        <div className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold animate-in fade-in slide-in-from-right-4 ${message.type === 'success' ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}`}>
                            {message.type === 'success' ? <CheckCircle2 size={14} /> : <AlertCircle size={14} />}
                            {message.text}
                        </div>
                    )}
                    <button
                        onClick={fetchSettings}
                        className="p-2.5 bg-white/5 hover:bg-white/10 text-gray-400 hover:text-white rounded-xl transition-all border border-white/5"
                    >
                        <RefreshCcw size={18} className={isLoading ? "animate-spin" : ""} />
                    </button>
                </div>
            </header>

            {/* Tabs Navigation */}
            <div className="border-b border-white/10 flex space-x-6 overflow-x-auto scroller-hidden">
                {tabs.map((tab, idx) => (
                    <button key={tab.id}
                        onClick={() => setActiveTab(tab.id)}
                        className={`flex items-center gap-2 pb-3 px-1 text-sm font-bold uppercase tracking-wider transition-all border-b-2 whitespace-nowrap ${activeTab === tab.id
                            ? 'border-binance-yellow text-binance-yellow'
                            : 'border-transparent text-gray-500 hover:text-white'
                            }`}
                    >
                        <tab.icon size={16} />
                        {tab.label}
                    </button>
                ))}
            </div>

            {/* Content Area */}
            <div className="bg-[#1e2329] border border-white/5 rounded-2xl p-8 min-h-[500px] animate-in fade-in duration-300">
                {isLoading ? (
                    <div className="flex flex-col items-center justify-center h-64 text-gray-500 gap-4">
                        <Loader2 size={48} className="animate-spin opacity-20" />
                        <p className="font-bold uppercase tracking-widest text-xs">Ayarlar Yükleniyor...</p>
                    </div>
                ) : (
                    <div className="space-y-8">
                        {activeTab === 'strategy' && (
                            <div className="grid gap-4 max-w-2xl">
                                <h3 className="text-sm font-black text-white uppercase tracking-widest mb-2 flex items-center gap-2">
                                    <Brain size={18} className="text-binance-yellow" /> Karar Alma Eşikleri
                                </h3>
                                <SettingInput label="Minimum Trade Confidence" sdkKey="MIN_TRADE_CONFIDENCE" />
                                <SettingInput label="Minimum Trend Score" sdkKey="MIN_TREND_SCORE" />
                                <SettingInput label="Minimum Signal Score" sdkKey="MIN_SIGNAL_SCORE" />
                                <SettingInput label="Minimum AI Overall Score" sdkKey="MIN_AI_SCORE" />
                            </div>
                        )}

                        {activeTab === 'risk' && (
                            <div className="grid gap-4 max-w-2xl">
                                <h3 className="text-sm font-black text-white uppercase tracking-widest mb-2 flex items-center gap-2">
                                    <ShieldAlert size={18} className="text-red-400" /> Güvenlik & Risk Filtreleri
                                </h3>
                                <SettingInput label="Volatilitie Eşiği (1m)" sdkKey="VOL_1M_THRESHOLD" />
                                <SettingInput label="Blacklist Güven Eşiği" sdkKey="BLACKLIST_CONFIDENCE_THRESHOLD" />
                                <div className="p-4 bg-red-500/5 border border-red-500/10 rounded-xl">
                                    <p className="text-[10px] text-red-400 leading-relaxed italic">
                                        * Bu ayarlar anlık olarak Rust çekirdeğine iletilir ve yeni işlemlerde geçerli olur. Mevcut açık pozisyonları etkilemez.
                                    </p>
                                </div>
                            </div>
                        )}

                        {activeTab === 'general' && (
                            <div className="grid gap-4 max-w-2xl">
                                <h3 className="text-sm font-black text-white uppercase tracking-widest mb-2">Çalışma Parametreleri</h3>
                                <SettingInput label="Log Rotation Limit" sdkKey="MAX_LOG_FILES" />
                                <SettingInput label="API Request Timeout" sdkKey="API_REQUEST_TIMEOUT" />
                            </div>
                        )}

                        {activeTab === 'timing' && (
                            <div className="grid gap-4 max-w-2xl">
                                <h3 className="text-sm font-black text-white uppercase tracking-widest mb-2 flex items-center gap-2">
                                    <Clock size={18} className="text-binance-yellow" /> Zamanlama & Soğuma Süreleri
                                </h3>
                                <SettingInput label="Blacklist Bekleme (Dk)" sdkKey="BLACKLIST_COOLDOWN_MINUTES" type="number" step="1" />
                                <SettingInput label="Uzun Süreli Ceza (Dk)" sdkKey="BLACKLIST_EXTENDED_COOLDOWN_MINUTES" type="number" step="1" />
                                <SettingInput label="Max Hata Toleransı" sdkKey="BLACKLIST_MAX_CONSECUTIVE_FAILS" type="number" step="1" />
                                <div className="border-t border-white/5 my-2"></div>
                                <SettingInput label="Pozisyon Soğuma (Dk)" sdkKey="POSITION_COOLDOWN_MINUTES" type="number" step="1" />
                                <SettingInput label="Analiz Zaman Aşımı (Sn)" sdkKey="ANALYSIS_TIMEOUT" type="number" step="1" />
                                <div className="p-4 bg-blue-500/5 border border-blue-500/10 rounded-xl mt-2">
                                    <p className="text-[10px] text-blue-400 leading-relaxed italic">
                                        * Bu ayarlar botun işlem sıklığını ve "ceza" sürelerini belirler. Çok düşük soğuma süreleri, botun aynı coin üzerinde tekrar tekrar hata yapmasına neden olabilir.
                                    </p>
                                </div>
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
