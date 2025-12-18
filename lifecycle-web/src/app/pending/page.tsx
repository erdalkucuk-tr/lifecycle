"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { Clock, LogOut, RefreshCw, Mail, CheckCircle } from "lucide-react";

export default function PendingApprovalPage() {
    const router = useRouter();
    const { user, isAuthenticated, isLoading, logout, refreshUser } = useAuth();

    const { dataVersion } = useStore();

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            router.push("/login");
        }
        // If user is approved, redirect to dashboard
        if (!isLoading && isAuthenticated && user?.is_approved) {
            router.push("/");
        }
    }, [isAuthenticated, isLoading, user, router]);

    // Auto-refresh user status on socket event
    useEffect(() => {
        if (refreshUser) {
            refreshUser();
        }
    }, [dataVersion, refreshUser]);

    if (isLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <div className="animate-pulse">
                    <Clock size={48} className="text-binance-yellow" />
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black flex items-center justify-center p-4">
            <div className="max-w-md w-full">
                {/* Card */}
                <div className="bg-binance-gray/50 rounded-2xl border border-binance-gray p-8 text-center">
                    {/* Icon */}
                    <div className="w-20 h-20 bg-binance-yellow/10 rounded-full flex items-center justify-center mx-auto mb-6">
                        <Clock size={40} className="text-binance-yellow" />
                    </div>

                    {/* Title */}
                    <h1 className="text-2xl font-bold text-white mb-2">Onay Bekleniyor</h1>
                    <p className="text-gray-400 mb-6">
                        Hesabınız Super Admin onayı bekliyor. Onaylandığında sisteme erişebileceksiniz.
                    </p>

                    {/* User Info */}
                    <div className="bg-binance-black/50 rounded-xl p-4 mb-6">
                        <div className="flex items-center justify-center space-x-3 mb-3">
                            <Mail size={18} className="text-gray-400" />
                            <span className="text-white">{user?.email}</span>
                        </div>
                        {user?.name && (
                            <p className="text-gray-500 text-sm">{user.name}</p>
                        )}
                    </div>

                    {/* Status */}
                    <div className="flex items-center justify-center space-x-2 text-binance-yellow mb-6">
                        <RefreshCw size={16} className="animate-spin" />
                        <span className="text-sm">Durum otomatik kontrol ediliyor...</span>
                    </div>

                    {/* Instructions */}
                    <div className="bg-binance-black/30 rounded-xl p-4 text-left mb-6">
                        <h3 className="text-sm font-semibold text-white mb-2">Ne Yapmalı?</h3>
                        <ul className="space-y-2 text-xs text-gray-400">
                            <li className="flex items-start space-x-2">
                                <CheckCircle size={14} className="text-trade-green mt-0.5 flex-shrink-0" />
                                <span>Super Admin hesabınızı onaylayana kadar bekleyin</span>
                            </li>
                            <li className="flex items-start space-x-2">
                                <CheckCircle size={14} className="text-trade-green mt-0.5 flex-shrink-0" />
                                <span>Onaylandığınızda bu sayfa otomatik olarak yönlendirilecek</span>
                            </li>
                            <li className="flex items-start space-x-2">
                                <CheckCircle size={14} className="text-trade-green mt-0.5 flex-shrink-0" />
                                <span>Acil durumlar için: superadmin@lifecycle.tr</span>
                            </li>
                        </ul>
                    </div>

                    {/* Actions */}
                    <div className="space-y-3">
                        <button
                            onClick={() => refreshUser && refreshUser()}
                            className="w-full py-3 bg-binance-yellow hover:bg-binance-yellow/90 text-black font-semibold rounded-lg transition-all flex items-center justify-center space-x-2"
                        >
                            <RefreshCw size={18} />
                            <span>Durumu Kontrol Et</span>
                        </button>

                        <button
                            onClick={() => {
                                logout();
                                router.push("/login");
                            }}
                            className="w-full py-3 bg-transparent border border-binance-gray hover:border-trade-red text-gray-300 hover:text-trade-red font-medium rounded-lg transition-all flex items-center justify-center space-x-2"
                        >
                            <LogOut size={18} />
                            <span>Çıkış Yap</span>
                        </button>
                    </div>
                </div>

                {/* Footer */}
                <p className="text-center text-gray-600 text-xs mt-6">
                    Kayıt tarihi: {user?.created_at ? new Date(user.created_at).toLocaleDateString('tr-TR') : 'N/A'}
                </p>
            </div>
        </div>
    );
}
