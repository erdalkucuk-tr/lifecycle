"use client";

import { useState } from "react";
import { Play, RotateCcw, TrendingUp, Target, Activity, Calendar, AlertTriangle } from "lucide-react";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { BacktestChart } from "@/components/BacktestChart";
import { TRADING } from "@/lib/constants";

interface BacktestResult {
    symbol: string;
    start_date: string;
    end_date: string;
    initial_capital: number;
    final_capital: number;
    total_return: number;
    total_return_pct: number;
    total_trades: number;
    winning_trades: number;
    losing_trades: number;
    win_rate: number;
    max_drawdown: number;
    sharpe_ratio: number;
    equity_curve: Array<{ time: number; value: number }>;
    trades: Array<{
        entry_time: string;
        exit_time: string;
        side: "BUY" | "SELL";
        entry_price: number;
        exit_price: number;
        quantity: number;
        pnl: number;
        pnl_pct: number;
        exit_reason: string;
    }>;
}

const COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT", "AVAXUSDT", "ADAUSDT"];

export default function BacktestDashboard() {
    const { token } = useAuth();
    const { sendCommand } = useBackendWebSocket();
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<BacktestResult | null>(null);

    // Form Stats
    const [symbol, setSymbol] = useState("BTCUSDT");
    const [timeframe, setTimeframe] = useState("1h");
    const [days, setDays] = useState(30);
    const [capital, setCapital] = useState(10000);
    const [buyThreshold, setBuyThreshold] = useState<number>(TRADING.SPOT_MIN_CONFIDENCE);
    const [sellThreshold, setSellThreshold] = useState(0.3);
    const [stopLoss, setStopLoss] = useState(2); // %
    const [takeProfit, setTakeProfit] = useState(4); // %

    const runBacktest = async () => {
        if (!token) return;
        setLoading(true);
        try {
            // Refactored to WebSocket
            const data = await sendCommand<BacktestResult>("RUN_BACKTEST", {
                symbol,
                timeframe,
                days: Number(days),
                initial_capital: Number(capital),
                buy_threshold: Number(buyThreshold),
                sell_threshold: Number(sellThreshold),
                stop_loss_pct: Number(stopLoss) / 100,
                take_profit_pct: Number(takeProfit) / 100
            });

            if (data) {
                setResult(data);
            }
        } catch (error: any) {
            // console.error("Backtest error:", error);

            alert("Backtest başarısız: " + (error.message || "Bilinmeyen hata"));
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Left: Configuration Panel */}
            <div className="lg:col-span-3 space-y-6">
                <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-6 sticky top-24">
                    <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
                        <Activity className="text-binance-yellow" size={20} />
                        Konfigürasyon
                    </h2>

                    <div className="space-y-4">
                        <div>
                            <label className="text-sm text-[var(--muted)] block mb-1">Coin Seçimi</label>
                            <select
                                value={symbol}
                                onChange={(e) => setSymbol(e.target.value)}
                                className="w-full bg-binance-black border border-gray-700 rounded-lg p-2.5 text-sm focus:border-binance-yellow outline-none"
                            >
                                {COINS.map(c => <option key={c} value={c}>{c}</option>)}
                            </select>
                        </div>

                        <div className="grid grid-cols-2 gap-3">
                            <div>
                                <label className="text-sm text-[var(--muted)] block mb-1">Zaman Dilimi</label>
                                <select
                                    value={timeframe}
                                    onChange={(e) => setTimeframe(e.target.value)}
                                    className="w-full bg-binance-black border border-gray-700 rounded-lg p-2.5 text-sm"
                                >
                                    <option value="15m">15 Dakika</option>
                                    <option value="1h">1 Saat</option>
                                    <option value="4h">4 Saat</option>
                                    <option value="1d">1 Gün</option>
                                </select>
                            </div>
                            <div>
                                <label className="text-sm text-[var(--muted)] block mb-1">Süre (Gün)</label>
                                <input
                                    type="number"
                                    value={days}
                                    onChange={(e) => setDays(Number(e.target.value))}
                                    className="w-full bg-binance-black border border-gray-700 rounded-lg p-2.5 text-sm"
                                />
                            </div>
                        </div>

                        <div>
                            <label className="text-sm text-[var(--muted)] block mb-1">Başlangıç Sermayesi ($)</label>
                            <input
                                type="number"
                                value={capital}
                                onChange={(e) => setCapital(Number(e.target.value))}
                                className="w-full bg-binance-black border border-gray-700 rounded-lg p-2.5 text-sm"
                            />
                        </div>

                        <div className="grid grid-cols-2 gap-3">
                            <div>
                                <label className="text-sm text-[var(--muted)] block mb-1">Stop Loss (%)</label>
                                <input
                                    type="number" step="0.1"
                                    value={stopLoss}
                                    onChange={(e) => setStopLoss(Number(e.target.value))}
                                    className="w-full bg-binance-black border border-gray-700 rounded-lg p-2.5 text-sm"
                                />
                            </div>
                            <div>
                                <label className="text-sm text-[var(--muted)] block mb-1">Take Profit (%)</label>
                                <input
                                    type="number" step="0.1"
                                    value={takeProfit}
                                    onChange={(e) => setTakeProfit(Number(e.target.value))}
                                    className="w-full bg-binance-black border border-gray-700 rounded-lg p-2.5 text-sm"
                                />
                            </div>
                        </div>

                        <div className="pt-4 border-t border-[var(--card-border)]">
                            <h3 className="text-sm font-semibold mb-3">Sinyal Ayarları</h3>
                            <div className="space-y-3">
                                <div>
                                    <div className="flex justify-between text-xs mb-1">
                                        <label className="text-[var(--muted)]">Alış Eşiği (Buy)</label>
                                        <span className="text-binance-green">{buyThreshold}</span>
                                    </div>
                                    <input
                                        type="range" min="0.5" max="0.9" step="0.05"
                                        value={buyThreshold}
                                        onChange={(e) => setBuyThreshold(Number(e.target.value))}
                                        className="w-full accent-binance-green h-1 bg-gray-700 rounded-lg appearance-none cursor-pointer"
                                    />
                                </div>
                                <div>
                                    <div className="flex justify-between text-xs mb-1">
                                        <label className="text-[var(--muted)]">Satış Eşiği (Sell)</label>
                                        <span className="text-binance-red">{sellThreshold}</span>
                                    </div>
                                    <input
                                        type="range" min="0.1" max="0.5" step="0.05"
                                        value={sellThreshold}
                                        onChange={(e) => setSellThreshold(Number(e.target.value))}
                                        className="w-full accent-binance-red h-1 bg-gray-700 rounded-lg appearance-none cursor-pointer"
                                    />
                                </div>
                            </div>
                        </div>

                        <button
                            onClick={runBacktest}
                            disabled={loading}
                            className="w-full mt-4 py-3 bg-binance-yellow hover:bg-yellow-400 text-black font-bold rounded-lg transition-all flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                        >
                            {loading ? <RotateCcw className="animate-spin" size={18} /> : <Play size={18} />}
                            {loading ? "Analiz Yapılıyor..." : "Backtest Başlat"}
                        </button>
                    </div>
                </div>
            </div>

            {/* Right: Results Panel */}
            <div className="lg:col-span-9 space-y-6">
                {!result ? (
                    <div className="h-[400px] flex flex-col items-center justify-center bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl text-[var(--muted)]">
                        <Activity size={48} className="mb-4 opacity-50" />
                        <p className="text-lg font-medium">Sonuçları görmek için testi başlatın</p>
                        <p className="text-sm">Geçmiş veriler üzerinde stratejinizi simüle edin</p>
                    </div>
                ) : (
                    <>
                        {/* 1. Key Metrics Cards */}
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                            <StatCard
                                label="Toplam Getiri"
                                value={`%${result.total_return_pct.toFixed(2)}`}
                                subValue={`$${result.total_return.toLocaleString()}`}
                                icon={TrendingUp}
                                color={result.total_return >= 0 ? "green" : "red"}
                            />
                            <StatCard
                                label="Kazanma Oranı"
                                value={`%${result.win_rate.toFixed(1)}`}
                                subValue={`${result.winning_trades} Kazanç / ${result.losing_trades} Kayıp`}
                                icon={Target}
                                color={result.win_rate >= 50 ? "green" : "yellow"}
                            />
                            <StatCard
                                label="Maks. Düşüş"
                                value={`%${result.max_drawdown.toFixed(2)}`}
                                subValue="Risk Seviyesi"
                                icon={AlertTriangle}
                                color="red"
                            />
                            <StatCard
                                label="Sharpe Oranı"
                                value={result.sharpe_ratio.toFixed(2)}
                                subValue={result.sharpe_ratio > 1 ? "İyi" : "Riskli"}
                                icon={Activity}
                                color={result.sharpe_ratio > 1 ? "green" : "yellow"}
                            />
                        </div>

                        {/* 2. Equity Curve Chart */}
                        <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-6 h-[400px]">
                            <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
                                <Activity size={20} className="text-binance-yellow" />
                                Bakiye Gelişimi (Equity Curve)
                            </h3>
                            <div className="w-full h-[300px]">
                                <BacktestChart data={result.equity_curve} height={300} />
                            </div>
                        </div>

                        {/* 3. Trade History Table */}
                        <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-6">
                            <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
                                <Calendar size={20} className="text-binance-yellow" />
                                İşlem Geçmişi ({result.total_trades} İşlem)
                            </h3>
                            <div className="overflow-x-auto max-h-[500px] overflow-y-auto">
                                <table className="w-full text-sm">
                                    <thead className="sticky top-0 bg-[var(--card-bg)] z-10 border-b border-[var(--card-border)]">
                                        <tr>
                                            <th className="py-3 px-4 text-left">Giriş Zamanı</th>
                                            <th className="py-3 px-4 text-center">Yön</th>
                                            <th className="py-3 px-4 text-right">Giriş Fiyatı</th>
                                            <th className="py-3 px-4 text-right">Çıkış Fiyatı</th>
                                            <th className="py-3 px-4 text-center">Neden</th>
                                            <th className="py-3 px-4 text-right">Kar/Zarar</th>
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y divide-[var(--card-border)]">
                                        {result.trades.slice().reverse().map((trade, idx) => (
                                            <tr key={idx} className="hover:bg-white/5">
                                                <td className="py-3 px-4 text-[var(--muted)]">
                                                    {new Date(trade.entry_time).toLocaleString("tr-TR")}
                                                </td>
                                                <td className="py-3 px-4 text-center">
                                                    <span className={`px-2 py-1 rounded text-xs font-bold ${trade.side === 'BUY' ? 'bg-binance-green/20 text-binance-green' : 'bg-binance-red/20 text-binance-red'}`}>
                                                        {trade.side}
                                                    </span>
                                                </td>
                                                <td className="py-3 px-4 text-right font-mono">${trade.entry_price.toLocaleString()}</td>
                                                <td className="py-3 px-4 text-right font-mono">${trade.exit_price.toLocaleString()}</td>
                                                <td className="py-3 px-4 text-center text-xs">{trade.exit_reason}</td>
                                                <td className={`py-3 px-4 text-right font-bold ${trade.pnl >= 0 ? 'text-binance-green' : 'text-binance-red'}`}>
                                                    {trade.pnl >= 0 ? '+' : ''}${trade.pnl.toFixed(2)} (%{trade.pnl_pct.toFixed(2)})
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </>
                )}
            </div>
        </div>
    );
}

function StatCard({ label, value, subValue, icon: Icon, color }: any) {
    const colors: any = {
        green: "text-binance-green",
        red: "text-binance-red",
        yellow: "text-binance-yellow",
        gray: "text-[var(--muted)]"
    };

    return (
        <div className="bg-[var(--card-bg)] border border-[var(--card-border)] rounded-xl p-4 flex items-start justify-between">
            <div>
                <p className="text-sm text-[var(--muted)] mb-1">{label}</p>
                <div className={`text-2xl font-bold ${colors[color] || 'text-white'}`}>{value}</div>
                <p className="text-xs opacity-70 mt-1">{subValue}</p>
            </div>
            <div className={`p-2 rounded-lg bg-white/5 ${colors[color]}`}>
                <Icon size={20} />
            </div>
        </div>
    );
}
