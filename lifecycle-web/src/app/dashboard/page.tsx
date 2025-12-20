"use client";

// React hooks
import { useEffect, useState, useRef, useMemo, useCallback } from "react";

// Next.js
import { useRouter } from "next/navigation";

// Third-party libraries
import {
    Activity,
    Zap,
    Wallet,
    LogOut,
    Shield,
    Loader2,
    Cpu,
    Globe,
    Clock,
    Bot,
    Radio,
    BarChart3,
    Calendar,
    ScrollText,
    Sparkles,
    Settings,
    TrendingUp,
    RotateCcw,
    Users,
    ShoppingBag,
    Coins,
    Gift
} from "lucide-react";

// Providers & Store
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

// Utils
import { formatBalance } from "@/utils/formatting";

// Components - UI
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import LanguageSwitcher from "@/components/LanguageSwitcher";

// Components - Features
import { ChartComponent } from "@/components/ChartComponent";
import { AIChatWidget } from "@/components/AIChatWidget";
import { BotControlWidget } from "@/components/BotControlWidget";
import ReferralWidget from "@/components/ReferralWidget";

// Components - Dashboard
import { FuturesView } from "@/components/dashboard/FuturesView";
import { OrdersPositionsGrid } from "@/components/dashboard/OrdersPositionsGrid";
import { ManualTradePanel } from "@/components/dashboard/ManualTradePanel";
import { FuturesManualPanel } from "@/components/dashboard/FuturesManualPanel";

const COINS = [
    { symbol: "BTCUSDT", name: "Bitcoin", shortName: "BTC", color: "#F7931A" },
    { symbol: "ETHUSDT", name: "Ethereum", shortName: "ETH", color: "#627EEA" },
    { symbol: "SOLUSDT", name: "Solana", shortName: "SOL", color: "#00FFA3" },
    { symbol: "BNBUSDT", name: "BNB", shortName: "BNB", color: "#F3BA2F" },
    { symbol: "XRPUSDT", name: "XRP", shortName: "XRP", color: "#23292F" },
    { symbol: "DOGEUSDT", name: "Dogecoin", shortName: "DOGE", color: "#C3A634" },
];

interface TickerData { price: number; priceChangePercent: number; high24h: number; low24h: number; volume24h: number; }
interface SystemStatus { status: string; mode: string; uptime_human: string; }

export default function DashboardPage() {
    const {
        isConnected, prices, executions, aiSignals, tickerInfo, subscribe,
        balance, equity, tradeHistory, setBalance,
        positions, tradingMode: currentMode, botRunning,
        marketType: storeMarketType, setMarketType: setStoreMarketType,
        simulationBalance
    } = useStore();
    const { user, token, isLoading: authLoading, isAuthenticated, isApproved, logout } = useAuth();
    const router = useRouter();

    // Market type synced with store (SPOT/FUTURES)
    const [marketType, setMarketTypeLocal] = useState<string>(storeMarketType?.toLowerCase() || "spot");
    const [tradingMode, setTradingMode] = useState<"auto" | "manual">("auto"); // UI switching between Auto Bot and Manual Trade

    // Simulation balance editor state
    const [isEditingBalance, setIsEditingBalance] = useState(false);
    const [editBalanceValue, setEditBalanceValue] = useState<string>("");
    const [chartData, setChartData] = useState<any[]>([]);
    const [timeframe, setTimeframe] = useState("1h");
    const [selectedCoin, setSelectedCoin] = useState("BTCUSDT");
    const [tickers, setTickers] = useState<Record<string, TickerData>>({});
    const [portfolio, setPortfolio] = useState<Record<string, number>>({});
    // const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null); // REMOVED (Use botRunning)
    // const [paperMode, setPaperMode] = useState<"PAPER" | "LIVE">("PAPER"); // REMOVED (Use currentMode)
    const [performanceStats, setPerformanceStats] = useState<any>(null); // NEW: Stats state
    const [currentTime, setCurrentTime] = useState("");
    const [currentDate, setCurrentDate] = useState("");
    const [spotManualTab, setSpotManualTab] = useState<"trade" | "grid" | "dca">("trade");
    const [isAIChatOpen, setIsAIChatOpen] = useState(false);

    // activeCoins is now derived via useMemo below
    const prevActiveCoinsRef = useRef<string[]>([]);
    const { sendCommand } = useBackendWebSocket();

    // ✅ Sync Store Balance to Local Portfolio State
    useEffect(() => {
        if (currentMode === "PAPER") {
            setPortfolio({
                "USDT (Paper)": balance,
                "Equity": equity
            });
        }
    }, [balance, equity, currentMode]);

    // ✅ Sync Store Market Type to Local State (for WebSocket updates)
    useEffect(() => {
        if (storeMarketType) {
            setMarketTypeLocal(storeMarketType.toLowerCase());
        }
    }, [storeMarketType]);

    // ✅ Derive Stats from Trade History (Reactive & WS-driven)
    useEffect(() => {
        if (!tradeHistory || tradeHistory.length === 0) {
            setPerformanceStats({
                win_rate: 0,
                daily_pnl: 0,
                total_trades: 0
            });
            return;
        }

        const totalTrades = tradeHistory.length;
        const winningTrades = tradeHistory.filter(t => (t.pnl || 0) > 0).length;
        const winRate = totalTrades > 0 ? (winningTrades / totalTrades) * 100 : 0;
        const totalPnl = tradeHistory.reduce((sum, t) => sum + (t.pnl || 0), 0);

        setPerformanceStats({
            win_rate: winRate,
            daily_pnl: totalPnl,
            total_trades: totalTrades
        });
    }, [tradeHistory]);

    // Helper to get best available ticker data (WS > HTTP)
    const getTickerData = (symbol: string): TickerData | null => {
        const symUpper = symbol.toUpperCase();
        const price = prices[symUpper];
        const info = tickerInfo[symUpper];

        if (price !== undefined) {
            return {
                price: price,
                priceChangePercent: info?.change || 0,
                high24h: info?.high || price,
                low24h: info?.low || price,
                volume24h: info?.volume || 0
            };
        }

        // Fallback to polled data if symbol exists in tickers
        return tickers[symUpper] || tickers[symbol] || null;
    };

    // Active Coins derived from Store
    const activeCoins = useMemo(() => {
        if (!positions || !Array.isArray(positions)) return [];

        const uniqueSyms = new Set<string>();
        const pnlMap: Record<string, number> = {};

        positions.forEach(p => {
            uniqueSyms.add(p.symbol);
            pnlMap[p.symbol] = parseFloat(p.unrealized_pnl || "0") || 0;
        });

        return Array.from(uniqueSyms).map(sym => {
            const def = COINS.find(c => c.symbol === sym);
            const base = def || { symbol: sym, name: sym, shortName: sym.replace('USDT', ''), color: '#666' };
            // Find the position object to get opened_at
            const pos = positions.find(p => p.symbol === sym);
            return { ...base, pnl: pnlMap[sym], opened_at: pos?.opened_at };
        });
    }, [positions]);

    // Mode Toggle Handler (Replaces setPaperMode)
    const handleToggleMode = async () => {
        const newMode = currentMode === "PAPER" ? "LIVE" : "PAPER";
        try {
            await sendCommand("SET_TRADING_MODE", { mode: newMode });
        } catch (e) {
            console.error("Failed to toggle mode:", e);
        }
    };

    // Market Type Change Handler - Persists via WebSocket
    // Requirements: 1.1, 3.1 - Toggle between Spot and Futures views
    const handleMarketTypeChange = async (newType: string) => {
        setMarketTypeLocal(newType);
        const wsMarketType = newType.toUpperCase() as "SPOT" | "FUTURES";
        setStoreMarketType(wsMarketType);
        try {
            await sendCommand("SET_MARKET_TYPE", { market_type: wsMarketType });
        } catch (e) {
            console.error("Failed to set market type:", e);
        }
    };

    // Simulation Balance Update Handler
    // Requirements: 5.2 - Send UPDATE_BALANCE command via WebSocket
    const handleUpdateSimulationBalance = async () => {
        const newBalance = parseFloat(editBalanceValue);
        if (isNaN(newBalance) || newBalance < 0) {
            alert("Geçersiz bakiye değeri");
            return;
        }
        try {
            const result = await sendCommand("UPDATE_BALANCE", { balance: newBalance });
            // Immediately update store from response for instant UI feedback
            if (result?.balance !== undefined) {
                setBalance(result.balance, result.balance);
            }
            setIsEditingBalance(false);
            setEditBalanceValue("");
        } catch (e) {
            console.error("Failed to update balance:", e);
            alert("Bakiye güncellenemedi");
        }
    };

    // Calculate reserve and usable balance
    // Requirements: 7.6 - Show total, reserved (1/3), and usable (2/3) amounts
    const reservedBalance = balance * (1 / 3);
    const usableBalance = balance * (2 / 3);
    const positionCount = positions?.length || 0;
    const maxPositions = 10;

    // Auto-select latest active coin
    // Auto-select latest active coin or default to BTCUSDT
    useEffect(() => {
        // Condition 1: No open positions -> Default to BTCUSDT
        if (activeCoins.length === 0) {
            if (selectedCoin !== "BTCUSDT") {
                setSelectedCoin("BTCUSDT");
            }
            prevActiveCoinsRef.current = [];
            return;
        }

        // Condition 2: Active positions exist
        // Find the latest added position by opened_at
        const sortedByTime = [...activeCoins].sort((a, b) => {
            const tA = a.opened_at ? new Date(a.opened_at).getTime() : 0;
            const tB = b.opened_at ? new Date(b.opened_at).getTime() : 0;
            return tB - tA; // Descending (Newest first)
        });

        const latestSymbol = sortedByTime[0]?.symbol;
        const currentSymbols = activeCoins.map(c => c.symbol);
        const prevSymbols = prevActiveCoinsRef.current;

        // Logic:
        // 1. If a NEW symbol appeared (position added), switch to it (or the latest one).
        // 2. If we just initialized (prev is empty) and have positions, switch to latest.
        // 3. If selectedCoin is strictly BTCUSDT (default) and we have positions, switch to latest? 
        //    (User might have closed all then opened one).

        const hasNewSymbol = currentSymbols.some(s => !prevSymbols.includes(s));
        const justInitialized = prevSymbols.length === 0 && currentSymbols.length > 0;

        if (latestSymbol && (hasNewSymbol || justInitialized)) {
            setSelectedCoin(latestSymbol);
        }

        prevActiveCoinsRef.current = currentSymbols;
    }, [activeCoins, selectedCoin]);

    // Clock
    useEffect(() => {
        const updateTime = () => {
            const now = new Date();
            setCurrentTime(now.toLocaleTimeString("tr-TR", { timeZone: "Europe/Istanbul", hour: '2-digit', minute: '2-digit', second: '2-digit' }));
            setCurrentDate(now.toLocaleDateString("tr-TR", { timeZone: "Europe/Istanbul", day: 'numeric', month: 'long', year: 'numeric' }));
        };
        updateTime();
        const interval = setInterval(updateTime, 1000);
        return () => clearInterval(interval);
    }, []);

    // Auth
    useEffect(() => {
        if (!authLoading && !isAuthenticated) router.push("/login");
        if (!authLoading && isAuthenticated && !isApproved) router.push("/pending");
    }, [authLoading, isAuthenticated, isApproved, router]);

    // Dynamic Subscription: Ensure we listen to Selected Coin & Active Coins
    // Subscribe to selected coin immediately when it changes
    useEffect(() => {
        if (selectedCoin && isConnected) {
            console.log('[Dashboard] Subscribing to selected coin:', selectedCoin);
            subscribe([selectedCoin]);
        }
    }, [selectedCoin, isConnected, subscribe]);

    // Subscribe to active coins (positions)
    useEffect(() => {
        const targets = activeCoins.map(c => c.symbol).filter(s => s !== selectedCoin);

        if (targets.length > 0 && isConnected) {
            console.log('[Dashboard] Subscribing to active coins:', targets);
            subscribe(targets);
        }
    }, [activeCoins, isConnected, subscribe, selectedCoin]);

    // Consolidated Data Init (Mostly handled by WS now)
    useEffect(() => {
        if (!isAuthenticated || !token) return;

        const fetchData = async () => {
            // Only fetch Live Portfolio if needed (and if WS doesn't provide it yet)
            if (currentMode === "LIVE") {
                console.log("[Portfolio Widget] Fetching portfolio...");
                try {
                    const response = await sendCommand<{ balances: Record<string, number> }>("GET_PORTFOLIO", {});
                    if (response?.balances) {
                        console.log(`[Portfolio Widget] Received ${Object.keys(response.balances).length} balances`);
                        setPortfolio(response.balances);
                    }
                } catch (e) { console.error("[Portfolio Widget] Fetch error:", e); }
            }
        };
        fetchData();
    }, [isAuthenticated, token, currentMode]);

    // Klines - fetch on mount and when coin/timeframe changes (no polling)
    useEffect(() => {
        if (!isAuthenticated || !isConnected) return;
        const fetchKlines = async () => {
            console.log(`[Chart Widget] Requesting klines for ${selectedCoin} ${timeframe}`);
            try {
                const response = await sendCommand("GET_KLINES", { symbol: selectedCoin, interval: timeframe, limit: 200 });
                console.log(`[Chart Widget] Raw response:`, response);
                const klines = response?.klines || response;

                if (Array.isArray(klines) && klines.length > 0) {
                    console.log(`[Chart Widget] Loaded ${klines.length} candles`);
                    console.log(`[Chart Widget] First candle:`, klines[0]);
                    console.log(`[Chart Widget] Last candle:`, klines[klines.length - 1]);
                    // Sort by time ascending before setting
                    const sortedKlines = [...klines].sort((a, b) => a.time - b.time);
                    setChartData(sortedKlines);
                } else {
                    console.warn(`[Chart Widget] No candles received for ${selectedCoin}`);
                }
            } catch (e: any) {
                console.error(`[Chart Widget] Error loading chart:`, e);
            }
        };
        fetchKlines();
        // Real-time updates come from WebSocket prices below - no polling needed
    }, [selectedCoin, isAuthenticated, isConnected, timeframe]);

    // Real-time Candle Update from WebSocket
    // Calculate candle interval in seconds based on timeframe
    const getIntervalSeconds = (tf: string): number => {
        switch (tf) {
            case "1m": return 60;
            case "5m": return 300;
            case "15m": return 900;
            case "30m": return 1800;
            case "1h": return 3600;
            case "4h": return 14400;
            case "1d": return 86400;
            default: return 3600;
        }
    };

    // Calculate the start time for the current candle based on interval
    const getCandleOpenTime = (timestamp: number, intervalSeconds: number): number => {
        return Math.floor(timestamp / intervalSeconds) * intervalSeconds;
    };

    useEffect(() => {
        const currentPrice = prices[selectedCoin];
        if (!currentPrice) return;

        const nowSeconds = Math.floor(Date.now() / 1000);
        const intervalSeconds = getIntervalSeconds(timeframe);
        const currentCandleTime = getCandleOpenTime(nowSeconds, intervalSeconds);

        setChartData(prev => {
            // If no previous data, start a new candle from current price
            if (prev.length === 0) {
                return [{
                    time: currentCandleTime,
                    open: currentPrice,
                    high: currentPrice,
                    low: currentPrice,
                    close: currentPrice,
                    volume: 0
                }];
            }

            const lastCandle = prev[prev.length - 1];
            const lastCandleTime = lastCandle.time;

            // Check if we need to create a new candle
            if (currentCandleTime > lastCandleTime) {
                // New candle - close previous and start new
                const newCandle = {
                    time: currentCandleTime,
                    open: currentPrice,
                    high: currentPrice,
                    low: currentPrice,
                    close: currentPrice,
                    volume: 0
                };
                // Add new candle, keep last 300 to avoid memory issues
                const newData = [...prev.slice(-299), newCandle];
                return newData;
            }

            // Update current candle
            if (currentPrice !== lastCandle.close || currentPrice > lastCandle.high || currentPrice < lastCandle.low) {
                const updatedCandle = { ...lastCandle };
                updatedCandle.close = currentPrice;
                if (currentPrice > updatedCandle.high) updatedCandle.high = currentPrice;
                if (currentPrice < updatedCandle.low) updatedCandle.low = currentPrice;

                const newData = [...prev];
                newData[newData.length - 1] = updatedCandle;
                return newData;
            }
            return prev;
        });
    }, [prices, selectedCoin, timeframe]);

    const currentCoin = COINS.find(c => c.symbol === selectedCoin);
    const activeSignal = aiSignals[selectedCoin];

    // Resolve live ticker data
    const selectedTicker = getTickerData(selectedCoin);

    // Prepare markers
    const chartMarkers = executions
        .filter(e => e.symbol === selectedCoin)
        .map(e => ({
            time: Math.floor(e.timestamp / 1000), // Convert ms to seconds
            position: (e.side === 'BUY' ? 'belowBar' : 'aboveBar') as any,
            color: e.side === 'BUY' ? '#0ECB81' : '#F6465D',
            shape: (e.side === 'BUY' ? 'arrowUp' : 'arrowDown') as any,
            text: `${e.side} @ ${parseFloat(e.filled_price).toLocaleString()}`
        }))
        .sort((a, b) => a.time - b.time);

    if (authLoading) {
        return <div className="min-h-screen bg-binance-black flex items-center justify-center"><Loader2 className="w-12 h-12 text-binance-yellow animate-spin" /></div>;
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {/* HEADER */}
            <header className="fixed top-0 left-0 right-0 z-50 bg-binance-black border-b border-binance-gray">
                <div className="flex items-center justify-between px-4 py-2">
                    <div className="flex items-center gap-4">
                        <div className="flex items-center gap-2">
                            <Zap className="w-6 h-6 text-binance-yellow" />
                            <span className="text-lg font-bold hidden sm:block">LIFECYCLE SCALPING <span className="text-binance-yellow">AI</span></span>
                        </div>
                        <div className="hidden md:flex items-center gap-2 text-xs">
                            <span className="bg-binance-gray/50 px-2 py-1 rounded border border-binance-gray flex items-center gap-1 text-gray-300 font-medium">
                                <Calendar size={12} className="text-binance-yellow" />{currentDate}
                            </span>
                            <span className="bg-binance-gray/50 px-2 py-1 rounded border border-binance-gray flex items-center gap-1 tabular-nums">
                                <Clock size={12} className="text-binance-yellow" />{currentTime}
                            </span>
                            <span className={`px-2 py-1 rounded border flex items-center gap-1 ${isConnected ? 'bg-trade-green/20 text-trade-green border-trade-green/30' : 'bg-trade-red/20 text-trade-red border-trade-red/30'}`}>
                                <Radio size={12} />{isConnected ? 'CONNECTED' : 'OFFLINE'}
                            </span>
                            <span className="bg-binance-gray/50 px-2 py-1 rounded border border-binance-gray flex items-center gap-1">
                                <Cpu size={12} className="text-binance-yellow" />CORE: {botRunning ? 'ACTIVE' : 'IDLE'}
                            </span>
                        </div>
                    </div>
                    <div className="flex items-center gap-3">
                        {["ADMIN", "SUPER_ADMIN"].includes(user?.role || "") && (
                            <button onClick={() => router.push("/admin")} className="hidden md:flex items-center gap-1 bg-purple-500/20 text-purple-400 px-3 py-1 rounded-lg border border-purple-500/30 text-sm font-bold">
                                <Shield size={14} />YÖNETİM
                            </button>
                        )}
                        <button onClick={() => router.push("/wallet")} className="hidden md:flex items-center gap-1 bg-gradient-to-r from-orange-500/20 to-yellow-500/20 hover:from-orange-500/30 hover:to-yellow-500/30 text-orange-400 px-3 py-1 rounded-lg border border-orange-500/30 text-sm font-bold transition-all">
                            <Wallet size={14} />CÜZDAN
                        </button>
                        <button onClick={() => router.push("/reports")} className="hidden md:flex items-center gap-1 bg-binance-gray hover:bg-binance-gray/80 px-3 py-1 rounded-lg border border-binance-gray text-sm font-bold text-gray-300">
                            <BarChart3 size={14} />RAPORLAR
                        </button>
                        <button onClick={() => router.push("/logs")} className="hidden md:flex items-center gap-1 bg-binance-gray hover:bg-binance-gray/80 px-3 py-1 rounded-lg border border-binance-gray text-sm font-bold text-gray-300">
                            <ScrollText size={14} />LOGLAR
                        </button>
                        <button
                            onClick={() => router.push("/dashboard/settings")}
                            className="flex items-center gap-1 bg-gradient-to-r from-teal-500/20 to-emerald-500/20 hover:from-teal-500/30 hover:to-emerald-500/30 text-teal-400 px-3 py-1.5 rounded-lg border border-teal-500/30 text-sm font-bold transition-all"
                        >
                            <Settings size={14} />BOT AYARLARI
                        </button>
                        <button
                            onClick={() => setIsAIChatOpen(!isAIChatOpen)}
                            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-bold transition-all ${isAIChatOpen ? 'bg-binance-yellow text-binance-black' : 'bg-binance-yellow/20 text-binance-yellow border border-binance-yellow/30 hover:bg-binance-yellow/30'}`}
                        >
                            <Sparkles size={14} />
                            AI ASİSTAN
                        </button>

                        <LanguageSwitcher />
                        <ThemeToggle />

                        {/* User Dropdown Area */}
                        <div className="relative group">
                            <button className="flex items-center gap-2 px-3 py-1.5 rounded-lg hover:bg-binance-gray transition-colors">
                                <div className="w-8 h-8 rounded-full bg-gradient-to-br from-binance-yellow to-orange-500 flex items-center justify-center text-black font-bold text-sm">
                                    {(user?.name || user?.email || "U")[0].toUpperCase()}
                                </div>
                                <span className="hidden md:block text-sm font-medium">{user?.name || user?.email?.split('@')[0]}</span>
                            </button>

                            {/* Dropdown Menu */}
                            <div className="absolute right-0 top-6 pt-2 w-64 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 z-50">
                                <div className="bg-binance-gray border border-gray-700 rounded-xl shadow-xl overflow-hidden">
                                    <div className="p-3 border-b border-gray-700">
                                        <p className="font-bold text-white truncate">{user?.name || user?.email}</p>
                                        <p className="text-xs text-gray-400">{user?.role}</p>
                                    </div>
                                    <div className="p-2 space-y-1 max-h-80 overflow-y-auto">
                                        <button onClick={() => router.push("/profile")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-blue-500/20 flex items-center justify-center">
                                                <Activity size={14} className="text-blue-400" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Profilim</div>
                                                <div className="text-xs text-gray-500">Kişisel bilgiler</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/performance")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-green-500/20 flex items-center justify-center">
                                                <TrendingUp size={14} className="text-green-400" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Performans</div>
                                                <div className="text-xs text-gray-500">Analitik ve raporlar</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/backtest")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-indigo-500/20 flex items-center justify-center">
                                                <RotateCcw size={14} className="text-indigo-400" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Backtest</div>
                                                <div className="text-xs text-gray-500">Strateji simülasyonu</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/social")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-pink-500/20 flex items-center justify-center">
                                                <Users size={14} className="text-pink-400" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Sosyal Ticaret</div>
                                                <div className="text-xs text-gray-500">Copy trading platformu</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/marketplace")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-purple-500/20 flex items-center justify-center">
                                                <ShoppingBag size={14} className="text-purple-400" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Strateji Marketi</div>
                                                <div className="text-xs text-gray-500">Algoritmalar ve botlar</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/arbitrage")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-trade-green/20 flex items-center justify-center">
                                                <TrendingUp size={14} className="text-trade-green" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Arbitraj</div>
                                                <div className="text-xs text-gray-500">Fiyat farkı fırsatları</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/defi")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-pink-600/20 flex items-center justify-center">
                                                <Coins size={14} className="text-pink-500" />
                                            </div>
                                            <div>
                                                <div className="font-medium">DeFi & Likidite</div>
                                                <div className="text-xs text-gray-500">Swap ve Havuzlar</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/settings")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-binance-yellow/20 flex items-center justify-center">
                                                <Gift size={14} className="text-binance-yellow" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Referral</div>
                                                <div className="text-xs text-gray-500">Arkadaşını davet et</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/dashboard/settings")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-orange-500/20 flex items-center justify-center">
                                                <Settings size={14} className="text-orange-400" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Bot Ayarları</div>
                                                <div className="text-xs text-gray-500">Risk, Strateji, Sistem</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/settings")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-purple-500/20 flex items-center justify-center">
                                                <Shield size={14} className="text-purple-400" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Ayarlar</div>
                                                <div className="text-xs text-gray-500">API, bildirimler</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/notifications")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-binance-yellow/20 flex items-center justify-center">
                                                <Zap size={14} className="text-binance-yellow" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Bildirimler</div>
                                                <div className="text-xs text-gray-500">Sinyal ve uyarılar</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/trades")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-trade-green/20 flex items-center justify-center">
                                                <BarChart3 size={14} className="text-trade-green" />
                                            </div>
                                            <div>
                                                <div className="font-medium">İşlem Geçmişi</div>
                                                <div className="text-xs text-gray-500">Tüm alım/satımlar</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/subscription")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-orange-500/20 flex items-center justify-center">
                                                <Wallet size={14} className="text-orange-400" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Abonelik</div>
                                                <div className="text-xs text-gray-500">Plan ve faturalar</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/security")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-cyan-500/20 flex items-center justify-center">
                                                <Shield size={14} className="text-cyan-400" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Güvenlik</div>
                                                <div className="text-xs text-gray-500">2FA, oturumlar</div>
                                            </div>
                                        </button>
                                        <button onClick={() => router.push("/activity")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <div className="w-8 h-8 rounded-lg bg-pink-500/20 flex items-center justify-center">
                                                <Clock size={14} className="text-pink-400" />
                                            </div>
                                            <div>
                                                <div className="font-medium">Aktivite</div>
                                                <div className="text-xs text-gray-500">Hesap geçmişi</div>
                                            </div>
                                        </button>
                                    </div>
                                    <div className="p-2 border-t border-gray-700 space-y-1">
                                        <button onClick={() => router.push("/support")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <span className="text-lg">💬</span>
                                            <span>Destek</span>
                                        </button>
                                        <button onClick={() => router.push("/faq")} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-binance-black/50 text-left text-sm">
                                            <span className="text-lg">❓</span>
                                            <span>SSS</span>
                                        </button>
                                    </div>
                                    <div className="p-2 border-t border-gray-700">
                                        <button onClick={logout} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-trade-red/10 text-left text-sm text-trade-red">
                                            <LogOut size={16} />
                                            <span>Çıkış Yap</span>
                                        </button>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </header>

            {/* MARKET TYPE & MODE SWITCHER */}
            <div className="fixed top-[52px] left-0 right-0 z-40 bg-binance-black/95 border-b border-binance-gray shadow-lg">
                <div className="px-4">
                    {/* Level 1: Market Type & Account Mode Indicator */}
                    <div className="flex items-center justify-between border-b border-binance-gray/30 pt-2">
                        {/* Market Type Selector - Requirements: 1.1, 3.1 */}
                        <div className="flex items-center gap-6">
                            {[
                                { id: "spot", label: "SPOT PİYASA" },
                                { id: "futures", label: "VADELİ İŞLEMLER" }
                            ].map(m => (
                                <button
                                    key={m.id}
                                    onClick={() => handleMarketTypeChange(m.id)}
                                    className={`pb-2 border-b-2 font-bold text-sm transition-colors ${marketType === m.id ? "border-binance-yellow text-binance-yellow" : "border-transparent text-gray-400 hover:text-white"}`}
                                >
                                    {m.label}
                                </button>
                            ))}
                        </div>

                        {/* Account Mode Indicator & Balance Display - Requirements: 5.5, 6.2, 7.6 */}
                        <div className="pb-2 flex items-center gap-4">
                            {/* Account Mode Indicator */}
                            <div className={`flex items-center gap-2 px-3 py-1 rounded-lg border ${currentMode === "LIVE"
                                ? "bg-trade-red/20 border-trade-red/50 text-trade-red"
                                : "bg-trade-green/20 border-trade-green/50 text-trade-green"
                                }`}>
                                <div className={`w-2 h-2 rounded-full animate-pulse ${currentMode === "LIVE" ? "bg-trade-red" : "bg-trade-green"
                                    }`}></div>
                                <span className="text-xs font-bold">
                                    {currentMode === "LIVE" ? "⚠️ GERÇEK HESAP" : "SİMÜLASYON"}
                                </span>
                            </div>

                            {/* Balance Display with Reserve/Usable Breakdown - Requirements: 7.6 */}
                            <div className="flex items-center gap-3 bg-binance-gray/30 px-3 py-1 rounded-lg border border-binance-gray">
                                {/* Total Balance */}
                                <div className="flex flex-col items-end">
                                    <span className="text-[10px] text-gray-400">Toplam</span>
                                    <span className="text-xs font-mono font-bold text-white">{formatBalance(balance)} USDT</span>
                                </div>
                                <div className="w-px h-6 bg-binance-gray"></div>
                                {/* Reserved Balance (1/3) - Grayed out */}
                                <div className="flex flex-col items-end opacity-50">
                                    <span className="text-[10px] text-gray-500">Rezerv (1/3)</span>
                                    <span className="text-xs font-mono text-gray-400">{formatBalance(reservedBalance)}</span>
                                </div>
                                <div className="w-px h-6 bg-binance-gray"></div>
                                {/* Usable Balance (2/3) - Highlighted */}
                                <div className="flex flex-col items-end">
                                    <span className="text-[10px] text-trade-green">Kullanılabilir (2/3)</span>
                                    <span className="text-xs font-mono font-bold text-trade-green">{formatBalance(usableBalance)}</span>
                                </div>
                                <div className="w-px h-6 bg-binance-gray"></div>
                                {/* Position Count */}
                                <div className="flex flex-col items-end">
                                    <span className="text-[10px] text-gray-400">Pozisyon</span>
                                    <span className={`text-xs font-mono font-bold ${positionCount >= maxPositions ? 'text-trade-red' : 'text-binance-yellow'}`}>
                                        {positionCount}/{maxPositions}
                                    </span>
                                </div>
                            </div>

                            {/* Simulation Balance Editor - Requirements: 5.2 */}
                            {currentMode === "PAPER" && (
                                <div className="flex items-center gap-2">
                                    {isEditingBalance ? (
                                        <>
                                            <input
                                                type="number"
                                                value={editBalanceValue}
                                                onChange={(e) => setEditBalanceValue(e.target.value)}
                                                placeholder={balance.toString()}
                                                className="w-24 px-2 py-1 text-xs bg-binance-black border border-binance-gray rounded focus:border-binance-yellow outline-none"
                                                autoFocus
                                            />
                                            <button
                                                onClick={handleUpdateSimulationBalance}
                                                className="px-2 py-1 text-xs bg-trade-green text-white rounded hover:bg-trade-green/80"
                                            >
                                                ✓
                                            </button>
                                            <button
                                                onClick={() => { setIsEditingBalance(false); setEditBalanceValue(""); }}
                                                className="px-2 py-1 text-xs bg-trade-red text-white rounded hover:bg-trade-red/80"
                                            >
                                                ✕
                                            </button>
                                        </>
                                    ) : (
                                        <button
                                            onClick={() => { setIsEditingBalance(true); setEditBalanceValue(balance.toString()); }}
                                            className="px-2 py-1 text-xs bg-binance-gray hover:bg-binance-gray/80 text-gray-300 rounded border border-binance-gray"
                                            title="Simülasyon bakiyesini düzenle"
                                        >
                                            ✏️ Düzenle
                                        </button>
                                    )}
                                </div>
                            )}

                            {/* LIVE / PAPER SWITCH - Only for Admin */}
                            {["ADMIN", "SUPER_ADMIN"].includes(user?.role || "") && (
                                <div className="flex items-center gap-2">
                                    <span className={`text-[10px] font-bold ${currentMode === "LIVE" ? "text-trade-red" : "text-trade-green"}`}>
                                        {currentMode === "LIVE" ? "REAL" : "SIM"}
                                    </span>
                                    <button
                                        onClick={() => {
                                            if (currentMode === "PAPER" && !confirm("DİKKAT! CANLI MODA GEÇMEK ÜZERESİNİZ. GERÇEK PARA KULLANILACAK.\n\nEmin misiniz?")) return;
                                            handleToggleMode();
                                        }}
                                        className={`relative w-10 h-5 rounded-full transition-colors ${currentMode === "LIVE" ? "bg-trade-red" : "bg-trade-green"}`}
                                    >
                                        <div className={`absolute top-0.5 w-4 h-4 rounded-full bg-white shadow transition-all ${currentMode === "LIVE" ? "left-5.5" : "left-0.5"}`}></div>
                                    </button>
                                </div>
                            )}
                        </div>
                    </div>

                    {/* Level 2: Trading Mode - Show for ALL markets now */}
                    <div key={marketType} className="flex items-center justify-center py-2 relative">
                        <div className="absolute left-0 text-xs text-gray-500 font-mono hidden md:block">
                            PİYASA MODU: {marketType.toUpperCase()} {tradingMode.toUpperCase()}
                        </div>

                        <div className="flex bg-binance-gray/50 p-1 rounded-lg">
                            <button onClick={() => setTradingMode("auto")} className={`px-6 py-1.5 rounded-md font-bold text-xs transition-all flex items-center gap-2 ${tradingMode === "auto" ? "bg-binance-yellow text-black shadow" : "text-gray-400 hover:text-white"}`}>
                                <Bot size={14} />OTOMATİK
                            </button>
                            <button onClick={() => setTradingMode("manual")} className={`px-6 py-1.5 rounded-md font-bold text-xs transition-all flex items-center gap-2 ${tradingMode === "manual" ? "bg-binance-yellow text-black shadow" : "text-gray-400 hover:text-white"}`}>
                                <Activity size={14} />MANUEL
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            {/* CONTENT */}
            <main className="pt-[160px] px-4 pb-8">

                {/* ==================== FUTURES MARKET ==================== */}
                {marketType === "futures" && (
                    <>
                        <FuturesView
                            tradingMode={tradingMode}
                            selectedCoin={selectedCoin}
                            setSelectedCoin={setSelectedCoin}
                            chartData={chartData}
                            tickers={tickers}
                            prices={prices}
                            portfolio={portfolio}
                            COINS={COINS}
                            token={token}
                            paperMode={currentMode}
                        />
                        <OrdersPositionsGrid marketType="futures" tradingMode={tradingMode} token={token} paperMode={currentMode} />
                    </>
                )}

                {/* ==================== SPOT MARKET (UNIFIED HYBRID MODE) ==================== */}
                {marketType === "spot" && (
                    <>
                        <div className="grid grid-cols-12 gap-4">
                            {/* Left: Bot Control & Manual Trade & Info */}
                            <div className="col-span-12 lg:col-span-3 space-y-4 flex flex-col order-2 lg:order-2">

                                {/* IF TRADING MODE IS AUTO: SHOW BOT CONTROL WIDGET ONLY */}
                                {tradingMode === "auto" ? (
                                    <div className="relative group">
                                        <div className="absolute -inset-0.5 bg-gradient-to-r from-purple-600 to-blue-600 rounded-xl opacity-30 group-hover:opacity-50 transition duration-1000"></div>
                                        <div className="relative">
                                            <BotControlWidget mode="embedded_auto" defaultTab="AUTO" />
                                        </div>
                                    </div>
                                ) : (
                                    /* IF TRADING MODE IS MANUAL: SHOW MANUAL TRADE & GRID/DCA OPTIONS */
                                    <>
                                        <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-1">
                                            <div className="flex">
                                                <button onClick={() => setSpotManualTab("trade")} className={`flex-1 py-2 text-xs font-bold rounded-lg transition-all ${spotManualTab === "trade" ? "bg-binance-yellow text-black shadow" : "text-gray-400 hover:text-white"}`}>
                                                    AL/SAT
                                                </button>
                                                <button onClick={() => setSpotManualTab("grid")} className={`flex-1 py-2 text-xs font-bold rounded-lg transition-all ${spotManualTab === "grid" ? "bg-binance-yellow text-black shadow" : "text-gray-400 hover:text-white"}`}>
                                                    GRID
                                                </button>
                                                <button onClick={() => setSpotManualTab("dca")} className={`flex-1 py-2 text-xs font-bold rounded-lg transition-all ${spotManualTab === "dca" ? "bg-binance-yellow text-black shadow" : "text-gray-400 hover:text-white"}`}>
                                                    DCA
                                                </button>
                                            </div>
                                        </div>

                                        {spotManualTab === "trade" && (
                                            <ManualTradePanel
                                                selectedCoin={selectedCoin}
                                                currentPrice={selectedTicker?.price || 0}
                                                paperMode={currentMode as any}
                                                token={token}
                                            />
                                        )}

                                        {spotManualTab === "grid" && (
                                            <BotControlWidget mode="embedded_manual" defaultTab="GRID" />
                                        )}

                                        {spotManualTab === "dca" && (
                                            <BotControlWidget mode="embedded_manual" defaultTab="DCA" />
                                        )}
                                    </>
                                )}

                                {/* Analysis Tools Panel - Requires Bot Running */}
                                <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-4">
                                    <div className="flex items-center justify-between mb-3">
                                        <h3 className="text-xs font-bold text-gray-400 uppercase flex items-center gap-2">
                                            <Sparkles size={14} className="text-binance-yellow" />
                                            Analiz Araçları
                                        </h3>
                                        {!botRunning && (
                                            <span className="text-[10px] text-orange-400 bg-orange-500/10 px-2 py-0.5 rounded border border-orange-500/20">
                                                Bot Gerekli
                                            </span>
                                        )}
                                    </div>
                                    <div className="grid grid-cols-2 gap-2">
                                        <button
                                            onClick={() => botRunning && router.push("/logs?tab=news")}
                                            disabled={!botRunning}
                                            className={`p-2.5 rounded-lg text-xs font-bold flex flex-col items-center gap-1.5 transition-all ${botRunning
                                                ? "bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 cursor-pointer"
                                                : "bg-gray-800/50 text-gray-600 border border-gray-700 cursor-not-allowed opacity-50"
                                                }`}
                                            title={botRunning ? "Haber Analizi" : "Bot başlatılmalı"}
                                        >
                                            <Globe size={16} />
                                            <span>Haber Analizi</span>
                                        </button>
                                        <button
                                            onClick={() => botRunning && router.push("/logs?tab=symbol")}
                                            disabled={!botRunning}
                                            className={`p-2.5 rounded-lg text-xs font-bold flex flex-col items-center gap-1.5 transition-all ${botRunning
                                                ? "bg-purple-500/10 hover:bg-purple-500/20 text-purple-400 border border-purple-500/30 cursor-pointer"
                                                : "bg-gray-800/50 text-gray-600 border border-gray-700 cursor-not-allowed opacity-50"
                                                }`}
                                            title={botRunning ? "Sembol Analizi" : "Bot başlatılmalı"}
                                        >
                                            <BarChart3 size={16} />
                                            <span>Sembol Analizi</span>
                                        </button>
                                        <button
                                            onClick={() => botRunning && router.push("/logs?tab=trend")}
                                            disabled={!botRunning}
                                            className={`p-2.5 rounded-lg text-xs font-bold flex flex-col items-center gap-1.5 transition-all ${botRunning
                                                ? "bg-green-500/10 hover:bg-green-500/20 text-green-400 border border-green-500/30 cursor-pointer"
                                                : "bg-gray-800/50 text-gray-600 border border-gray-700 cursor-not-allowed opacity-50"
                                                }`}
                                            title={botRunning ? "Trend Analizi" : "Bot başlatılmalı"}
                                        >
                                            <TrendingUp size={16} />
                                            <span>Trend Analizi</span>
                                        </button>
                                        <button
                                            onClick={() => botRunning && router.push("/logs?tab=ai")}
                                            disabled={!botRunning}
                                            className={`p-2.5 rounded-lg text-xs font-bold flex flex-col items-center gap-1.5 transition-all ${botRunning
                                                ? "bg-binance-yellow/10 hover:bg-binance-yellow/20 text-binance-yellow border border-binance-yellow/30 cursor-pointer"
                                                : "bg-gray-800/50 text-gray-600 border border-gray-700 cursor-not-allowed opacity-50"
                                                }`}
                                            title={botRunning ? "AI Analizi" : "Bot başlatılmalı"}
                                        >
                                            <Sparkles size={16} />
                                            <span>AI Analizi</span>
                                        </button>
                                    </div>
                                    <button
                                        onClick={() => botRunning && router.push("/backtest")}
                                        disabled={!botRunning}
                                        className={`w-full mt-2 p-2.5 rounded-lg text-xs font-bold flex items-center justify-center gap-2 transition-all ${botRunning
                                            ? "bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-400 border border-indigo-500/30 cursor-pointer"
                                            : "bg-gray-800/50 text-gray-600 border border-gray-700 cursor-not-allowed opacity-50"
                                            }`}
                                        title={botRunning ? "Backtest Başlat" : "Bot başlatılmalı"}
                                    >
                                        <RotateCcw size={16} />
                                        <span>Backtest Başlat</span>
                                    </button>
                                    {!botRunning && (
                                        <p className="text-[10px] text-gray-500 text-center mt-2">
                                            Analiz araçlarını kullanmak için önce botu başlatın
                                        </p>
                                    )}
                                </div>

                                {/* Market Stats Mini Panel */}
                                <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-4">
                                    <div className="flex justify-between items-center mb-2">
                                        <span className="text-xs text-gray-400">24H High</span>
                                        <span className="text-xs font-mono">{selectedTicker?.high24h?.toLocaleString() || '---'}</span>
                                    </div>
                                    <div className="flex justify-between items-center mb-2">
                                        <span className="text-xs text-gray-400">24H Low</span>
                                        <span className="text-xs font-mono">{selectedTicker?.low24h?.toLocaleString() || '---'}</span>
                                    </div>
                                    <div className="flex justify-between items-center">
                                        <span className="text-xs text-gray-400">Vol 24H</span>
                                        <span className="text-xs font-mono">{selectedTicker?.volume24h ? `${selectedTicker.volume24h.toFixed(1)}M` : '---'}</span>
                                    </div>
                                </div>
                            </div>

                            {/* Middle: Chart */}
                            <div className="col-span-12 lg:col-span-9 flex flex-col order-1 lg:order-1">
                                <div className="bg-binance-gray/30 border border-binance-gray rounded-xl p-4 flex-1 flex flex-col min-h-[500px] lg:min-h-[600px]">
                                    <div className="flex justify-between items-center mb-3">
                                        <div>
                                            <h2 className="text-xl font-bold">{currentCoin?.name} <span className="text-gray-400 text-sm">{selectedCoin}</span></h2>
                                            <div className="flex items-center gap-3 mt-1">
                                                <span className={`text-2xl font-mono font-bold ${selectedTicker?.priceChangePercent && selectedTicker.priceChangePercent >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>
                                                    ${selectedTicker?.price?.toLocaleString() || '---'}
                                                </span>
                                                <span className={`text-sm font-bold ${selectedTicker?.priceChangePercent && selectedTicker.priceChangePercent >= 0 ? 'text-trade-green' : 'text-trade-red'}`}>
                                                    {selectedTicker?.priceChangePercent?.toFixed(2)}%
                                                </span>
                                            </div>
                                        </div>
                                        <div className="flex items-center gap-3">
                                            <div className="flex bg-binance-black/50 p-1 rounded backdrop-blur-sm">
                                                {["1m", "15m", "1h", "4h", "1d"].map(tf => (
                                                    <button
                                                        key={tf}
                                                        onClick={() => setTimeframe(tf)}
                                                        className={`px-3 py-1 text-xs font-bold rounded transition-colors ${timeframe === tf ? "bg-binance-gray text-binance-yellow" : "text-gray-500 hover:text-white"}`}
                                                    >
                                                        {tf.toUpperCase()}
                                                    </button>
                                                ))}
                                            </div>
                                            <div className="hidden md:flex items-center gap-2 text-trade-green text-sm px-3 py-1 bg-trade-green/10 rounded-full border border-trade-green/20">
                                                <span className="w-2 h-2 rounded-full bg-trade-green animate-pulse"></span>CANLI
                                            </div>
                                        </div>
                                    </div>
                                    <div className="flex-1 relative w-full h-full min-h-[400px]">
                                        <ChartComponent symbol={selectedCoin} data={chartData} markers={chartMarkers} activeSignal={activeSignal} height={500} />
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Orders Grid */}
                        <div className="mt-4">
                            <OrdersPositionsGrid marketType="spot" tradingMode={tradingMode} onSymbolSelect={(s) => setSelectedCoin(s)} token={token} paperMode={currentMode} />
                        </div>
                    </>
                )}
            </main>

            <AIChatWidget isOpen={isAIChatOpen} onClose={() => setIsAIChatOpen(false)} />
        </div>
    );
}
