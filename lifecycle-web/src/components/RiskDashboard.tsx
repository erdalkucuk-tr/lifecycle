"use client";

import { useState, useEffect } from "react";
import {
    AlertTriangle, ShieldCheck, Activity, Calculator,
    ShieldAlert, BadgeCheck, TrendingUp, DollarSign
} from "lucide-react";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { toNumber } from "../utils/decimal";


interface RiskMetrics {
    risk_score: number;
    risk_level: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
    margin_usage_pct: number;
    largest_position_pct: number;
    total_exposure_usdt: number;
    recommendations: string[];
    leverage_ratio: number;
}

export default function RiskDashboard() {
    const { token } = useAuth();
    const { dataVersion } = useStore();
    const { sendCommand } = useBackendWebSocket();
    const [metrics, setMetrics] = useState<RiskMetrics | null>(null);
    const [loading, setLoading] = useState(true);

    // Calculator States
    const [balance, setBalance] = useState<number>(1000);
    const [riskPct, setRiskPct] = useState<number>(1);
    const [entryPrice, setEntryPrice] = useState<number>(0);
    const [stopLoss, setStopLoss] = useState<number>(0);
    const [calcResult, setCalcResult] = useState<any>(null);

    const fetchRiskMetrics = async () => {
        if (!token) return;
        try {
            // Refactored to WebSocket
            const data = await sendCommand<RiskMetrics>("GET_RISK_METRICS", {});

            if (data) {
                setMetrics(data);
                // Auto-fill balance for calculator if available
                // In a real app we might fetch balance separately
            }
        } catch (error) {
            // console.error("Risk metrics fetch error:", error);

        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchRiskMetrics();
    }, [token, dataVersion]);

    const calculateSize = async () => {
        if (!token || entryPrice <= 0 || stopLoss <= 0) return;
        try {
            // Refactored to WebSocket
            const data = await sendCommand<any>("CALCULATE_RISK", {
                account_balance: balance,
                risk_per_trade_pct: riskPct,
                entry_price: entryPrice,
                stop_loss_price: stopLoss
            });

            if (data) {
                setCalcResult(data);
            }
        } catch (error) {
            // console.error("Calculator error:", error);

        }
    };

    const getRiskColor = (level: string) => {
        switch (level) {
            case "LOW": return "text-binance-green";
            case "MEDIUM": return "text-binance-yellow";
            case "HIGH": return "text-orange-500";
            case "CRITICAL": return "text-binance-red";
            default: return "text-gray-400";
        }
    };

    const getRiskBg = (level: string) => {
        switch (level) {
            case "LOW": return "bg-binance-green/10 border-binance-green/30";
            case "MEDIUM": return "bg-binance-yellow/10 border-binance-yellow/30";
            case "HIGH": return "bg-orange-500/10 border-orange-500/30";
            case "CRITICAL": return "bg-binance-red/10 border-binance-red/30";
            default: return "bg-gray-800 border-gray-700";
        }
    };

    if (loading) return <div className="animate-pulse h-64 bg-binance-gray/20 rounded-xl"></div>;

    return (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* 1. Risk Overview Card */}
            <div className={`col-span-1 lg:col-span-2 rounded-xl border p-6 ${getRiskBg(metrics?.risk_level || "LOW")}`}>
                <div className="flex items-start justify-between">
                    <div>
                        <h2 className="text-xl font-bold flex items-center gap-2 mb-1">
                            {metrics?.risk_level === "CRITICAL" ? <ShieldAlert className="text-binance-red" /> :
                                metrics?.risk_level === "HIGH" ? <AlertTriangle className="text-orange-500" /> :
                                    <ShieldCheck className="text-binance-green" />}
                            Portföy Risk Durumu
                        </h2>
                        <p className="text-sm opacity-80">Yapay Zeka destekli risk analizi</p>
                    </div>
                    <div className="text-right">
                        <div className={`text-4xl font-bold ${getRiskColor(metrics?.risk_level || "LOW")}`}>
                            {metrics?.risk_score}/100
                        </div>
                        <div className="text-xs uppercase tracking-wider font-bold opacity-70">
                            Risk Skoru
                        </div>
                    </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-6">
                    <div className="bg-black/20 p-4 rounded-lg">
                        <div className="text-sm text-gray-400 mb-1">Marjin Kullanımı</div>
                        <div className={`text-xl font-bold ${metrics?.margin_usage_pct && metrics.margin_usage_pct > 50 ? 'text-binance-yellow' : 'text-white'}`}>
                            %{metrics?.margin_usage_pct.toFixed(2)}
                        </div>
                        <div className="w-full bg-gray-700 h-1.5 rounded-full mt-2 overflow-hidden">
                            <div className={`h-full ${metrics?.margin_usage_pct && metrics.margin_usage_pct > 80 ? 'bg-binance-red' : 'bg-binance-green'}`} style={{ width: `${Math.min(metrics?.margin_usage_pct || 0, 100)}%` }}></div>
                        </div>
                    </div>

                    <div className="bg-black/20 p-4 rounded-lg">
                        <div className="text-sm text-gray-400 mb-1">En Büyük Pozisyon</div>
                        <div className={`text-xl font-bold ${metrics?.largest_position_pct && metrics.largest_position_pct > 20 ? 'text-binance-yellow' : 'text-white'}`}>
                            %{metrics?.largest_position_pct.toFixed(2)}
                        </div>
                        <div className="text-xs text-gray-500 mt-1">Toplam sermayeye oranı</div>
                    </div>

                    <div className="bg-black/20 p-4 rounded-lg">
                        <div className="text-sm text-gray-400 mb-1">Toplam Exposure</div>
                        <div className="text-xl font-bold text-white">
                            ${metrics?.total_exposure_usdt.toLocaleString()}
                        </div>
                        <div className="text-xs text-gray-500 mt-1">Kaldıraç: {metrics?.leverage_ratio.toFixed(2)}x</div>
                    </div>
                </div>

                {metrics?.recommendations && metrics.recommendations.length > 0 && (
                    <div className="mt-6 bg-black/20 p-4 rounded-lg border border-white/5">
                        <h3 className="font-bold text-sm mb-2 flex items-center gap-2">
                            <Activity size={16} className="text-binance-yellow" />
                            AI Önerileri
                        </h3>
                        <ul className="space-y-1">
                            {metrics.recommendations.map((rec, idx) => (
                                <li key={idx} className="text-sm flex items-start gap-2">
                                    <span className="text-binance-yellow mt-1">•</span>
                                    <span>{rec}</span>
                                </li>
                            ))}
                        </ul>
                    </div>
                )}
            </div>

            {/* 2. Position Size Calculator */}
            <div className="rounded-xl border border-binance-gray bg-binance-gray/20 p-6">
                <h3 className="font-bold text-lg mb-4 flex items-center gap-2">
                    <Calculator className="text-binance-yellow" />
                    Pozisyon Hesaplayıcı
                </h3>

                <div className="space-y-4">
                    <div>
                        <label className="text-xs text-gray-400 block mb-1">Toplam Bakiye ($)</label>
                        <input
                            type="number"
                            value={balance}
                            onChange={(e) => setBalance(toNumber(e.target.value))}
                            className="w-full bg-binance-black border border-gray-700 rounded p-2 text-sm"
                        />
                    </div>

                    <div>
                        <label className="text-xs text-gray-400 block mb-1">Risk (%)</label>
                        <div className="flex gap-2">
                            {[1, 2, 5].map((r, idx) => (
                                <button key={r}
                                    onClick={() => setRiskPct(r)}
                                    className={`flex-1 py-1 rounded text-xs font-bold border transition-colors ${riskPct === r ? 'bg-binance-yellow text-black border-binance-yellow' : 'border-gray-700 hover:border-gray-500'}`}
                                >
                                    %{r}
                                </button>
                            ))}
                            <input
                                type="number"
                                value={riskPct}
                                onChange={(e) => setRiskPct(toNumber(e.target.value))}
                                className="w-16 bg-binance-black border border-gray-700 rounded p-1 text-center text-sm"
                            />
                        </div>
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                        <div>
                            <label className="text-xs text-gray-400 block mb-1">Giriş Fiyatı</label>
                            <input
                                type="number"
                                value={entryPrice}
                                onChange={(e) => setEntryPrice(toNumber(e.target.value))}
                                className="w-full bg-binance-black border border-gray-700 rounded p-2 text-sm"
                            />
                        </div>
                        <div>
                            <label className="text-xs text-gray-400 block mb-1">Stop Loss</label>
                            <input
                                type="number"
                                value={stopLoss}
                                onChange={(e) => setStopLoss(toNumber(e.target.value))}
                                className="w-full bg-binance-black border border-gray-700 rounded p-2 text-sm"
                            />
                        </div>
                    </div>

                    <button
                        onClick={calculateSize}
                        className="w-full bg-binance-yelllow hover:bg-yellow-400 bg-binance-yellow text-black font-bold py-2 rounded transition-colors"
                    >
                        HESAPLA
                    </button>

                    {calcResult && !calcResult.error && (
                        <div className="mt-4 p-3 bg-binance-black/50 rounded border border-gray-700 space-y-2 animate-in fade-in slide-in-from-top-2">
                            <div className="flex justify-between text-sm">
                                <span className="text-gray-400">Önerilen Büyüklük:</span>
                                <span className="font-bold text-binance-yellow">${calcResult.recommended_size_usdt?.toFixed(2)}</span>
                            </div>
                            <div className="flex justify-between text-sm">
                                <span className="text-gray-400">Miktar (Coin):</span>
                                <span className="font-bold">{calcResult.recommended_quantity?.toFixed(4)}</span>
                            </div>
                            <div className="flex justify-between text-sm border-t border-gray-700 pt-2">
                                <span className="text-gray-400">Stop Loss Zararı:</span>
                                <span className="font-bold text-binance-red">-${calcResult.risk_amount_usdt?.toFixed(2)}</span>
                            </div>
                            <div className="text-[10px] text-gray-500 text-center mt-1">
                                Stop Loss Mesafesi: %{calcResult.stop_loss_pct?.toFixed(2)}
                            </div>
                        </div>
                    )}

                    {calcResult?.error && (
                        <div className="mt-4 p-3 bg-red-500/10 rounded border border-red-500/30 text-binance-red text-xs text-center">
                            {calcResult.error}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
