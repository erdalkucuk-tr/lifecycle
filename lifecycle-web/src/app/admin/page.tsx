"use client";

import { useState, useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import {
    Shield, Server, Activity, Cpu, HardDrive, Zap,
    RefreshCw, Power, Trash2, Database, Terminal,
    AlertTriangle, CheckCircle, Clock, Play, Pause, AlertOctagon, Users
} from "lucide-react";
import { backend } from "@/services/backend";

import { Suspense } from "react";

function AdminPageContent() {
    const { user } = useAuth();
    const router = useRouter();
    const searchParams = useSearchParams();
    const activeTab = searchParams?.get('tab') || 'system';

    const [stats, setStats] = useState<any>({
        cpu: 12,
        ram: 45,
        disk: 28,
        uptime: "4d 12h 30m"
    });
    // ... [rest of the component logic stays exactly the same] ...
    const [services, setServices] = useState([
        { name: "Lifecycle Core", status: "online", version: "v3.0.1", uptime: "4d 12h" },
        { name: "Trading Engine", status: "online", version: "v2.1.0", uptime: "4d 12h" },
        { name: "Redis Cache", status: "online", version: "7.0.12", uptime: "15d 4h" },
        { name: "PostgreSQL", status: "online", version: "15.3", uptime: "15d 4h" },
    ]);
    const [loading, setLoading] = useState(false);
    const [actionLog, setActionLog] = useState<string[]>([]);
    const [termInput, setTermInput] = useState("");
    const [users, setUsers] = useState<any[]>([]);

    // Mock live stats update
    useEffect(() => {
        const interval = setInterval(() => {
            setStats((prev: any) => ({
                ...prev,
                cpu: Math.floor(Math.random() * 20) + 10,
                ram: Math.floor(Math.random() * 5) + 40,
            }));
        }, 3000);
        return () => clearInterval(interval);
    }, []);

    // Load users when tab is active
    useEffect(() => {
        if (activeTab === 'users') {
            setLoading(true);
            backend.get<any[]>('/api/v1/admin/users')
                .then((data: any[]) => {
                    // Normalize backend data to frontend structure
                    const formattedUsers = data.map((u: any) => ({
                        id: u.id,
                        name: u.name || "İsimsiz",
                        email: u.email,
                        role: u.role,
                        status: u.is_active ? "active" : "passive",
                        balance: 0, // Not available in basic list endpoint yet
                        lastLogin: new Date(u.created_at).toLocaleDateString(), // Using created_at as placeholder for now
                        created_at: u.created_at
                    }));
                    setUsers(formattedUsers);
                })
                .catch((err: any) => {
                    // console.error("Failed to load users:", err);

                    // Fallback to empty list or error state, don't revert to mock to avoid confusion
                    setUsers([]);
                })
                .finally(() => setLoading(false));
        }
    }, [activeTab]);

    const performSystemAction = async (action: string, label: string) => {
        setLoading(true);
        const timestamp = new Date().toLocaleTimeString();
        setActionLog(prev => [`[${timestamp}] ⏳ BAŞLATILIYOR: ${label}...`, ...prev]);

        try {
            await backend.post(`/api/v1/admin/system/${action}`);
            await new Promise(r => setTimeout(r, 1000));

            setActionLog(prev => [`[${new Date().toLocaleTimeString()}] ✅ BAŞARILI: ${label} tamamlandı.`, ...prev]);
        } catch (error: any) {
            setActionLog(prev => [`[${new Date().toLocaleTimeString()}] ❌ HATA: ${label} başarısız oldu.`, ...prev]);
        } finally {
            setLoading(false);
        }
    };

    if (user?.role !== "admin") {
        return (
            <div className="min-h-screen flex flex-col items-center justify-center text-red-500 gap-4 bg-[#16171B]">
                <Shield size={64} className="animate-pulse" />
                <div className="text-center">
                    <h1 className="text-2xl font-black uppercase tracking-widest">Yetkisiz Erişim</h1>
                    <p className="text-gray-500 mt-2 font-mono text-sm max-w-md mx-auto">
                        Bu alan (Sistem Yönetim Paneli) sadece yönetici yetkisine sahip personel içindir. Lütfen giriş yapınız.
                    </p>
                </div>
            </div>
        );
    }

    // --- Render Helpers ---

    const renderSystemControl = () => (
        <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
            {/* Metrics Grid */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {[
                    { label: "CPU Yükü", value: `${stats.cpu}%`, icon: Cpu, color: "text-blue-400", bg: "bg-blue-500/10" },
                    { label: "RAM Kullanımı", value: `${stats.ram}%`, icon: Activity, color: "text-purple-400", bg: "bg-purple-500/10" },
                    { label: "Disk Alanı", value: `${stats.disk}%`, icon: HardDrive, color: "text-yellow-400", bg: "bg-yellow-500/10" },
                    { label: "API Gecikme", value: "12ms", icon: Server, color: "text-green-400", bg: "bg-green-500/10" }
                ].map((m, i) => (
                    <div key={i} className="bg-[#16171B] p-5 rounded-2xl border border-white/5 hover:border-white/10 transition-colors group relative overflow-hidden">
                        <div className={`absolute top-0 right-0 p-20 ${m.bg} blur-3xl rounded-full opacity-20 -mr-10 -mt-10 group-hover:opacity-30 transition-opacity`} />
                        <div className="flex flex-col h-full justify-between relative z-10">
                            <div className={`p-3 w-fit rounded-xl ${m.bg} ${m.color} mb-3`}>
                                <m.icon size={20} />
                            </div>
                            <div>
                                <div className="text-3xl font-black tracking-tight">{m.value}</div>
                                <div className="text-xs text-gray-500 font-bold uppercase tracking-wider mt-1">{m.label}</div>
                            </div>
                        </div>
                    </div>
                ))}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* Control Center */}
                <div className="lg:col-span-2 space-y-6">
                    <div className="bg-[#16171B] rounded-2xl border border-white/5 overflow-hidden">
                        <div className="p-6 border-b border-white/5 bg-white/[0.02]">
                            <h2 className="text-lg font-bold flex items-center gap-2">
                                <Zap size={20} className="text-yellow-400" />
                                Hızlı İşlemler
                            </h2>
                        </div>
                        <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-4">
                            <button
                                onClick={() => performSystemAction('restart-bot', 'Bot Servisini Yeniden Başlat')}
                                disabled={loading}
                                className="p-5 flex items-start gap-4 bg-blue-500/5 hover:bg-blue-500/10 border border-blue-500/10 hover:border-blue-500/30 rounded-xl transition-all group text-left relative overflow-hidden"
                            >
                                <div className="p-3 bg-blue-500/10 text-blue-400 rounded-lg group-hover:scale-110 transition-transform">
                                    <RefreshCw size={24} className={loading ? 'animate-spin' : ''} />
                                </div>
                                <div>
                                    <h3 className="font-bold text-blue-100 group-hover:text-blue-400 transition-colors">Bot Yeniden Başlat</h3>
                                    <p className="text-xs text-blue-500/60 mt-1 leading-relaxed">Konfigürasyonları uygular ve bot döngüsünü sıfırlar.</p>
                                </div>
                            </button>

                            <button
                                onClick={() => performSystemAction('flush-redis', 'Önbellek Temizle')}
                                disabled={loading}
                                className="p-5 flex items-start gap-4 bg-purple-500/5 hover:bg-purple-500/10 border border-purple-500/10 hover:border-purple-500/30 rounded-xl transition-all group text-left relative overflow-hidden"
                            >
                                <div className="p-3 bg-purple-500/10 text-purple-400 rounded-lg group-hover:scale-110 transition-transform">
                                    <Database size={24} />
                                </div>
                                <div>
                                    <h3 className="font-bold text-purple-100 group-hover:text-purple-400 transition-colors">Önbellek Temizle</h3>
                                    <p className="text-xs text-purple-500/60 mt-1 leading-relaxed">Redis market verilerini ve geçici durumları siler.</p>
                                </div>
                            </button>

                            <button
                                onClick={() => performSystemAction('pause-trading', 'İşlemleri Duraklat')}
                                disabled={loading}
                                className="p-5 flex items-start gap-4 bg-yellow-500/5 hover:bg-yellow-500/10 border border-yellow-500/10 hover:border-yellow-500/30 rounded-xl transition-all group text-left relative overflow-hidden"
                            >
                                <div className="p-3 bg-yellow-500/10 text-yellow-500 rounded-lg group-hover:scale-110 transition-transform">
                                    <Pause size={24} />
                                </div>
                                <div>
                                    <h3 className="font-bold text-yellow-100 group-hover:text-yellow-400 transition-colors">İşlemleri Duraklat</h3>
                                    <p className="text-xs text-yellow-500/60 mt-1 leading-relaxed">Yeni pozisyon açılmasını geçici olarak engeller.</p>
                                </div>
                            </button>

                            <button
                                onClick={() => performSystemAction('shutdown', 'ACİL KAPATMA')}
                                disabled={loading}
                                className="p-5 flex items-start gap-4 bg-red-500/5 hover:bg-red-500/10 border border-red-500/10 hover:border-red-500/30 rounded-xl transition-all group text-left relative overflow-hidden col-span-1 md:col-span-2"
                            >
                                <div className="absolute inset-0 bg-red-500/5 translate-y-full group-hover:translate-y-0 transition-transform duration-300 pointer-events-none" />
                                <div className="p-3 bg-red-500/10 text-red-500 rounded-lg group-hover:scale-110 transition-transform z-10">
                                    <Power size={24} />
                                </div>
                                <div className="z-10">
                                    <h3 className="font-bold text-red-100 group-hover:text-red-400 transition-colors flex items-center gap-2">
                                        ACİL KAPATMA (KILL SWITCH)
                                        <AlertOctagon size={14} className="animate-pulse text-red-500" />
                                    </h3>
                                    <p className="text-xs text-red-500/60 mt-1 leading-relaxed">
                                        Bu işlem tüm botları durdurur, açık emirleri iptal eder ve sistemi güvenli moda alır. Geri alınamaz.
                                    </p>
                                </div>
                            </button>
                        </div>
                    </div>

                    <div className="bg-[#16171B] rounded-2xl border border-white/5 overflow-hidden flex flex-col h-[300px]">
                        <div className="p-4 border-b border-white/5 bg-black/20 flex items-center justify-between">
                            <h2 className="text-sm font-bold flex items-center gap-2 text-gray-400 uppercase tracking-wider">
                                <Terminal size={16} />
                                Sistem Terminali
                            </h2>
                            <div className="flex gap-1.5">
                                <div className="w-2.5 h-2.5 rounded-full bg-red-500/20 border border-red-500/50" />
                                <div className="w-2.5 h-2.5 rounded-full bg-yellow-500/20 border border-yellow-500/50" />
                                <div className="w-2.5 h-2.5 rounded-full bg-green-500/20 border border-green-500/50" />
                            </div>
                        </div>
                        <div className="flex-1 bg-black p-4 font-mono text-xs overflow-y-auto custom-scrollbar">
                            <div className="text-gray-500 mb-2">Welcome to Lifecycle OS Admin Terminal v3.0.1...</div>
                            {actionLog.map((log, i) => (
                                <div key={i} className="mb-1 break-words">
                                    <span className="text-blue-500 mr-2">➜</span>
                                    <span className={log.includes("HATA") ? "text-red-400" : log.includes("BAŞARILI") ? "text-green-400" : "text-gray-300"}>
                                        {log}
                                    </span>
                                </div>
                            ))}
                            <div className="flex items-center gap-2 mt-2 text-white/50">
                                <span className="text-green-500">root@lifecycle:~$</span>
                                <span className="animate-pulse">_</span>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Service Status Sidebar */}
                <div className="bg-[#16171B] rounded-2xl border border-white/5 p-6 h-fit">
                    <h2 className="text-lg font-bold mb-6 flex items-center gap-2">
                        <Activity size={20} className="text-blue-400" />
                        Servis Durumları
                    </h2>
                    <div className="space-y-4">
                        {services.map((service, idx) => (
                            <div key={idx} className="group flex items-center justify-between p-3.5 bg-black/20 hover:bg-white/5 rounded-xl border border-white/5 hover:border-white/10 transition-all">
                                <div className="flex items-center gap-3">
                                    <div className={`relative`}>
                                        <div className={`w-2.5 h-2.5 rounded-full ${service.status === 'online' ? 'bg-green-500 shadow-[0_0_8px_#22c55e]' : 'bg-red-500'}`} />
                                        {service.status === 'online' && <div className="absolute w-2.5 h-2.5 rounded-full bg-green-500 animate-ping opacity-75 top-0" />}
                                    </div>
                                    <div>
                                        <div className="font-bold text-sm text-gray-200 group-hover:text-white transition-colors">{service.name}</div>
                                        <div className="text-[10px] text-gray-500 font-mono tracking-tight">{service.version}</div>
                                    </div>
                                </div>
                                <div className="text-right">
                                    <div className="text-[10px] font-bold uppercase tracking-wider text-green-500 bg-green-500/10 px-2 py-0.5 rounded-md border border-green-500/20">{service.status}</div>
                                    <div className="text-[10px] text-gray-600 mt-1">{service.uptime}</div>
                                </div>
                            </div>
                        ))}
                    </div>

                    <div className="mt-8 pt-6 border-t border-white/5">
                        <h3 className="text-xs font-bold text-gray-500 uppercase tracking-widest mb-4">Sunucu Kaynakları</h3>
                        <div className="space-y-4">
                            <div>
                                <div className="flex justify-between text-xs mb-1.5">
                                    <span className="text-gray-400">Veritabanı</span>
                                    <span className="text-white font-mono">2.4 GB / 10 GB</span>
                                </div>
                                <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
                                    <div className="h-full bg-purple-500 w-[24%]" />
                                </div>
                            </div>
                            <div>
                                <div className="flex justify-between text-xs mb-1.5">
                                    <span className="text-gray-400">Redis Cache</span>
                                    <span className="text-white font-mono">128 MB / 512 MB</span>
                                </div>
                                <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
                                    <div className="h-full bg-yellow-500 w-[25%]" />
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );

    const renderDeveloperTools = () => (
        <div className="animate-in fade-in slide-in-from-bottom-4 duration-500 space-y-6">
            <div className="bg-[#16171B] rounded-2xl border border-white/5 p-6">
                <h2 className="text-lg font-bold flex items-center gap-2 mb-4 text-white">
                    <Terminal size={20} className="text-purple-400" />
                    Geliştirici Araçları & Diyagnostik
                </h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {/* Check Connectivity */}
                    <div className="p-4 bg-white/5 rounded-xl border border-white/5 flex items-center justify-between">
                        <div>
                            <h3 className="font-bold text-white text-sm">Bağlantı Kontrolü</h3>
                            <p className="text-xs text-gray-500 mt-1">Backend API durumunu test et.</p>
                        </div>
                        <button
                            onClick={async () => {
                                const start = Date.now();
                                try {
                                    await fetch('/api/health'); // Assuming health endpoint or simple fetch
                                    const ping = Date.now() - start;
                                    alert(`Bağlantı Başarılı! Ping: ${ping}ms`);
                                } catch (e) {
                                    alert("Bağlantı Hatası!");
                                }
                            }}
                            className="px-3 py-1.5 bg-green-500/10 text-green-500 hover:bg-green-500/20 rounded-lg text-xs font-bold transition-colors"
                        >
                            Test Et
                        </button>
                    </div>

                    {/* Clear Local Storage */}
                    <div className="p-4 bg-white/5 rounded-xl border border-white/5 flex items-center justify-between">
                        <div>
                            <h3 className="font-bold text-white text-sm">Yerel Belleği Temizle</h3>
                            <p className="text-xs text-gray-500 mt-1">Tarayıcı önbelleğini sıfırla.</p>
                        </div>
                        <button
                            onClick={() => {
                                if (confirm('Tüm yerel ayarlar ve oturum verileri silinecek. Onaylıyor musunuz?')) {
                                    localStorage.clear();
                                    window.location.reload();
                                }
                            }}
                            className="px-3 py-1.5 bg-red-500/10 text-red-500 hover:bg-red-500/20 rounded-lg text-xs font-bold transition-colors"
                        >
                            Temizle
                        </button>
                    </div>
                </div>
            </div>
            {/* Add more panels here */}
            <div className="bg-[#16171B] rounded-2xl border border-white/5 p-6">
                <h2 className="text-lg font-bold flex items-center gap-2 mb-4 text-white">
                    <Server size={20} className="text-blue-400" />
                    Ortam Değişkenleri (Client-Side)
                </h2>
                <div className="p-4 bg-black/30 rounded-xl font-mono text-xs text-gray-400 overflow-x-auto">
                    <pre>NODE_ENV: {process.env.NODE_ENV}</pre>
                </div>
            </div>
        </div>
    );

    const renderUserManagement = () => (
        <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
            <div className="flex justify-between items-center bg-[#16171B] p-4 rounded-xl border border-white/5">
                <h2 className="text-lg font-bold flex items-center gap-2 text-white">
                    <Users size={20} className="text-blue-400" />
                    Kullanıcı Havuzu
                </h2>
                <button className="px-4 py-2 bg-blue-500/10 hover:bg-blue-500/20 text-blue-400 text-xs font-bold uppercase tracking-wider rounded-lg transition-colors border border-blue-500/20">
                    + Yeni Kullanıcı
                </button>
            </div>

            <div className="bg-[#16171B] rounded-2xl border border-white/5 overflow-hidden">
                <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm text-gray-400">
                        <thead className="bg-white/[0.02] text-xs uppercase font-bold text-gray-500 border-b border-white/5">
                            <tr>
                                <th className="px-6 py-4">Kullanıcı</th>
                                <th className="px-6 py-4">Rol</th>
                                <th className="px-6 py-4">Durum</th>
                                <th className="px-6 py-4 text-right">Bakiye (USDT)</th>
                                <th className="px-6 py-4 text-right">Son Giriş</th>
                                <th className="px-6 py-4 text-right">İşlemler</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-white/5">
                            {loading && users.length === 0 ? (
                                <tr>
                                    <td colSpan={6} className="px-6 py-8 text-center text-gray-500 animate-pulse">
                                        Veriler yükleniyor...
                                    </td>
                                </tr>
                            ) : users.map((user) => (
                                <tr key={user.id} className="hover:bg-white/[0.02] transition-colors group">
                                    <td className="px-6 py-4">
                                        <div className="flex items-center gap-3">
                                            <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-blue-500/20 to-purple-500/20 flex items-center justify-center text-xs font-bold text-white border border-white/10">
                                                {user.name.charAt(0)}
                                            </div>
                                            <div>
                                                <div className="font-bold text-white">{user.name}</div>
                                                <div className="text-xs text-gray-500 font-mono">{user.email}</div>
                                            </div>
                                        </div>
                                    </td>
                                    <td className="px-6 py-4">
                                        <span className={`inline-flex items-center px-2 py-1 rounded-md text-[10px] font-bold uppercase tracking-wider ${user.role === 'admin' ? 'bg-red-500/10 text-red-400 border border-red-500/20' :
                                            user.role === 'bot' ? 'bg-purple-500/10 text-purple-400 border border-purple-500/20' :
                                                'bg-blue-500/10 text-blue-400 border border-blue-500/20'
                                            }`}>
                                            {user.role}
                                        </span>
                                    </td>
                                    <td className="px-6 py-4">
                                        <span className={`flex items-center gap-1.5 text-xs font-bold ${user.status === 'active' ? 'text-green-400' : 'text-gray-500'
                                            }`}>
                                            <div className={`w-1.5 h-1.5 rounded-full ${user.status === 'active' ? 'bg-green-500 animate-pulse' : 'bg-gray-500'}`} />
                                            {user.status === 'active' ? 'Aktif' : 'Pasif'}
                                        </span>
                                    </td>
                                    <td className="px-6 py-4 text-right font-mono text-white">
                                        ${user.balance.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                                    </td>
                                    <td className="px-6 py-4 text-right text-xs text-gray-500 font-mono">
                                        {user.lastLogin}
                                    </td>
                                    <td className="px-6 py-4 text-right">
                                        <div className="flex items-center justify-end gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                                            <button className="p-2 hover:bg-white/10 rounded-lg text-gray-400 hover:text-white transition-colors" title="Profili Görüntüle">
                                                <Activity size={16} />
                                            </button>
                                            <button className="p-2 hover:bg-white/10 rounded-lg text-gray-400 hover:text-white transition-colors" title="Düzenle">
                                                <Terminal size={16} />
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );

    return (
        <div className="min-h-screen bg-[#0d0e12] text-white p-6 md:p-8 font-sans">
            <div className="max-w-[1600px] mx-auto space-y-8">
                {/* Header */}
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 pb-6 border-b border-white/5">
                    <div>
                        <div className="flex items-center gap-3 mb-2">
                            <div className="w-12 h-12 bg-red-500/10 rounded-2xl flex items-center justify-center border border-red-500/20 shadow-[0_0_30px_rgba(239,68,68,0.1)]">
                                <Shield className="text-red-500" size={24} />
                            </div>
                            <div>
                                <h1 className="text-3xl font-black tracking-tight text-white leading-none">SİSTEM KONTROL</h1>
                                <p className="text-xs text-red-400 font-bold uppercase tracking-[0.2em] mt-1">Yönetici Paneli v3.0</p>
                            </div>
                        </div>
                    </div>

                    <div className="flex items-center gap-4 bg-[#16171B] p-2 rounded-xl border border-white/5">
                        <div className="flex items-center gap-3 px-4 py-2 bg-green-500/10 text-green-400 rounded-lg border border-green-500/10">
                            <div className="relative">
                                <div className="w-2 h-2 bg-green-500 rounded-full animate-ping absolute" />
                                <div className="w-2 h-2 bg-green-500 rounded-full relative" />
                            </div>
                            <span className="text-xs font-black uppercase tracking-widest">Sistem Nominal</span>
                        </div>
                        <div className="h-8 w-px bg-white/10" />
                        <div className="px-2">
                            <div className="text-[10px] text-gray-500 uppercase tracking-wider font-bold">Uptime</div>
                            <div className="text-sm font-mono text-white font-bold">{stats.uptime}</div>
                        </div>
                    </div>
                </div>

                {/* Tags Navigation */}
                <div className="flex items-center gap-2 overflow-x-auto pb-2">
                    {[
                        { id: 'system', label: 'Sistem Kontrol', icon: Shield },
                        { id: 'users', label: 'Kullanıcı Yönetimi', icon: Users },
                        { id: 'dev', label: 'Geliştirici Araçları', icon: Terminal },
                    ].map((tab, idx) => (
                        <button key={tab.id}
                            onClick={() => {
                                // Use router.replace to update URL without refreshing the page,
                                // triggering a re-render with new standard search params.
                                router.replace(`/admin?tab=${tab.id}`);
                            }}
                            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl border text-xs font-bold uppercase tracking-wider transition-all ${activeTab === tab.id
                                ? 'bg-white text-black border-white shadow-lg'
                                : 'bg-[#16171B] text-gray-500 border-white/5 hover:bg-white/5 hover:text-white'
                                }`}
                        >
                            <tab.icon size={14} />
                            {tab.label}
                        </button>
                    ))}
                </div>

                {activeTab === 'system' && renderSystemControl()}
                {activeTab === 'dev' && renderDeveloperTools()}
                {activeTab === 'users' && renderUserManagement()}

            </div>
        </div>
    );
}

export default function AdminPage() {
    return (
        <Suspense fallback={
            <div className="min-h-screen bg-[#0d0e12] flex items-center justify-center">
                <Spinner className="w-8 h-8 text-binance-yellow animate-spin" />
            </div>
        }>
            <AdminPageContent />
        </Suspense>
    );
}

function Spinner({ className }: { className?: string }) {
    return (
        <svg
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            className={className}
        >
            <path d="M21 12a9 9 0 1 1-6.219-8.56" />
        </svg>
    )
}

