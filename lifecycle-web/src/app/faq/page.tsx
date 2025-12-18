"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useStore } from "@/store/useStore";
import {
    HelpCircle, ChevronLeft, ChevronDown, ChevronUp,
    Search, Bot, CreditCard, Shield, Settings, TrendingUp
} from "lucide-react";

interface FAQItem {
    question: string;
    answer: string;
    category: string;
}

const FAQ_DATA: FAQItem[] = [
    // Genel
    {
        category: "general",
        question: "Lifecycle.AI nedir?",
        answer: "Lifecycle.AI, yapay zeka destekli bir kripto para trading platformudur. 500+ coin'i gerçek zamanlı analiz eder ve AI destekli alım/satım sinyalleri üretir. Paper trading (simülasyon) ve gerçek Binance entegrasyonu ile çalışır."
    },
    {
        category: "general",
        question: "Nasıl başlarım?",
        answer: "1) Hesap oluşturun ve admin onayını bekleyin. 2) Onay aldıktan sonra önce Paper Trading ile simülasyon yapabilirsiniz. 3) Gerçek trading için Ayarlar > API Keys bölümünden Binance API keyinizi ekleyin. 4) Dashboard'dan botu başlatın!"
    },
    {
        category: "general",
        question: "Hangi borsaları destekliyorsunuz?",
        answer: "Şu anda Binance Spot piyasasını tam destekliyoruz. Bybit, OKX, Kucoin ve Gate.io entegrasyonları arbitraj modülü için geliştirme aşamasındadır."
    },

    // Trading
    {
        category: "trading",
        question: "AI nasıl karar veriyor?",
        answer: "AI sistemimiz teknik analiz (RSI, MACD, Bollinger Bands, vb.), piyasa koşulları analizi, hacim analizi ve geçmiş performans verilerini birleştirerek karar verir. Her sinyal için güven skoru hesaplanır ve sadece yüksek güvenli sinyaller işleme alınır."
    },
    {
        category: "trading",
        question: "Stop-Loss ve Take-Profit nasıl çalışıyor?",
        answer: "Her pozisyon için otomatik olarak Stop-Loss (%2) ve Take-Profit (%3) seviyeleri belirlenir. Ayrıca Trailing Stop özelliği ile kar maksimize edilir. Fiyat hedefe yaklaştıkça SL seviyesi otomatik yukarı çekilir."
    },
    {
        category: "trading",
        question: "Paper Trading ile gerçek trading arasındaki fark nedir?",
        answer: "Paper Trading sanal para ile simülasyon yapmanızı sağlar. Gerçek paranız risk altında değildir. Stratejileri test etmek için idealdir. Gerçek trading için Binance API key bağlamanız gerekir."
    },
    {
        category: "trading",
        question: "Günlük maksimum işlem sayısı var mı?",
        answer: "AI, piyasa koşullarına göre dinamik karar verir. Yüksek volatilite dönemlerinde daha az, stabil dönemlerde daha fazla işlem yapabilir. Ortalama günlük 5-20 işlem beklenir."
    },

    // API & Güvenlik
    {
        category: "security",
        question: "API key'lerim güvende mi?",
        answer: "API key'leriniz şifreli olarak saklanır. Sunucularımız hiçbir zaman withdrawal (para çekme) işlemi yapamaz çünkü API key'lerde bu izin verilMEMELİDİR. Sadece Spot Trading izni yeterlidir."
    },
    {
        category: "security",
        question: "Hangi API izinlerini vermeliyim?",
        answer: "Sadece 'Enable Spot & Margin Trading' iznini açık bırakın. ASLA 'Enable Withdrawals' iznini vermeyin! IP kısıtlaması eklemeniz şiddetle önerilir."
    },
    {
        category: "security",
        question: "İki faktörlü doğrulama (2FA) zorunlu mu?",
        answer: "Zorunlu değil ama şiddetle önerilir. Ayarlar > Güvenlik bölümünden Google Authenticator ile 2FA'yı aktifleştirebilirsiniz."
    },

    // Ödeme & Abonelik
    {
        category: "billing",
        question: "Ücretsiz plan ne sunuyor?",
        answer: "Ücretsiz planda Paper Trading (simülasyon), 5 coin analizi ve temel AI sinyalleri sunuyoruz. Gerçek trading için ücretli plana geçmeniz gerekir."
    },
    {
        category: "billing",
        question: "Hangi ödeme yöntemlerini kabul ediyorsunuz?",
        answer: "Kredi/Banka Kartı, Binance Pay ve kripto para ile ödeme kabul ediyoruz. Kurumsal müşteriler için havale/EFT seçeneği mevcuttur."
    },
    {
        category: "billing",
        question: "İptal edersem param iade edilir mi?",
        answer: "Aylık aboneliklerde kalan gün sayısına göre orantılı iade yapılır. Yıllık aboneliklerde kalan ay sayısına göre hesaplanır. İlk 7 gün içinde tam iade garantisi sunuyoruz."
    },

    // Teknik
    {
        category: "technical",
        question: "Botum neden işlem yapmıyor?",
        answer: "1) Bot aktif mi kontrol edin (Dashboard'da yeşil olmalı). 2) Bakiyenizde yeterli USDT var mı? 3) API key'leriniz doğru mu? 4) Piyasa koşulları sinyal üretmeye uygun olmayabilir - AI düşük güvenli sinyalleri atlar."
    },
    {
        category: "technical",
        question: "Neden bazı sinyaller işleme alınmıyor?",
        answer: "AI sadece güven skoru %70'in üzerindeki sinyalleri işleme alır. Ayrıca aynı anda maksimum pozisyon limiti, mevcut pozisyon kontrolü ve risk yönetimi kuralları da devrededir."
    },
    {
        category: "technical",
        question: "Sistemde bir sorun var, ne yapmalıyım?",
        answer: "1) Sayfayı yenileyin. 2) Tarayıcı cache'ini temizleyin. 3) Farklı tarayıcı deneyin. 4) Destek Merkezi'nden ticket oluşturun veya destek@lifecycle.tr adresine email atın."
    }
];

const CATEGORIES = [
    { id: "all", name: "Tümü", icon: HelpCircle },
    { id: "general", name: "Genel", icon: HelpCircle },
    { id: "trading", name: "Trading", icon: TrendingUp },
    { id: "security", name: "Güvenlik", icon: Shield },
    { id: "billing", name: "Ödeme", icon: CreditCard },
    { id: "technical", name: "Teknik", icon: Settings }
];

export default function FAQPage() {
    const router = useRouter();
    const [activeCategory, setActiveCategory] = useState("all");
    const [searchQuery, setSearchQuery] = useState("");
    const [openItems, setOpenItems] = useState<number[]>([]);

    const toggleItem = (index: number) => {
        setOpenItems(prev =>
            prev.includes(index)
                ? prev.filter(i => i !== index)
                : [...prev, index]
        );
    };

    const filteredFAQ = FAQ_DATA.filter(item => {
        if (activeCategory !== "all" && item.category !== activeCategory) return false;
        if (searchQuery) {
            const query = searchQuery.toLowerCase();
            return item.question.toLowerCase().includes(query) ||
                item.answer.toLowerCase().includes(query);
        }
        return true;
    });

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {/* Header */}
            <header className="bg-binance-gray/50 border-b border-binance-gray">
                <div className="max-w-4xl mx-auto px-4 py-4">
                    <div className="flex items-center space-x-4">
                        <button
                            onClick={() => router.back()}
                            className="p-2 hover:bg-binance-gray rounded-lg transition-colors"
                        >
                            <ChevronLeft size={20} />
                        </button>
                        <div className="flex items-center space-x-3">
                            <HelpCircle size={24} className="text-binance-yellow" />
                            <div>
                                <h1 className="text-lg font-bold">Sık Sorulan Sorular</h1>
                                <p className="text-xs text-gray-400">Aradığınız cevapları bulun</p>
                            </div>
                        </div>
                    </div>
                </div>
            </header>

            <main className="max-w-4xl mx-auto px-4 py-8">
                {/* Search */}
                <div className="relative mb-8">
                    <Search size={20} className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500" />
                    <input
                        type="text"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        placeholder="Soru veya anahtar kelime ara..."
                        className="w-full bg-binance-gray/50 border border-binance-gray rounded-xl pl-12 pr-4 py-4 focus:border-binance-yellow outline-none text-lg"
                    />
                </div>

                {/* Categories */}
                <div className="flex gap-2 mb-8 overflow-x-auto pb-2">
                    {CATEGORIES.map(cat => {
                        const Icon = cat.icon;
                        return (
                            <button
                                key={cat.id}
                                onClick={() => setActiveCategory(cat.id)}
                                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition-colors ${activeCategory === cat.id
                                    ? "bg-binance-yellow text-black"
                                    : "bg-binance-gray/50 text-gray-400 hover:text-white"
                                    }`}
                            >
                                <Icon size={16} />
                                {cat.name}
                            </button>
                        );
                    })}
                </div>

                {/* FAQ Items */}
                <div className="space-y-3">
                    {filteredFAQ.length === 0 ? (
                        <div className="text-center py-12 text-gray-500">
                            <HelpCircle size={48} className="mx-auto mb-4 opacity-30" />
                            <p>Sonuç bulunamadı</p>
                        </div>
                    ) : (
                        filteredFAQ.map((item, index) => (
                            <div
                                key={index}
                                className="bg-binance-gray/30 rounded-xl border border-binance-gray overflow-hidden"
                            >
                                <button
                                    onClick={() => toggleItem(index)}
                                    className="w-full p-5 flex items-center justify-between text-left hover:bg-binance-black/30 transition-colors"
                                >
                                    <span className="font-medium pr-4">{item.question}</span>
                                    {openItems.includes(index) ? (
                                        <ChevronUp size={20} className="text-binance-yellow flex-shrink-0" />
                                    ) : (
                                        <ChevronDown size={20} className="text-gray-500 flex-shrink-0" />
                                    )}
                                </button>
                                {openItems.includes(index) && (
                                    <div className="px-5 pb-5 text-gray-400 border-t border-gray-800 pt-4">
                                        {item.answer}
                                    </div>
                                )}
                            </div>
                        ))
                    )}
                </div>

                {/* Contact CTA */}
                <div className="mt-12 bg-gradient-to-r from-purple-500/20 to-blue-500/20 border border-purple-500/30 rounded-2xl p-8 text-center">
                    <h3 className="text-xl font-bold mb-2">Cevabınızı bulamadınız mı?</h3>
                    <p className="text-gray-400 mb-6">Destek ekibimiz size yardımcı olmaktan mutluluk duyar.</p>
                    <div className="flex flex-col sm:flex-row gap-4 justify-center">
                        <button
                            onClick={() => router.push("/support")}
                            className="px-6 py-3 bg-binance-yellow text-black font-bold rounded-lg hover:bg-binance-yellow/90"
                        >
                            Destek Talebi Oluştur
                        </button>
                        <a
                            href="mailto:destek@lifecycle.tr"
                            className="px-6 py-3 bg-binance-gray hover:bg-gray-700 font-bold rounded-lg"
                        >
                            E-posta Gönder
                        </a>
                    </div>
                </div>
            </main>
        </div>
    );
}
