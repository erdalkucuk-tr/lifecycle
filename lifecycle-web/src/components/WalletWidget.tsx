"use client";

import { useStore } from "@/store/useStore";
import { Wallet, RefreshCw, Sparkles, XCircle, X } from "lucide-react";
import { useState, useEffect } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { BINANCE_SYNC_CONFIG } from "@/lib/constants";
import { BINANCE_CONFIG } from "@/lib/config";
import { toNumber } from "../utils/decimal";
import { ENDPOINTS } from "@/utils/endpoints";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

/**
 * WalletWidget
 * 
 * ✅ Bot durumundan BAĞIMSIZ - her zaman Binance cüzdan bakiyelerini gösterir
 * Sovereign aesthetic ile premium wallet görünümü
 */
export default function WalletWidget() {
    const { walletBalances, balance, binanceConnected } = useStore();
    const { token } = useAuth();
    const { sendCommand } = useBackendWebSocket();
    const [isRefreshing, setIsRefreshing] = useState(false);
    const [isSweeping, setIsSweeping] = useState(false);
    const [isCancelling, setIsCancelling] = useState(false);
    const [isClosingAll, setIsClosingAll] = useState(false);
    const [prices, setPrices] = useState<Record<string, number>>({});
    
    // Config from constants
    const PRICE_FETCH_INTERVAL = BINANCE_SYNC_CONFIG.PRICE_FETCH_INTERVAL_MS;

    // Fetch current prices for non-USDT assets
    useEffect(() => {
        const fetchPrices = async () => {
            if (!token) return;
            
            const assets = Object.keys(walletBalances).filter(a => a !== 'USDT' && a !== 'BUSD');
            if (assets.length === 0) return;

            try {
                // Simple price fetch from Binance public API
                const priceData: Record<string, number> = {};
                for (const asset of assets) {
                    try {
                        const res = await fetch(`${BINANCE_CONFIG.API_BASE}/api/v3/ticker/price?symbol=${asset}USDT`);
                        if (res.ok) {
                            const data = await res.json();
                            priceData[asset] = toNumber(data.price);
                        }
                    } catch {
                        // Skip if price not available
                    }
                }
                setPrices(priceData);
            } catch {
                // Silent fail
            }
        };

        fetchPrices();
        const interval = setInterval(fetchPrices, PRICE_FETCH_INTERVAL);
        return () => clearInterval(interval);
    }, [walletBalances, token, PRICE_FETCH_INTERVAL]);

    const handleRefresh = async () => {
        setIsRefreshing(true);
        // Trigger re-fetch via store update
        setTimeout(() => setIsRefreshing(false), 1000);
    };

    // 🧹 Small Balance Sweep: Küçük coinleri direkt USDT'ye sat
    const handleSweepDust = async () => {
        if (!token || isSweeping) return;
        
        setIsSweeping(true);
        try {
            const res = await fetch(ENDPOINTS.LIVE.DUST_SWEEP, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ max_value_usdt: 5.0 })
            });
            
            if (res.ok) {
                const data = await res.json();
                if (data.success) {
                    const soldCount = data.sold_direct?.length || 0;
                    alert(`✅ ${soldCount} coin USDT'ye satıldı`);
                    // Refresh wallet after sweep
                    setTimeout(() => {
                        window.location.reload();
                    }, 2000);
                } else {
                    alert("ℹ️ Satılabilecek küçük bakiye bulunamadı");
                }
            }
        } catch (e) {
            console.error('Sweep failed:', e);
            alert("❌ İşlem başarısız");
        } finally {
            setIsSweeping(false);
        }
    };

    // Calculate total portfolio value in USDT
    const totalValue = Object.entries(walletBalances).reduce((sum, [asset, info]) => {
        if (asset === 'USDT' || asset === 'BUSD') {
            return sum + info.total;
        }
        const price = prices[asset] || 0;
        return sum + (info.total * price);
    }, 0);

    const sortedAssets = Object.entries(walletBalances)
        .filter(([_, info]) => info.total > 0.001)
        .sort((a, b) => {
            const aValue = a[0] === 'USDT' ? a[1].total : (a[1].total * (prices[a[0]] || 0));
            const bValue = b[0] === 'USDT' ? b[1].total : (b[1].total * (prices[b[0]] || 0));
            return bValue - aValue;
        });

    // $1'dan küçük coin sayısı (sweep edilebilir)
    const dustCount = sortedAssets.filter(([asset, info]) => {
        if (asset === 'USDT' || asset === 'BUSD' || asset === 'BNB') return false;
        const price = prices[asset] || 0;
        const value = info.total * price;
        return value > 0 && value < 1;
    }).length;

    // 🚫 Tüm Emirleri İptal Et
    const handleCancelAllOrders = async () => {
        if (isCancelling) return;
        
        if (!confirm("Tüm açık emirleri iptal etmek istediğinize emin misiniz?")) return;
        
        setIsCancelling(true);
        try {
            const result = await sendCommand("CANCEL_ALL_ORDERS", {});
            if (result?.success) {
                alert(`✅ ${result.cancelled || 0} emir iptal edildi`);
            } else {
                alert("❌ Emir iptali başarısız: " + (result?.error || "Bilinmeyen hata"));
            }
        } catch (e: any) {
            alert("❌ Hata: " + e.message);
        } finally {
            setIsCancelling(false);
        }
    };

    // 🔴 Tüm Pozisyonları Kapat
    const handleCloseAllPositions = async () => {
        if (isClosingAll) return;
        
        if (!confirm("⚠️ TÜM POZİSYONLARI KAPATMAK İSTEDİĞİNİZE EMİN MİSİNİZ?\n\nBu işlem geri alınamaz ve tüm coinler MARKET fiyatından satılacaktır.")) return;
        
        setIsClosingAll(true);
        try {
            const result = await sendCommand("CLOSE_ALL_POSITIONS", { force: true });
            if (result?.success) {
                alert(`✅ ${result.closed || 0} pozisyon kapatıldı`);
            } else {
                alert("❌ Pozisyon kapatma başarısız: " + (result?.error || "Bilinmeyen hata"));
            }
        } catch (e: any) {
            alert("❌ Hata: " + e.message);
        } finally {
            setIsClosingAll(false);
        }
    };

    return (
        <div className="bg-[#181A20] border border-white/5 rounded-[2rem] p-6 lg:p-8">
            {/* Header */}
            <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                    <div className="p-3 bg-binance-yellow/10 rounded-xl">
                        <Wallet size={20} className="text-binance-yellow" />
                    </div>
                    <div>
                        <h3 className="text-sm font-black uppercase tracking-wider text-white">Cüzdan</h3>
                        <p className="text-[10px] text-gray-500 font-bold uppercase tracking-widest">
                            {binanceConnected ? 'Binance Bağlı' : 'Bağlantı Bekleniyor'}
                        </p>
                    </div>
                </div>
                <button
                    onClick={handleRefresh}
                    disabled={isRefreshing}
                    className="p-2 hover:bg-white/5 rounded-lg transition-colors"
                >
                    <RefreshCw size={16} className={`text-gray-400 ${isRefreshing ? 'animate-spin' : ''}`} />
                </button>
            </div>

            {/* Total Value */}
            <div className="mb-6 p-4 bg-gradient-to-r from-binance-yellow/10 to-orange-500/10 rounded-2xl border border-binance-yellow/20">
                <div className="text-[10px] text-gray-400 font-bold uppercase tracking-widest mb-1">Toplam Değer</div>
                <div className="text-3xl font-black text-white font-mono">
                    ${totalValue.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </div>
                <div className="text-xs text-gray-500 mt-1">≈ {sortedAssets.length} varlık</div>
            </div>

            {/* 🧹 Small Balance Sweep Button */}
            <button
                onClick={handleSweepDust}
                disabled={isSweeping}
                className="w-full mb-4 py-3 px-4 bg-gradient-to-r from-binance-yellow/20 to-orange-500/20 hover:from-binance-yellow/30 hover:to-orange-500/30 border border-binance-yellow/30 rounded-xl transition-all flex items-center justify-center gap-2 group disabled:opacity-50"
            >
                <Sparkles size={16} className={`text-binance-yellow ${isSweeping ? 'animate-spin' : 'group-hover:animate-pulse'}`} />
                <span className="text-sm font-bold text-binance-yellow uppercase tracking-wider">
                    {isSweeping ? 'Satılıyor...' : 'Küçük Bakiyeleri USDT\'ye Sat'}
                </span>
            </button>

            {/* 🚫 Cancel All Orders Button */}
            <button
                onClick={handleCancelAllOrders}
                disabled={isCancelling}
                className="w-full mb-4 py-3 px-4 bg-trade-red/10 hover:bg-trade-red/20 border border-trade-red/30 rounded-xl transition-all flex items-center justify-center gap-2 group disabled:opacity-50"
            >
                <XCircle size={16} className={`text-trade-red ${isCancelling ? 'animate-spin' : ''}`} />
                <span className="text-sm font-bold text-trade-red uppercase tracking-wider">
                    {isCancelling ? 'İptal Ediliyor...' : 'Tüm Emirleri İptal Et'}
                </span>
            </button>

            {/* 🔴 Close All Positions Button */}
            <button
                onClick={handleCloseAllPositions}
                disabled={isClosingAll}
                className="w-full mb-4 py-3 px-4 bg-red-600/20 hover:bg-red-600/30 border border-red-500/50 rounded-xl transition-all flex items-center justify-center gap-2 group disabled:opacity-50"
            >
                <X size={16} className={`text-red-400 ${isClosingAll ? 'animate-spin' : ''}`} />
                <span className="text-sm font-bold text-red-400 uppercase tracking-wider">
                    {isClosingAll ? 'Kapatılıyor...' : 'Tüm Pozisyonları Kapat'}
                </span>
            </button>

            {/* Asset List */}
            <div className="space-y-2 max-h-[300px] overflow-y-auto custom-scrollbar">
                {sortedAssets.length === 0 ? (
                    <div className="text-center py-8">
                        <Wallet size={32} className="text-gray-600 mx-auto mb-3" />
                        <p className="text-sm text-gray-500">Cüzdan boş veya yükleniyor...</p>
                    </div>
                ) : (
                    sortedAssets.map(([asset, info]) => {
                        const price = asset === 'USDT' || asset === 'BUSD' ? 1 : (prices[asset] || 0);
                        const usdValue = info.total * price;
                        
                        return (
                            <div
                                key={asset}
                                className="flex items-center justify-between p-3 bg-white/[0.02] hover:bg-white/[0.05] rounded-xl transition-colors group"
                            >
                                <div className="flex items-center gap-3">
                                    <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-binance-yellow/20 to-orange-500/20 flex items-center justify-center">
                                        <span className="text-[10px] font-black text-binance-yellow">
                                            {asset.slice(0, 2)}
                                        </span>
                                    </div>
                                    <div>
                                        <div className="text-sm font-bold text-white">{asset}</div>
                                        <div className="text-[10px] text-gray-500 font-mono">
                                            {info.total.toLocaleString('en-US', { maximumFractionDigits: 8 })}
                                        </div>
                                    </div>
                                </div>
                                <div className="text-right">
                                    <div className="text-sm font-bold text-white font-mono">
                                        ${usdValue.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                                    </div>
                                    {asset !== 'USDT' && asset !== 'BUSD' && price > 0 && (
                                        <div className="text-[10px] text-gray-500 font-mono">
                                            @${price.toLocaleString('en-US', { maximumFractionDigits: 4 })}
                                        </div>
                                    )}
                                </div>
                            </div>
                        );
                    })
                )}
            </div>

            {/* Connection Status */}
            <div className="mt-4 pt-4 border-t border-white/5 flex items-center justify-between">
                <div className="flex items-center gap-2">
                    <div className={`w-2 h-2 rounded-full ${binanceConnected ? 'bg-trade-green animate-pulse' : 'bg-red-500'}`} />
                    <span className="text-[10px] text-gray-500 font-bold uppercase tracking-widest">
                        {binanceConnected ? 'Otomatik Senkronizasyon Aktif' : 'Bağlantı Kesildi'}
                    </span>
                </div>
                <span className="text-[10px] text-gray-600 font-mono">10s</span>
            </div>
        </div>
    );
}
