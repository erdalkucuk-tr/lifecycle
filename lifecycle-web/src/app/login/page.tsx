"use client";

import { useState } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import { useRouter } from "next/navigation";
import { Eye, EyeOff, Lock, Mail, User, Zap, AlertCircle, Loader2, Clock, Crown, Wifi, WifiOff } from "lucide-react";

export default function LoginPage() {
    const { login, register, isLoading, isApproved } = useAuth();
    const { isConnected } = useStore();
    const router = useRouter();

    const [mode, setMode] = useState<"login" | "register">("login");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [name, setName] = useState("");
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState("");
    const [submitting, setSubmitting] = useState(false);
    const [registrationSuccess, setRegistrationSuccess] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setSubmitting(true);

        try {
            if (mode === "login") {
                const result = await login(email, password);
                // All users go to dashboard (including SUPER_ADMIN)
                router.push("/dashboard");
            } else {
                await register(email, password, name);
                // After registration, user is logged in but NOT approved
                // Redirect to pending page
                setRegistrationSuccess(true);
                router.push("/pending");
            }
        } catch (e: any) {
            setError(e.message || "An error occurred");
        } finally {
            setSubmitting(false);
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-binance-black px-4">
            {/* Background Effects */}
            <div className="fixed inset-0 overflow-hidden pointer-events-none">
                <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-binance-yellow/5 rounded-full blur-3xl" />
                <div className="absolute bottom-1/4 right-1/4 w-80 h-80 bg-trade-green/5 rounded-full blur-3xl" />
            </div>

            <div className="w-full max-w-md z-10">
                {/* Logo */}
                <div className="text-center mb-8">
                    <div className="inline-flex items-center justify-center mb-4">
                        <div className="w-16 h-16 bg-binance-yellow/10 rounded-2xl flex items-center justify-center border border-binance-yellow/20">
                            <Zap className="w-8 h-8 text-binance-yellow" />
                        </div>
                    </div>
                    <h1 className="text-3xl font-bold text-white tracking-tight">
                        LIFECYCLE<span className="text-binance-yellow">.TR</span>
                    </h1>
                    <p className="text-gray-500 text-sm mt-2">
                        Kurumsal Varlık Yönetim Ekosistemi
                    </p>
                </div>

                {/* Card */}
                <div className="bg-binance-gray/50 backdrop-blur-xl rounded-2xl border border-binance-gray p-8 shadow-2xl">
                    {/* Tab Switcher */}
                    <div className="flex mb-6 bg-binance-black/50 rounded-lg p-1">
                        <button
                            type="button"
                            onClick={() => setMode("login")}
                            className={`flex-1 py-2.5 text-sm font-medium rounded-md transition-all ${mode === "login"
                                ? "bg-binance-yellow text-black"
                                : "text-gray-400 hover:text-white"
                                }`}
                        >
                            Giriş Yap
                        </button>
                        <button
                            type="button"
                            onClick={() => setMode("register")}
                            className={`flex-1 py-2.5 text-sm font-medium rounded-md transition-all ${mode === "register"
                                ? "bg-binance-yellow text-black"
                                : "text-gray-400 hover:text-white"
                                }`}
                        >
                            Kayıt Ol
                        </button>
                    </div>

                    {/* Error Message */}
                    {error && (
                        <div className="mb-4 p-3 bg-trade-red/10 border border-trade-red/30 rounded-lg flex items-center text-sm text-trade-red">
                            <AlertCircle className="w-4 h-4 mr-2 flex-shrink-0" />
                            {error}
                        </div>
                    )}

                    {/* Form */}
                    <form onSubmit={handleSubmit} className="space-y-4">
                        {/* Name Field (Register only) */}
                        {mode === "register" && (
                            <div>
                                <label className="block text-xs text-gray-400 mb-1.5 uppercase tracking-wider">
                                    Ad Soyad
                                </label>
                                <div className="relative">
                                    <User className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                                    <input
                                        type="text"
                                        value={name}
                                        onChange={(e) => setName(e.target.value)}
                                        placeholder="John Doe"
                                        className="w-full bg-binance-black/50 border border-binance-gray rounded-lg pl-10 pr-4 py-3 text-white placeholder-gray-600 focus:border-binance-yellow focus:outline-none focus:ring-1 focus:ring-binance-yellow/50 transition-all"
                                    />
                                </div>
                            </div>
                        )}

                        {/* Email Field */}
                        <div>
                            <label className="block text-xs text-gray-400 mb-1.5 uppercase tracking-wider">
                                E-posta
                            </label>
                            <div className="relative">
                                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                                <input
                                    type="email"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    placeholder="ornek@lifecycle.tr"
                                    required
                                    className="w-full bg-binance-black/50 border border-binance-gray rounded-lg pl-10 pr-4 py-3 text-white placeholder-gray-600 focus:border-binance-yellow focus:outline-none focus:ring-1 focus:ring-binance-yellow/50 transition-all"
                                />
                            </div>
                        </div>

                        {/* Password Field */}
                        <div>
                            <label className="block text-xs text-gray-400 mb-1.5 uppercase tracking-wider">
                                Şifre
                            </label>
                            <div className="relative">
                                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                                <input
                                    type={showPassword ? "text" : "password"}
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    placeholder="••••••••"
                                    required
                                    minLength={8}
                                    className="w-full bg-binance-black/50 border border-binance-gray rounded-lg pl-10 pr-12 py-3 text-white placeholder-gray-600 focus:border-binance-yellow focus:outline-none focus:ring-1 focus:ring-binance-yellow/50 transition-all"
                                />
                                <button
                                    type="button"
                                    onClick={() => setShowPassword(!showPassword)}
                                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300 transition-colors"
                                >
                                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                                </button>
                            </div>
                            {mode === "register" && (
                                <p className="text-xs text-gray-500 mt-1.5">
                                    En az 8 karakter olmalı
                                </p>
                            )}
                        </div>

                        {/* Submit Button */}
                        <button
                            type="submit"
                            disabled={submitting || isLoading}
                            className="w-full bg-binance-yellow hover:bg-binance-yellow/90 text-black font-semibold py-3 rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2 mt-6"
                        >
                            {submitting ? (
                                <>
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                    <span>Yükleniyor...</span>
                                </>
                            ) : (
                                <span>{mode === "login" ? "Giriş Yap" : "Kayıt Ol"}</span>
                            )}
                        </button>
                    </form>

                    {/* Demo Credentials (Development Only) */}
                    {mode === "login" && (
                        <div className="mt-6 pt-6 border-t border-binance-gray">
                            <p className="text-xs text-gray-500 text-center mb-3">Demo Hesapları</p>

                            {/* SUPER_ADMIN */}
                            <div className="bg-purple-500/10 border border-purple-500/20 rounded-lg p-3 text-xs font-mono mb-2">
                                <div className="flex items-center text-purple-400 mb-1">
                                    <Crown size={12} className="mr-1" />
                                    <span className="font-semibold">SUPER_ADMIN</span>
                                </div>
                                <p className="text-gray-400">
                                    <span className="text-gray-500">Email:</span> superadmin@lifecycle.tr
                                </p>
                                <p className="text-gray-400">
                                    <span className="text-gray-500">Şifre:</span> lifecycle2024!
                                </p>
                            </div>

                            {/* ADMIN */}
                            <div className="bg-binance-black/50 rounded-lg p-3 text-xs font-mono">
                                <div className="flex items-center text-binance-yellow mb-1">
                                    <span className="font-semibold">ADMIN</span>
                                </div>
                                <p className="text-gray-400">
                                    <span className="text-gray-500">Email:</span> admin@lifecycle.tr
                                </p>
                                <p className="text-gray-400">
                                    <span className="text-gray-500">Şifre:</span> lifecycle2024!
                                </p>
                            </div>
                        </div>
                    )}

                    {/* Registration Notice */}
                    {mode === "register" && (
                        <div className="mt-6 pt-6 border-t border-binance-gray">
                            <div className="flex items-start space-x-2 text-xs text-gray-500">
                                <Clock size={14} className="mt-0.5 flex-shrink-0" />
                                <p>
                                    Kayıt olduktan sonra hesabınız <span className="text-purple-400">Super Admin</span> onayı
                                    bekleyecektir. Onaylanana kadar sisteme erişemezsiniz.
                                </p>
                            </div>
                        </div>
                    )}
                </div>

                {/* Footer */}
                <p className="text-center text-gray-600 text-xs mt-6">
                    © 2024 Lifecycle.tr - Tüm hakları saklıdır.
                </p>
            </div>
        </div>
    );
}
