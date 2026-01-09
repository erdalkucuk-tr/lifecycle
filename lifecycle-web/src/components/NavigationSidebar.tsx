"use client";

import { useState } from "react";
import { useRouter, usePathname, useSearchParams } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import {
    Zap, Shield, Crown, Terminal as TerminalIcon,
    ScrollText, Sliders, Settings,
    X, ChevronDown, Users,
    Coins, LineChart, Building2, LogOut, Globe, History, LayoutDashboard
} from "lucide-react";

// Menu Categories - Dashboard at top, then organized sections
const MENU_CATEGORIES = [
    {
        id: "overview",
        label: "Genel Bakış",
        items: [
            { id: "dashboard", label: "Dashboard", subLabel: "Ana Kontrol Paneli", icon: LayoutDashboard, href: "/dashboard", activeColor: "text-binance-yellow" },
        ]
    },
    {
        id: "main",
        label: "İşlem Terminalleri",
        items: [
            { id: "spot", label: "Spot Terminal", subLabel: "Klasik Alım Satım", icon: Coins, href: "/trade/spot", activeColor: "text-binance-yellow" },
            { id: "futures", label: "Vadeli Terminal", subLabel: "Manuel & Kaldıraç", icon: LineChart, href: "/trade/futures", activeColor: "text-trade-red" },
            { id: "wallet", label: "Cüzdan", subLabel: "Varlıklarım", icon: Crown, href: "/finance", activeColor: "text-trade-green" },
            { id: "history", label: "Geçmiş İşlemler", subLabel: "İşlem Kayıtları", icon: History, href: "/dashboard/history", activeColor: "text-purple-400" },
        ]
    },
    {
        id: "management",
        label: "Yönetim & Ayarlar",
        items: [
            { id: "admin", label: "Yönetim Paneli", subLabel: "Sistem & Kullanıcılar", icon: Shield, href: "/admin", activeColor: "text-red-500", adminOnly: true },
            { id: "logs", label: "Loglar", subLabel: "Tüm Sistem Kayıtları", icon: ScrollText, href: "/dashboard/logs", activeColor: "text-purple-400", adminOnly: true },
            { id: "settings", label: "Ayarlar", subLabel: "Konfigürasyon", icon: Settings, href: "/dashboard/settings/markets", activeColor: "text-blue-400" },
        ]
    }
];

const InnerNavigationSidebar = ({ mobileOpen, setMobileOpen }: { mobileOpen?: boolean, setMobileOpen?: (open: boolean) => void }) => {
    const { user, logout } = useAuth();
    const router = useRouter();
    const pathname = usePathname();
    const searchParams = useSearchParams();
    const [expandedCategories, setExpandedCategories] = useState<string[]>(["overview", "automation", "main", "management"]);

    const toggleCategory = (categoryId: string) => {
        setExpandedCategories(prev =>
            prev.includes(categoryId)
                ? prev.filter(id => id !== categoryId)
                : [...prev, categoryId]
        );
    };

    const isItemActive = (item: any) => {
        const [itemPath, itemQuery] = item.href.split('?');

        // Exact Path Match Requirement for Dashboard Sub-routes
        if (itemPath.startsWith('/dashboard/settings/')) {
            return pathname === itemPath;
        }

        if (pathname !== itemPath) return false;

        // Query Param Check
        if (itemQuery) {
            const params = new URLSearchParams(itemQuery);
            const targetTab = params.get('tab');
            const currentTab = searchParams.get('tab');
            if (targetTab && currentTab !== targetTab) return false;
            // Strict: if item has query, page must have query
            if (!currentTab && targetTab) return false;
        } else {
            // If item has no query (e.g. /admin), but page has query (/admin?tab=users), 
            // /admin item should NOT be active if there is another item for that query.
            if (pathname === '/admin' && searchParams.get('tab')) return false;
        }

        return true;
    };

    const content = (
        <>
            {/* Logo Area */}
            <div className="p-6 border-b border-white/5 flex justify-between items-center text-white">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-binance-yellow rounded-xl flex items-center justify-center shadow-[0_0_20px_rgba(243,186,47,0.2)]">
                        <Zap className="w-6 h-6 text-black" />
                    </div>
                    <div>
                        <h1 className="text-lg font-black tracking-tight uppercase leading-none">Lifecycle</h1>
                        <p className="text-[10px] text-gray-500 font-mono tracking-[0.2em] uppercase mt-1">Sovereign OS</p>
                    </div>
                </div>
                {mobileOpen && setMobileOpen && (
                    <button onClick={() => setMobileOpen(false)} className="lg:hidden text-gray-500 hover:text-white">
                        <X size={24} />
                    </button>
                )}
            </div>

            {/* Navigation */}
            <nav className="flex-1 overflow-y-auto overflow-x-hidden p-4 space-y-1 custom-scrollbar">
                {MENU_CATEGORIES.map((category) => {
                    // Check if category has any visible items for this user
                    const visibleItems = category.items.filter(item => !item.adminOnly || user?.role === "admin");
                    if (visibleItems.length === 0) return null;

                    const hasActiveItem = category.items.some(item => isItemActive(item));
                    const isExpanded = expandedCategories.includes(category.id);

                    return (
                        <div key={category.id} className="mb-4">
                            {/* Category Header */}
                            <button
                                onClick={() => toggleCategory(category.id)}
                                className={`w-full flex items-center justify-between px-4 py-2 text-[11px] font-bold uppercase tracking-wider transition-all duration-200 group ${hasActiveItem ? 'text-binance-yellow' : 'text-gray-500 hover:text-gray-300'
                                    }`}
                            >
                                <span>{category.label}</span>
                                <ChevronDown
                                    size={14}
                                    className={`transition-transform duration-300 ${isExpanded ? 'rotate-180' : ''} opacity-50 group-hover:opacity-100`}
                                />
                            </button>

                            {/* Category Items */}
                            <div className={`space-y-1 mt-1 transition-all duration-300 ease-in-out overflow-hidden ${isExpanded ? 'max-h-[500px] opacity-100' : 'max-h-0 opacity-0'}`}>
                                {visibleItems.map((item) => {
                                    const active = isItemActive(item);

                                    return (
                                        <button
                                            key={item.id}
                                            onClick={() => {
                                                router.push(item.href);
                                                if (setMobileOpen) setMobileOpen(false);
                                            }}
                                            className={`relative w-full flex items-center gap-3 px-4 py-3 mx-1 w-[calc(100%-8px)] rounded-xl transition-all duration-200 group overflow-hidden ${active
                                                ? 'bg-gradient-to-r from-binance-yellow/10 to-transparent text-white shadow-sm ring-1 ring-white/5'
                                                : 'text-gray-400 hover:bg-white/5 hover:text-gray-200'
                                                }`}
                                        >
                                            {/* Active Indicator Bar */}
                                            {active && (
                                                <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-binance-yellow rounded-r-full shadow-[0_0_10px_#FCD535]" />
                                            )}

                                            <div className={`p-1.5 rounded-lg transition-colors duration-200 ${active ? 'bg-binance-yellow/20 text-binance-yellow' : 'bg-transparent text-gray-500 group-hover:text-gray-300'
                                                }`}>
                                                <item.icon size={18} strokeWidth={active ? 2.5 : 2} />
                                            </div>

                                            <div className="text-left flex-1 min-w-0">
                                                <div className={`text-[13px] font-medium leading-tight transition-colors ${active ? 'text-binance-yellow font-bold' : 'text-gray-300 group-hover:text-white'
                                                    }`}>
                                                    {item.label}
                                                </div>
                                            </div>

                                            {/* Active Glow Effect */}
                                            {active && (
                                                <div className="absolute inset-0 bg-binance-yellow/5 rounded-xl pointer-events-none" />
                                            )}
                                        </button>
                                    );
                                })}
                            </div>
                        </div>
                    );
                })}

                {/* Logout/Login - Inside nav, after menu items */}
                <div className="mt-4 pt-4 border-t border-white/5">
                    {user ? (
                        <button
                            onClick={logout}
                            className="w-full flex items-center gap-3 px-4 py-3 mx-1 w-[calc(100%-8px)] rounded-xl text-gray-400 hover:bg-trade-red/10 hover:text-trade-red transition-all group"
                        >
                            <div className="p-1.5 rounded-lg bg-transparent text-gray-500 group-hover:text-trade-red transition-colors">
                                <LogOut size={18} strokeWidth={2} />
                            </div>
                            <span className="text-[13px] font-medium">Çıkış Yap</span>
                        </button>
                    ) : (
                        <button
                            onClick={() => router.push("/login")}
                            className="w-full flex items-center gap-3 px-4 py-3 mx-1 w-[calc(100%-8px)] rounded-xl text-gray-400 hover:bg-binance-yellow/10 hover:text-binance-yellow transition-all group"
                        >
                            <div className="p-1.5 rounded-lg bg-transparent text-gray-500 group-hover:text-binance-yellow transition-colors">
                                <Shield size={18} strokeWidth={2} />
                            </div>
                            <span className="text-[13px] font-medium">Giriş Yap / Kayıt</span>
                        </button>
                    )}
                </div>
            </nav>
        </>
    );

    return (
        <>
            {/* Mobile Overlay */}
            <div
                className={`fixed inset-0 z-40 bg-black/80 lg:hidden transition-opacity duration-300 ${mobileOpen ? 'opacity-100 pointer-events-auto' : 'opacity-0 pointer-events-none'}`}
                onClick={() => setMobileOpen?.(false)}
            />

            {/* Sidebar Container */}
            <aside className={`fixed top-0 left-0 z-50 h-screen w-64 bg-[#0B0E11] border-r border-white/5 flex flex-col transition-transform duration-300 ease-out transform lg:translate-x-0 ${mobileOpen ? 'translate-x-0' : '-translate-x-full'}`}>
                {content}
            </aside>
        </>
    );
}

import { Suspense } from 'react';

export default function NavigationSidebar(props: { mobileOpen?: boolean, setMobileOpen?: (open: boolean) => void }) {
    return (
        <Suspense fallback={<div className="w-64 bg-[#0B0E11] border-r border-white/5 h-screen" />}>
            <InnerNavigationSidebar {...props} />
        </Suspense>
    );
}
