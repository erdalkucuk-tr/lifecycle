"use client";

import { useState, useEffect } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useConfig } from "@/hooks/useConfig";
import { useRouter, useParams } from "next/navigation";
import {
    Settings as SettingsIcon, Shield, Zap, TrendingUp, Activity,
    Clock, AlertTriangle, RefreshCw, CheckCircle, Filter,
    Target, Percent, Timer, BarChart3, Bot, Sliders, Save, ArrowLeft, DollarSign,
    Info, HelpCircle, X, Play, Square, User, Trash2, Key
} from "lucide-react";
import ProfileSettings from "../ProfileSettings";
import ApiSettings from "../ApiSettings";
import { toNumber } from "../../../../utils/decimal";
import { CATEGORIES, SETTING_FIELDS } from "../settingsData";
import { backend } from "@/services/backend";

export default function CategorySettingsPage() {
    const { user } = useAuth();
    const router = useRouter();
    const params = useParams();
    const { config, loading, refresh } = useConfig();

    const activeTab = (params.category as string) || "markets";
    const [saving, setSaving] = useState(false);

    // --- Helper Components ---
    const Toast = ({ message, type, onClose }: { message: string; type: "success" | "error"; onClose: () => void }) => {
        useEffect(() => { const t = setTimeout(onClose, 3000); return () => clearTimeout(t); }, [onClose]);
        return (
            <div className={`fixed bottom-4 right-4 z-50 flex items-center gap-2 px-4 py-3 rounded-lg shadow-lg ${type === 'success' ? 'bg-green-600' : 'bg-red-600'} text-white`}>
                <span>{message}</span>
                <button onClick={onClose}><X size={16} /></button>
            </div>
        );
    };

    const Tooltip = ({ content, children }: any) => {
        const [show, setShow] = useState(false);
        return (
            <div className="relative inline-flex" onMouseEnter={() => setShow(true)} onMouseLeave={() => setShow(false)}>
                {children}
                {show && <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2 py-1 text-xs bg-gray-800 text-white rounded whitespace-nowrap z-50">{content}</div>}
            </div>
        );
    };

    const validateValue = (value: any, field: any) => {
        if (field.type === "number") {
            const num = toNumber(value);
            if (isNaN(num)) return { valid: false, error: "Sayı giriniz" };
            if (field.min !== undefined && num < field.min) return { valid: false, error: `Min: ${field.min}` };
            if (field.max !== undefined && num > field.max) return { valid: false, error: `Max: ${field.max}` };
        }
        return { valid: true };
    };

    const SettingInput = ({ field, initialValue }: any) => {
        const [val, setVal] = useState(initialValue);
        const [err, setErr] = useState<string | null>(null);
        const [pending, setPending] = useState(false);
        const [msg, setMsg] = useState<{ text: string, type: 'success' | 'error' } | null>(null);

        useEffect(() => { setVal(initialValue ?? field.defaultValue ?? ""); }, [initialValue, field.defaultValue]);

        const save = async () => {
            const valid = validateValue(val, field);
            if (!valid.valid) { setErr(valid.error || "Hata"); return; }
            setErr(null); setPending(true);

            let payloadVal = val;
            if (field.type === "list" && typeof val === "string") {
                payloadVal = val.split(",").map((s: string) => s.trim()).filter((s: string) => s);
            }

            try {
                // Manual Backend Update
                await backend.put('/api/v1/config', { [field.key]: payloadVal });
                if (refresh) await refresh();
                setMsg({ text: "Kaydedildi", type: "success" });
                setTimeout(() => setMsg(null), 2000);
            } catch (e) {
                setMsg({ text: "Hata", type: "error" });
            } finally {
                setPending(false);
            }
        };

        return (
            <div className="p-4 bg-[#1E2026] rounded-xl border border-gray-800">
                <div className="flex justify-between mb-2">
                    <div className="flex items-center gap-2">
                        <label className="text-gray-300 text-sm font-medium">{field.label}</label>
                        {field.tooltip && <Tooltip content={field.tooltip}><HelpCircle size={14} className="text-gray-500" /></Tooltip>}
                    </div>
                    {msg && <span className={`text-xs ${msg.type === 'success' ? 'text-green-400' : 'text-red-400'}`}>{msg.text}</span>}
                </div>
                <div className="flex gap-2">
                    {field.type === "boolean" ? (
                        <button onClick={() => setVal(!val)} className={`flex-1 py-2 rounded ${val ? 'bg-green-500/20 text-green-500' : 'bg-gray-700 text-gray-400'}`}>
                            {val ? "AKTİF" : "PASİF"}
                        </button>
                    ) : (
                        <div className="relative flex-1">
                            <input type={field.type === "number" ? "number" : "text"}
                                className="w-full bg-[#16171B] border border-gray-800 rounded px-3 py-2 text-sm text-white focus:border-yellow-500 outline-none"
                                value={val} onChange={e => setVal(e.target.value)} step={field.step}
                            />
                            {field.unit && <span className="absolute right-3 top-2 text-xs text-gray-500">{field.unit}</span>}
                        </div>
                    )}
                    <button onClick={save} disabled={pending} className="p-2 bg-yellow-500/10 text-yellow-500 rounded hover:bg-yellow-500/20 disabled:opacity-50">
                        <Save size={18} />
                    </button>
                </div>
                {err && <p className="text-red-500 text-xs mt-1">{err}</p>}
                <p className="text-gray-500 text-xs mt-2">{field.description}</p>
            </div>
        );
    };

    // --- Render ---
    return (
        <div className="min-h-screen bg-[#16171B] text-white">
            <div className="max-w-[1600px] mx-auto p-6 space-y-8">
                <div className="flex items-center justify-between">
                    <div>
                        <h1 className="text-3xl font-black text-white mb-2 flex items-center gap-3">
                            <SettingsIcon className="text-binance-yellow" size={32} />
                            SİSTEM AYARLARI
                        </h1>
                        <p className="text-gray-400">Bot konfigürasyonu, risk yönetimi ve API bağlantı ayarları</p>
                    </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
                    {/* Sidebar Tabs - Hierarchical Navigation */}
                    <div className="lg:col-span-3 space-y-2">
                        {CATEGORIES.map((cat, idx) => (
                            <button key={cat.id}
                                onClick={() => router.push(`/dashboard/settings/${cat.id}`)}
                                className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all ${activeTab === cat.id
                                        ? "bg-binance-yellow text-black font-bold shadow-lg shadow-binance-yellow/20"
                                        : "bg-[#1E2026] text-gray-400 hover:bg-gray-800 hover:text-white"
                                    }`}
                            >
                                <cat.icon size={20} />
                                <span>{cat.label}</span>
                            </button>
                        ))}
                    </div>

                    {/* Content Area */}
                    <div className="lg:col-span-9">
                        <div className="bg-[#1E2026] border border-gray-800 rounded-2xl p-6 md:p-8 min-h-[600px] relative">
                            {loading && (
                                <div className="absolute inset-0 bg-[#1E2026]/80 backdrop-blur-sm z-50 flex items-center justify-center">
                                    <RefreshCw className="animate-spin text-binance-yellow" size={32} />
                                </div>
                            )}

                            {activeTab === "api" ? (
                                <ApiSettings />
                            ) : activeTab === "account" ? (
                                <ProfileSettings />
                            ) : (
                                <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4">
                                    <div className="border-b border-gray-800 pb-4 mb-4">
                                        <h2 className="text-2xl font-bold">{CATEGORIES.find(c => c.id === activeTab)?.label}</h2>
                                        <p className="text-gray-400 text-sm">{CATEGORIES.find(c => c.id === activeTab)?.description}</p>
                                    </div>

                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                        {SETTING_FIELDS[activeTab]?.map((field, idx) => (
                                            <SettingInput key={field.key}
                                                field={field}
                                                initialValue={config ? (config as any)[field.key] : field.defaultValue}
                                            />
                                        )) || (
                                                <div className="col-span-2 text-center text-gray-500 py-12">
                                                    Bu kategori için ayar panelde gösterilmiyor veya veri bulunamadı.
                                                </div>
                                            )}
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
