"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useStore } from "@/store/useStore";
import {
    Zap, Shield, TrendingUp, Bot, BarChart3, Globe,
    Check, ArrowRight, Play, Star, Users, Clock,
    ChevronRight, Sparkles, Lock, Cpu, Layers
} from "lucide-react";
import { ENDPOINTS } from "@/utils/endpoints";

// Redirect authenticated users away from landing page
function useAuthRedirect() {
    const router = useRouter();
    const { user, isAuthenticated, isLoading } = useAuth();

    useEffect(() => {
        if (!isLoading && isAuthenticated && user) {
            // All users go to dashboard (including SUPER_ADMIN)
            router.replace("/dashboard");
        }
    }, [isAuthenticated, isLoading, user, router]);

    return { isLoading, isAuthenticated };
}

const FEATURES = [
    {
        icon: Bot,
        title: "Otonom Hedge Fund",
        description: "AI destekli 7/24 çalışan tam otomatik trading sistemi"
    },
    {
        icon: BarChart3,
        title: "Grid & DCA Botları",
        description: "Profesyonel grid trading ve maliyet ortalaması stratejileri"
    },
    {
        icon: Globe,
        title: "Cross-Exchange Arbitraj",
        description: "Borsalar arası fiyat farklarından otomatik kazanç"
    },
    {
        icon: Shield,
        title: "Akıllı Risk Yönetimi",
        description: "ATR bazlı dinamik stop-loss ve take-profit"
    },
    {
        icon: Users,
        title: "Copy Trading",
        description: "Başarılı trader'ları takip et, karlarını kopyala"
    },
    {
        icon: Layers,
        title: "DeFi Entegrasyonu",
        description: "Uniswap, PancakeSwap ve yield farming desteği"
    }
];

const PRICING_PLANS = [
    {
        name: "Başlangıç",
        price: "0",
        period: "Ücretsiz",
        description: "Kripto dünyasına ilk adım",
        features: [
            "Günde 5 sinyal",
            "1 trading pair",
            "Temel analiz araçları",
            "Topluluk desteği",
            "Demo mod"
        ],
        cta: "Ücretsiz Başla",
        popular: false,
        gradient: "from-gray-800 to-gray-900"
    },
    {
        name: "Pro Trader",
        price: "99",
        period: "/ay",
        description: "Aktif trader'lar için",
        features: [
            "Sınırsız sinyal",
            "50 trading pair",
            "Grid & DCA Botları",
            "AI analiz ve tahminler",
            "Telegram bildirimleri",
            "7/24 destek",
            "Arbitraj scanner"
        ],
        cta: "Pro'ya Geç",
        popular: true,
        gradient: "from-yellow-600 to-amber-700"
    },
    {
        name: "Kurumsal",
        price: "499",
        period: "/ay",
        description: "Profesyonel fonlar için",
        features: [
            "Tüm Pro özellikleri",
            "Sınırsız trading pair",
            "Copy Trading erişimi",
            "DeFi & Yield Farming",
            "Özel API erişimi",
            "Dedicated hesap yöneticisi",
            "White-label çözümü",
            "SLA garantisi"
        ],
        cta: "İletişime Geç",
        popular: false,
        gradient: "from-purple-700 to-indigo-800"
    }
];

const TESTIMONIALS = [
    {
        name: "Ahmet Yılmaz",
        role: "Bireysel Yatırımcı",
        image: "/avatars/1.jpg",
        quote: "Grid bot ile pasif gelir elde etmeye başladım. Ayda %8-12 arası getiri alıyorum.",
        rating: 5
    },
    {
        name: "Crypto Capital Ltd.",
        role: "Kurumsal Fon",
        image: "/avatars/2.jpg",
        quote: "Arbitraj modülü sayesinde risksiz kar elde ediyoruz. Profesyonel bir çözüm.",
        rating: 5
    },
    {
        name: "Elif Demir",
        role: "Day Trader",
        image: "/avatars/3.jpg",
        quote: "AI sinyalleri gerçekten çalışıyor. Win rate'im %75'e çıktı.",
        rating: 5
    }
];


const DEFAULT_STATS = [
    { value: "50M+", label: "İşlem Hacmi" },
    { value: "15K+", label: "Aktif Kullanıcı" },
    { value: "99.9%", label: "Uptime" },
    { value: "24/7", label: "Destek" }
];



export default function LandingPage() {
    const router = useRouter();
    const [selectedPlan, setSelectedPlan] = useState<string | null>(null);
    const [stats, setStats] = useState(DEFAULT_STATS);

    // Redirect logged-in users
    const { isLoading, isAuthenticated } = useAuthRedirect();

    // Fetch public stats via REST (Homepage = REST + WS)
    useEffect(() => {
        const fetchPublicStats = async () => {
            try {
                const res = await fetch(ENDPOINTS.PUBLIC.STATS);
                if (res.ok) {
                    const data = await res.json();
                    setStats([
                        { value: data.total_volume || "50M+", label: "İşlem Hacmi" },
                        { value: data.active_users || "15K+", label: "Aktif Kullanıcı" },
                        { value: data.uptime || "99.9%", label: "Uptime" },
                        { value: "24/7", label: "Destek" }
                    ]);
                }
            } catch (e) {
                // Use default stats on error
                console.log("Using default stats");
            }
        };
        fetchPublicStats();
    }, []);

    // Show nothing while checking auth (prevents flash)
    if (isLoading || isAuthenticated) {
        return (
            <div className="min-h-screen bg-[#0a0a0f] flex items-center justify-center">
                <Zap className="w-12 h-12 text-yellow-400 animate-pulse" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-[#0a0a0f] text-white overflow-x-hidden">
            {/* Navigation */}
            <nav className="fixed top-0 w-full z-50 bg-[#0a0a0f]/80 backdrop-blur-xl border-b border-white/5">
                <div className="max-w-7xl mx-auto px-6 py-4 flex justify-between items-center">
                    <div className="flex items-center gap-2">
                        <div className="w-10 h-10 bg-gradient-to-br from-yellow-400 to-amber-600 rounded-xl flex items-center justify-center">
                            <Zap className="w-6 h-6 text-black" />
                        </div>
                        <span className="text-2xl font-bold">
                            <span className="text-yellow-400">LIFECYCLE SCALPING</span>
                            <span className="text-white"> AI</span>
                        </span>
                    </div>

                    <div className="hidden md:flex items-center gap-8">
                        <a href="#features" className="text-gray-400 hover:text-white transition-colors">Özellikler</a>
                        <a href="#pricing" className="text-gray-400 hover:text-white transition-colors">Fiyatlandırma</a>
                        <a href="#testimonials" className="text-gray-400 hover:text-white transition-colors">Referanslar</a>
                    </div>

                    <div className="flex items-center gap-4">
                        <button
                            onClick={() => router.push("/login")}
                            className="text-gray-300 hover:text-white transition-colors"
                        >
                            Giriş Yap
                        </button>
                        <button
                            onClick={() => router.push("/register")}
                            className="bg-gradient-to-r from-yellow-500 to-amber-600 text-black px-6 py-2 rounded-full font-bold hover:opacity-90 transition-opacity"
                        >
                            Ücretsiz Başla
                        </button>
                    </div>
                </div>
            </nav>

            {/* Hero Section */}
            <section className="relative pt-32 pb-20 px-6">
                {/* Background Effects */}
                <div className="absolute inset-0 overflow-hidden">
                    <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-yellow-500/20 rounded-full blur-3xl"></div>
                    <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-purple-500/20 rounded-full blur-3xl"></div>
                </div>

                <div className="max-w-7xl mx-auto relative z-10">
                    <div className="text-center max-w-4xl mx-auto">
                        <div className="inline-flex items-center gap-2 bg-white/5 border border-white/10 rounded-full px-4 py-2 mb-8">
                            <Sparkles className="w-4 h-4 text-yellow-400" />
                            <span className="text-sm text-gray-300">Yapay Zeka Destekli Trading Platform</span>
                        </div>

                        <h1 className="text-5xl md:text-7xl font-bold mb-6 leading-tight">
                            <span className="text-white">Kripto Yatırımlarınızı</span>
                            <br />
                            <span className="bg-gradient-to-r from-yellow-400 via-amber-500 to-orange-500 bg-clip-text text-transparent">
                                Otomatikleştirin
                            </span>
                        </h1>

                        <p className="text-xl text-gray-400 mb-10 max-w-2xl mx-auto">
                            AI destekli otonom trading botları, cross-exchange arbitraj ve profesyonel risk yönetimi ile 7/24 kar elde edin.
                        </p>

                        <div className="flex flex-col sm:flex-row gap-4 justify-center">
                            <button
                                onClick={() => router.push("/register")}
                                className="bg-gradient-to-r from-yellow-500 to-amber-600 text-black px-8 py-4 rounded-full font-bold text-lg hover:opacity-90 transition-all flex items-center justify-center gap-2 group"
                            >
                                Hemen Başla
                                <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                            </button>
                            <button className="bg-white/5 border border-white/10 px-8 py-4 rounded-full font-medium text-lg hover:bg-white/10 transition-all flex items-center justify-center gap-2">
                                <Play className="w-5 h-5" />
                                Demo İzle
                            </button>
                        </div>
                    </div>

                    {/* Stats */}
                    <div className="mt-20 grid grid-cols-2 md:grid-cols-4 gap-8">
                        {stats.map((stat: { value: string; label: string }, i: number) => (
                            <div key={i} className="text-center">
                                <div className="text-4xl font-bold text-white mb-2">{stat.value}</div>
                                <div className="text-gray-500">{stat.label}</div>
                            </div>
                        ))}
                    </div>
                </div>
            </section>

            {/* Features Section */}
            <section id="features" className="py-20 px-6 bg-gradient-to-b from-transparent to-[#0d0d12]">
                <div className="max-w-7xl mx-auto">
                    <div className="text-center mb-16">
                        <h2 className="text-4xl font-bold mb-4">Neden Lifecycle Scalping AI?</h2>
                        <p className="text-gray-400 max-w-2xl mx-auto">
                            Binance'in tüm bot özelliklerini ve çok daha fazlasını tek platformda sunuyoruz.
                        </p>
                    </div>

                    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {FEATURES.map((feature, i) => (
                            <div
                                key={i}
                                className="bg-white/5 border border-white/10 rounded-2xl p-6 hover:border-yellow-500/50 transition-all group"
                            >
                                <div className="w-12 h-12 bg-gradient-to-br from-yellow-400/20 to-amber-600/20 rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                                    <feature.icon className="w-6 h-6 text-yellow-400" />
                                </div>
                                <h3 className="text-xl font-bold mb-2">{feature.title}</h3>
                                <p className="text-gray-400">{feature.description}</p>
                            </div>
                        ))}
                    </div>
                </div>
            </section>

            {/* Pricing Section */}
            <section id="pricing" className="py-20 px-6">
                <div className="max-w-7xl mx-auto">
                    <div className="text-center mb-16">
                        <h2 className="text-4xl font-bold mb-4">Basit ve Şeffaf Fiyatlandırma</h2>
                        <p className="text-gray-400 max-w-2xl mx-auto">
                            İhtiyacınıza uygun planı seçin. İstediğiniz zaman yükseltin veya iptal edin.
                        </p>
                    </div>

                    <div className="grid md:grid-cols-3 gap-8">
                        {PRICING_PLANS.map((plan, i) => (
                            <div
                                key={i}
                                className={`relative bg-gradient-to-b ${plan.gradient} rounded-3xl p-8 border ${plan.popular ? 'border-yellow-500' : 'border-white/10'} ${plan.popular ? 'scale-105' : ''}`}
                            >
                                {plan.popular && (
                                    <div className="absolute -top-4 left-1/2 -translate-x-1/2 bg-yellow-500 text-black px-4 py-1 rounded-full text-sm font-bold">
                                        En Popüler
                                    </div>
                                )}

                                <div className="mb-6">
                                    <h3 className="text-2xl font-bold mb-2">{plan.name}</h3>
                                    <p className="text-gray-400 text-sm">{plan.description}</p>
                                </div>

                                <div className="mb-6">
                                    <span className="text-5xl font-bold">${plan.price}</span>
                                    <span className="text-gray-400">{plan.period}</span>
                                </div>

                                <ul className="space-y-3 mb-8">
                                    {plan.features.map((feature, j) => (
                                        <li key={j} className="flex items-center gap-3">
                                            <Check className="w-5 h-5 text-green-400" />
                                            <span className="text-gray-300">{feature}</span>
                                        </li>
                                    ))}
                                </ul>

                                <button
                                    onClick={() => router.push("/register?plan=" + plan.name.toLowerCase())}
                                    className={`w-full py-4 rounded-xl font-bold transition-all ${plan.popular ? 'bg-yellow-500 text-black hover:bg-yellow-400' : 'bg-white/10 hover:bg-white/20'}`}
                                >
                                    {plan.cta}
                                </button>
                            </div>
                        ))}
                    </div>
                </div>
            </section>

            {/* Testimonials */}
            <section id="testimonials" className="py-20 px-6 bg-gradient-to-b from-[#0d0d12] to-transparent">
                <div className="max-w-7xl mx-auto">
                    <div className="text-center mb-16">
                        <h2 className="text-4xl font-bold mb-4">Kullanıcılarımız Ne Diyor?</h2>
                    </div>

                    <div className="grid md:grid-cols-3 gap-8">
                        {TESTIMONIALS.map((testimonial, i) => (
                            <div key={i} className="bg-white/5 border border-white/10 rounded-2xl p-6">
                                <div className="flex items-center gap-1 mb-4">
                                    {[...Array(testimonial.rating)].map((_, j) => (
                                        <Star key={j} className="w-4 h-4 text-yellow-400 fill-yellow-400" />
                                    ))}
                                </div>
                                <p className="text-gray-300 mb-6 italic">"{testimonial.quote}"</p>
                                <div className="flex items-center gap-3">
                                    <div className="w-12 h-12 bg-gradient-to-br from-yellow-400 to-amber-600 rounded-full flex items-center justify-center font-bold text-black">
                                        {testimonial.name[0]}
                                    </div>
                                    <div>
                                        <div className="font-bold">{testimonial.name}</div>
                                        <div className="text-sm text-gray-500">{testimonial.role}</div>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            </section>

            {/* CTA Section */}
            <section className="py-20 px-6">
                <div className="max-w-4xl mx-auto text-center bg-gradient-to-r from-yellow-500/20 to-amber-600/20 border border-yellow-500/30 rounded-3xl p-12">
                    <h2 className="text-4xl font-bold mb-4">Hemen Başlamaya Hazır mısınız?</h2>
                    <p className="text-gray-400 mb-8">14 gün ücretsiz Pro deneme. Kredi kartı gerekmez.</p>
                    <button
                        onClick={() => router.push("/register")}
                        className="bg-gradient-to-r from-yellow-500 to-amber-600 text-black px-10 py-4 rounded-full font-bold text-lg hover:opacity-90 transition-all"
                    >
                        Ücretsiz Denemeyi Başlat
                    </button>
                </div>
            </section>

            {/* Footer */}
            <footer className="py-12 px-6 border-t border-white/5">
                <div className="max-w-7xl mx-auto">
                    <div className="grid md:grid-cols-4 gap-8 mb-12">
                        <div>
                            <div className="flex items-center gap-2 mb-4">
                                <div className="w-8 h-8 bg-gradient-to-br from-yellow-400 to-amber-600 rounded-lg flex items-center justify-center">
                                    <Zap className="w-4 h-4 text-black" />
                                </div>
                                <span className="text-xl font-bold">LIFECYCLE SCALPING AI</span>
                            </div>
                            <p className="text-gray-500 text-sm">
                                AI destekli kripto trading platformu. 7/24 otomatik kar.
                            </p>
                        </div>

                        <div>
                            <h4 className="font-bold mb-4">Ürün</h4>
                            <ul className="space-y-2 text-gray-500 text-sm">
                                <li><a href="#" className="hover:text-white">Özellikler</a></li>
                                <li><a href="#" className="hover:text-white">Fiyatlandırma</a></li>
                                <li><a href="#" className="hover:text-white">API</a></li>
                                <li><a href="#" className="hover:text-white">Entegrasyonlar</a></li>
                            </ul>
                        </div>

                        <div>
                            <h4 className="font-bold mb-4">Şirket</h4>
                            <ul className="space-y-2 text-gray-500 text-sm">
                                <li><a href="#" className="hover:text-white">Hakkımızda</a></li>
                                <li><a href="#" className="hover:text-white">Blog</a></li>
                                <li><a href="#" className="hover:text-white">Kariyer</a></li>
                                <li><a href="#" className="hover:text-white">İletişim</a></li>
                            </ul>
                        </div>

                        <div>
                            <h4 className="font-bold mb-4">Yasal</h4>
                            <ul className="space-y-2 text-gray-500 text-sm">
                                <li><a href="#" className="hover:text-white">Gizlilik Politikası</a></li>
                                <li><a href="#" className="hover:text-white">Kullanım Koşulları</a></li>
                                <li><a href="#" className="hover:text-white">Risk Uyarısı</a></li>
                                <li><a href="#" className="hover:text-white">KVKK</a></li>
                            </ul>
                        </div>
                    </div>

                    <div className="border-t border-white/5 pt-8 flex flex-col md:flex-row justify-between items-center">
                        <p className="text-gray-500 text-sm">© 2025 Lifecycle.tr - Tüm hakları saklıdır.</p>
                        <div className="flex items-center gap-4 mt-4 md:mt-0">
                            <Lock className="w-4 h-4 text-gray-500" />
                            <span className="text-gray-500 text-sm">256-bit SSL ile korunmaktadır</span>
                        </div>
                    </div>
                </div>
            </footer>
        </div>
    );
}
