"use client";
import { useState } from 'react';
import { useAuth } from '@/providers/AuthProvider';
import { User, Shield, CreditCard, Activity, Save, Mail, Fingerprint, ChevronRight } from 'lucide-react';
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs: ClassValue[]) {
    return twMerge(clsx(inputs));
}

export default function UserAccountPage() {
    const { user } = useAuth();
    const [activeTab, setActiveTab] = useState('profile');

    const tabs = [
        { id: 'profile', label: 'Profil', icon: User },
        { id: 'security', label: 'Güvenlik', icon: Shield },
        { id: 'billing', label: 'Abonelik', icon: CreditCard },
        { id: 'activity', label: 'Aktivite', icon: Activity },
    ];

    return (
        <div className="p-6 max-w-5xl mx-auto space-y-6">
            <header>
                <h1 className="text-2xl font-black text-white uppercase tracking-tight">Kullanıcı Hesabı</h1>
                <p className="text-gray-400 text-sm">Üyelik bilgilerinizi ve güvenliğinizi yönetin.</p>
            </header>

            {/* Layout */}
            <div className="flex flex-col md:flex-row gap-8">
                {/* Sidebar */}
                <aside className="md:w-64 shrink-0 space-y-2">
                    {tabs.map((tab, idx) => (
                        <button key={tab.id}
                            onClick={() => setActiveTab(tab.id)}
                            className={cn(
                                "w-full flex items-center justify-between px-4 py-3 rounded-xl transition-all group",
                                activeTab === tab.id
                                    ? "bg-binance-yellow text-black font-black"
                                    : "bg-white/5 text-gray-400 hover:bg-white/10 hover:text-white"
                            )}
                        >
                            <div className="flex items-center gap-3 text-xs uppercase tracking-widest">
                                <tab.icon size={16} />
                                {tab.label}
                            </div>
                            <ChevronRight size={14} className={cn("opacity-0 transition-opacity", activeTab === tab.id ? "opacity-100" : "group-hover:opacity-30")} />
                        </button>
                    ))}
                </aside>

                {/* Content */}
                <div className="flex-1 space-y-6">
                    {activeTab === 'profile' && (
                        <div className="bg-[#1e2329] border border-white/5 rounded-2xl p-8 space-y-8 animate-in fade-in slide-in-from-right-4">
                            <div className="flex items-center gap-6">
                                <div className="w-20 h-20 bg-binance-yellow/20 rounded-full flex items-center justify-center border-2 border-binance-yellow/30 text-binance-yellow">
                                    <User size={40} />
                                </div>
                                <div>
                                    <h3 className="text-xl font-black text-white">{user?.name || "Kullanıcı"}</h3>
                                    <p className="text-gray-500 text-xs font-mono uppercase tracking-widest mt-1">{user?.role || "MEMBER"}</p>
                                </div>
                            </div>

                            <div className="grid gap-6 max-w-md">
                                <div className="space-y-2">
                                    <label className="text-[10px] font-black text-gray-500 uppercase tracking-widest flex items-center gap-2">
                                        <Mail size={12} /> E-Posta Adresi
                                    </label>
                                    <input
                                        type="email"
                                        value={user?.email || ""}
                                        disabled
                                        className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-sm text-gray-400 cursor-not-allowed italic"
                                    />
                                </div>

                                <div className="space-y-2">
                                    <label className="text-[10px] font-black text-gray-500 uppercase tracking-widest flex items-center gap-2">
                                        Tam İsim
                                    </label>
                                    <input
                                        type="text"
                                        placeholder="Ad Soyad"
                                        defaultValue={user?.name}
                                        className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-sm text-white focus:border-binance-yellow outline-none transition-all"
                                    />
                                </div>

                                <button className="w-full bg-binance-yellow text-black py-4 rounded-xl font-black uppercase tracking-widest text-xs hover:bg-yellow-500 transition-all flex items-center justify-center gap-2">
                                    <Save size={16} /> Profili Kaydet
                                </button>
                            </div>
                        </div>
                    )}

                    {activeTab === 'security' && (
                        <div className="bg-[#1e2329] border border-white/5 rounded-2xl p-8 space-y-8 animate-in fade-in slide-in-from-right-4">
                            <h3 className="text-lg font-black text-white uppercase tracking-tight flex items-center gap-3">
                                <Shield className="text-green-400" /> Hesap Güvenliği
                            </h3>

                            <div className="space-y-4">
                                <div className="p-4 bg-white/5 border border-white/5 rounded-xl flex items-center justify-between">
                                    <div className="flex items-center gap-4">
                                        <div className="p-2 bg-green-500/10 rounded-lg text-green-400"><Fingerprint size={20} /></div>
                                        <div>
                                            <div className="text-sm font-bold text-white">İki Faktörlü Doğrulama (2FA)</div>
                                            <div className="text-[10px] text-gray-500 italic">Google Authenticator aktif değil.</div>
                                        </div>
                                    </div>
                                    <button className="px-4 py-2 bg-white/5 hover:bg-white/10 text-[10px] font-black uppercase tracking-widest text-white rounded-lg transition-all border border-white/5">Etkinleştir</button>
                                </div>
                            </div>
                        </div>
                    )}

                    {activeTab === 'billing' && (
                        <div className="flex flex-col items-center justify-center h-64 text-gray-500 gap-4">
                            <CreditCard size={48} className="opacity-20" />
                            <p className="text-xs font-black uppercase tracking-widest italic text-center">Abonelik planları ve ödeme geçmişi yakında.</p>
                        </div>
                    )}

                    {activeTab === 'activity' && (
                        <div className="flex flex-col items-center justify-center h-64 text-gray-500 gap-4">
                            <Activity size={48} className="opacity-20" />
                            <p className="text-xs font-black uppercase tracking-widest italic text-center">Son girişler ve güvenlik hareketleri listesi.</p>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
