"use client";
import { useState, useEffect } from 'react';
import { Globe, Coins, Landmark, Plus, Trash2, Key, CheckCircle2, XCircle, Loader2 } from 'lucide-react';

import { useAuth } from '@/providers/AuthProvider';

export default function MarketsAccountPage() {
    const { token } = useAuth();
    const [activeTab, setActiveTab] = useState('crypto');
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [apiKey, setApiKey] = useState('');
    const [apiSecret, setApiSecret] = useState('');
    const [isSaving, setIsSaving] = useState(false);
    const [binanceStatus, setBinanceStatus] = useState<boolean | null>(null);
    const [message, setMessage] = useState<{ text: string, type: 'success' | 'error' } | null>(null);

    // Fetch initial status
    const fetchStatus = async () => {
        if (!token) return;
        try {
            const res = await fetch('/api/v1/keys/status', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const data = await res.json();
            setBinanceStatus(data.has_keys);
        } catch (error) {
            // console.error("Failed to fetch key status:", error);
        }
    };

    useEffect(() => {
        if (token) fetchStatus();
    }, [token]);

    const handleSave = async () => {
        if (!token) return;
        if (!apiKey || !apiSecret) {
            setMessage({ text: "API Key ve Secret gereklidir!", type: 'error' });
            return;
        }

        setIsSaving(true);
        setMessage(null);

        try {
            const res = await fetch('/api/v1/keys', {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({ api_key: apiKey, api_secret: apiSecret })
            });

            if (res.ok) {
                setMessage({ text: "Binance API anahtarları başarıyla güncellendi.", type: 'success' });
                setIsModalOpen(false);
                fetchStatus();
                // Clear inputs
                setApiKey('');
                setApiSecret('');
            } else {
                const err = await res.json();
                setMessage({ text: `Hata: ${err.detail || 'Kayıt başarısız'}`, type: 'error' });
            }
        } catch (error) {
            setMessage({ text: "Sunucu hatası oluştu.", type: 'error' });
        } finally {
            setIsSaving(false);
        }
    };

    const handleDelete = async () => {
        if (!confirm("Binance API anahtarlarını silmek istediğinize emin misiniz?")) return;
        if (!token) return;

        try {
            const res = await fetch('/api/v1/keys', {
                method: 'DELETE',
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (res.ok) {
                setMessage({ text: "Anahtarlar silindi.", type: 'success' });
                fetchStatus();
            }
        } catch (error) {
            setMessage({ text: "Silme işlemi başarısız.", type: 'error' });
        }
    };

    return (
        <div className="p-6 max-w-7xl mx-auto space-y-6">
            <header className="flex justify-between items-start">
                <div>
                    <h1 className="text-2xl font-black text-white uppercase tracking-wide">Market Hesapları</h1>
                    <p className="text-gray-400 text-sm">Borsa bağlantılarınızı ve API anahtarlarınızı yönetin.</p>
                </div>
                {message && (
                    <div className={`px-4 py-2 rounded-lg text-xs font-bold flex items-center gap-2 animate-in fade-in slide-in-from-top-2 ${message.type === 'success' ? 'bg-green-500/20 text-green-400 border border-green-500/20' : 'bg-red-500/20 text-red-400 border border-red-500/20'
                        }`}>
                        {message.type === 'success' ? <CheckCircle2 size={14} /> : <XCircle size={14} />}
                        {message.text}
                    </div>
                )}
            </header>

            {/* Tabs Navigation */}
            <div className="border-b border-white/10 flex space-x-6 overflow-x-auto">
                {[
                    { id: 'crypto', label: 'Kripto Piyasası', icon: Coins },
                    { id: 'forex', label: 'Forex Piyasası', icon: Landmark },
                ].map((tab, idx) => (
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
            <div className="bg-[#1e2329] border border-white/5 rounded-xl p-6 min-h-[500px] animate-in fade-in duration-300">
                {activeTab === 'crypto' && (
                    <div className="space-y-6">
                        <div className="flex justify-between items-center">
                            <h3 className="text-lg font-bold text-white uppercase tracking-tighter">Kripto API Bağlantıları (Max 5)</h3>
                            <span className="text-[10px] bg-binance-yellow/20 text-binance-yellow px-2 py-1 rounded font-black">
                                {binanceStatus ? '1 / 5 AKTİF' : '0 / 5 AKTİF'}
                            </span>
                        </div>

                        <div className="grid gap-4">
                            {/* Account #1 - Binance */}
                            <div className={`p-4 bg-white/5 border rounded-xl flex flex-col md:flex-row gap-4 justify-between items-start md:items-center transition-all ${binanceStatus ? 'border-binance-yellow/40' : 'border-white/5 opacity-80'}`}>
                                <div className="flex items-center gap-4">
                                    <div className={`w-12 h-12 rounded-lg flex items-center justify-center font-black text-xl ${binanceStatus ? 'bg-binance-yellow text-black' : 'bg-white/5 text-white/20'}`}>B</div>
                                    <div>
                                        <div className="text-sm font-black text-white uppercase">Binance (Birincil)</div>
                                        <div className="text-[10px] font-mono italic flex items-center gap-2">
                                            {binanceStatus ? (
                                                <>
                                                    <span className="text-green-400">● Bağlı</span>
                                                    <span className="text-gray-500">api_key_****...</span>
                                                </>
                                            ) : (
                                                <span className="text-red-400">○ Bağlı Değil</span>
                                            )}
                                        </div>
                                    </div>
                                </div>
                                <div className="flex gap-2">
                                    <button
                                        onClick={() => setIsModalOpen(true)}
                                        className="flex items-center gap-2 px-4 py-2 bg-white/10 hover:bg-white/20 text-[10px] font-black uppercase rounded-lg transition-all text-white border border-white/10"
                                    >
                                        <Key size={12} /> {binanceStatus ? 'Düzenle' : 'Bağla'}
                                    </button>
                                    {binanceStatus && (
                                        <button
                                            onClick={handleDelete}
                                            className="p-2 bg-red-500/10 hover:bg-red-500/20 text-red-400 rounded-lg transition-all border border-red-500/20"
                                        >
                                            <Trash2 size={14} />
                                        </button>
                                    )}
                                </div>
                            </div>

                            {/* Empty Slots */}
                            {[2, 3, 4, 5].map(num => (
                                <div key={num} className="p-4 bg-transparent border border-dashed border-white/10 rounded-xl flex items-center justify-between opacity-30 cursor-not-allowed">
                                    <div className="flex items-center gap-4">
                                        <div className="w-12 h-12 bg-white/5 rounded-lg flex items-center justify-center font-black text-white/20 text-xl">{num}</div>
                                        <div className="text-sm font-bold text-gray-600">Hesap #{num} - Boş Slot</div>
                                    </div>
                                    <Plus size={20} className="text-gray-600" />
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {activeTab === 'forex' && (
                    <div className="flex flex-col items-center justify-center h-64 text-gray-500 space-y-4">
                        <Landmark size={48} className="opacity-20" />
                        <p>Forex (FXTM) entegrasyonu yakında aktif edilecek.</p>
                    </div>
                )}
            </div>

            {/* Edit Modal */}
            {isModalOpen && (
                <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
                    <div className="bg-[#181a20] border border-white/10 rounded-2xl w-full max-w-md shadow-2xl overflow-hidden scale-in-center">
                        <div className="p-6 border-b border-white/5 flex justify-between items-center">
                            <h3 className="text-lg font-black text-white uppercase tracking-tight">Binance API Yapılandırması</h3>
                            <button onClick={() => setIsModalOpen(false)} className="text-gray-500 hover:text-white transition-colors">
                                <XCircle size={24} />
                            </button>
                        </div>
                        <div className="p-6 space-y-4">
                            <div className="p-3 bg-binance-yellow/5 border border-binance-yellow/20 rounded-lg text-[10px] text-binance-yellow leading-relaxed">
                                <strong>ÖNEMLİ:</strong> API anahtarlarınıza IP kısıtlaması (Sunucu IP: 212.64.201.27) eklediğinizden ve sadece "Spot & Futures Trading" izni verdiğinizden emin olun.
                            </div>
                            <div className="space-y-2">
                                <label className="text-[10px] font-black text-gray-500 uppercase">API Key</label>
                                <input
                                    type="password"
                                    value={apiKey}
                                    onChange={(e) => setApiKey(e.target.value)}
                                    placeholder="Binance API Key"
                                    className="w-full bg-black/40 border border-white/10 rounded-xl p-3 text-sm text-white focus:border-binance-yellow transition-all"
                                />
                            </div>
                            <div className="space-y-2">
                                <label className="text-[10px] font-black text-gray-500 uppercase">API Secret</label>
                                <input
                                    type="password"
                                    value={apiSecret}
                                    onChange={(e) => setApiSecret(e.target.value)}
                                    placeholder="Binance API Secret"
                                    className="w-full bg-black/40 border border-white/10 rounded-xl p-3 text-sm text-white focus:border-binance-yellow transition-all"
                                />
                            </div>
                        </div>
                        <div className="p-6 bg-white/5 border-t border-white/5 flex gap-3">
                            <button
                                onClick={() => setIsModalOpen(false)}
                                className="flex-1 py-3 text-sm font-bold text-gray-400 hover:text-white transition-colors"
                            >
                                İptal
                            </button>
                            <button
                                onClick={handleSave}
                                disabled={isSaving}
                                className="flex-1 bg-binance-yellow text-black py-3 rounded-xl text-sm font-black uppercase tracking-tighter hover:bg-yellow-500 transition-all flex items-center justify-center gap-2"
                            >
                                {isSaving ? <Loader2 className="animate-spin" size={18} /> : 'Bağlantıyı Kaydet'}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
