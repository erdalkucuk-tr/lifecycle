"use client";

import { useState, useCallback, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import {
    HelpCircle, ChevronLeft, Plus, MessageSquare, Clock,
    CheckCircle, AlertCircle, XCircle, Send, Paperclip,
    Search, Filter, ChevronDown
} from "lucide-react";

interface Ticket {
    id: string;
    subject: string;
    category: string;
    status: "open" | "pending" | "resolved" | "closed";
    priority: "low" | "medium" | "high";
    created_at: string;
    updated_at: string;
    messages: number;
}

const CATEGORIES = [
    { id: "general", name: "Genel Soru", icon: "❓" },
    { id: "technical", name: "Teknik Destek", icon: "🔧" },
    { id: "billing", name: "Ödeme/Fatura", icon: "💳" },
    { id: "trading", name: "Trading/Bot", icon: "🤖" },
    { id: "account", name: "Hesap", icon: "👤" },
    { id: "feature", name: "Özellik İsteği", icon: "✨" }
];

const STATUS_COLORS: Record<string, { bg: string; text: string; label: string }> = {
    open: { bg: "bg-blue-500/20", text: "text-blue-400", label: "Açık" },
    pending: { bg: "bg-yellow-500/20", text: "text-yellow-400", label: "Bekliyor" },
    resolved: { bg: "bg-trade-green/20", text: "text-trade-green", label: "Çözüldü" },
    closed: { bg: "bg-gray-500/20", text: "text-gray-400", label: "Kapalı" }
};

export default function SupportPage() {
    const router = useRouter();
    const { user, token, isAuthenticated, isLoading } = useAuth();
    const { sendCommand, connected } = useBackendWebSocket();

    const [tickets, setTickets] = useState<Ticket[]>([]);
    const [showNewTicket, setShowNewTicket] = useState(false);
    const [selectedTicket, setSelectedTicket] = useState<string | null>(null);
    const [filterStatus, setFilterStatus] = useState<string>("all");
    const [searchQuery, setSearchQuery] = useState("");

    // New Ticket Form
    const [newTicket, setNewTicket] = useState({
        subject: "",
        category: "general",
        priority: "medium",
        message: ""
    });
    const [submitting, setSubmitting] = useState(false);

    // Fetch tickets via WebSocket
    const fetchTickets = useCallback(async () => {
        if (!connected) return;
        try {
            const result = await sendCommand("GET_SUPPORT_TICKETS", {});
            if (result.success && Array.isArray(result.data)) {
                setTickets(result.data);
            } else {
                // Demo data
                setTickets([
                    {
                        id: "TKT-001",
                        subject: "Bot durmuyor, yardım lazım",
                        category: "trading",
                        status: "open",
                        priority: "high",
                        created_at: "2024-12-14T10:30:00Z",
                        updated_at: "2024-12-14T11:00:00Z",
                        messages: 3
                    }
                ]);
            }
        } catch (e) {
            console.error("Support tickets fetch error:", e);
        }
    }, [sendCommand, connected]);

    // Fetch on connect
    useEffect(() => {
        fetchTickets();
    }, [fetchTickets]);

    const handleSubmitTicket = async () => {
        if (!newTicket.subject || !newTicket.message) {
            alert("Konu ve mesaj zorunludur!");
            return;
        }
        setSubmitting(true);
        try {
            const result = await sendCommand("CREATE_SUPPORT_TICKET", {
                subject: newTicket.subject,
                message: newTicket.message,
                category: newTicket.category,
                priority: newTicket.priority
            });

            if (result.success) {
                const ticket: Ticket = {
                    id: result.data?.id || `TKT-${String(tickets.length + 1).padStart(3, "0")}`,
                    subject: newTicket.subject,
                    category: newTicket.category,
                    status: "open",
                    priority: newTicket.priority as any,
                    created_at: new Date().toISOString(),
                    updated_at: new Date().toISOString(),
                    messages: 1
                };

                setTickets([ticket, ...tickets]);
                setNewTicket({ subject: "", category: "general", priority: "medium", message: "" });
                setShowNewTicket(false);
                alert("✅ Destek talebiniz oluşturuldu!");
            }
        } finally {
            setSubmitting(false);
        }
    };

    const filteredTickets = tickets.filter(t => {
        if (filterStatus !== "all" && t.status !== filterStatus) return false;
        if (searchQuery && !t.subject.toLowerCase().includes(searchQuery.toLowerCase())) return false;
        return true;
    });

    if (isLoading) {
        return (
            <div className="min-h-screen bg-binance-black flex items-center justify-center">
                <HelpCircle size={48} className="text-binance-yellow animate-pulse" />
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-binance-black text-white">
            {/* Header */}
            <header className="bg-binance-gray/50 border-b border-binance-gray">
                <div className="max-w-5xl mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-4">
                            <button
                                onClick={() => router.push("/dashboard")}
                                className="p-2 hover:bg-binance-gray rounded-lg transition-colors"
                            >
                                <ChevronLeft size={20} />
                            </button>
                            <div className="flex items-center space-x-3">
                                <HelpCircle size={24} className="text-binance-yellow" />
                                <div>
                                    <h1 className="text-lg font-bold">Destek Merkezi</h1>
                                    <p className="text-xs text-gray-400">Sorularınız ve talepleriniz</p>
                                </div>
                            </div>
                        </div>
                        <button
                            onClick={() => setShowNewTicket(true)}
                            className="flex items-center gap-2 px-4 py-2 bg-binance-yellow text-black font-bold rounded-lg hover:bg-binance-yellow/90"
                        >
                            <Plus size={18} />
                            Yeni Talep
                        </button>
                    </div>
                </div>
            </header>

            <main className="max-w-5xl mx-auto px-4 py-8">
                {/* Quick Help */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
                    {[
                        { icon: "📚", title: "Dökümantasyon", desc: "Kullanım kılavuzu" },
                        { icon: "🎥", title: "Video Eğitimler", desc: "Adım adım rehber" },
                        { icon: "💬", title: "SSS", desc: "Sık sorulan sorular" },
                        { icon: "📧", title: "Email", desc: "destek@lifecycle.tr" }
                    ].map((item, idx) => (
                        <div key={idx} className="bg-binance-gray/30 rounded-xl p-4 border border-binance-gray hover:border-binance-yellow/50 cursor-pointer transition-colors">
                            <div className="text-2xl mb-2">{item.icon}</div>
                            <h4 className="font-bold">{item.title}</h4>
                            <p className="text-xs text-gray-400">{item.desc}</p>
                        </div>
                    ))}
                </div>

                {/* Filters */}
                <div className="flex flex-wrap gap-4 mb-6">
                    <div className="flex-1 min-w-[200px]">
                        <div className="relative">
                            <Search size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
                            <input
                                type="text"
                                placeholder="Taleplerde ara..."
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                className="w-full bg-binance-gray/50 border border-binance-gray rounded-lg pl-10 pr-4 py-2 focus:border-binance-yellow outline-none"
                            />
                        </div>
                    </div>
                    <div className="flex gap-2">
                        {["all", "open", "pending", "resolved", "closed"].map(status => (
                            <button
                                key={status}
                                onClick={() => setFilterStatus(status)}
                                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${filterStatus === status
                                    ? "bg-binance-yellow text-black"
                                    : "bg-binance-gray/50 text-gray-400 hover:text-white"
                                    }`}
                            >
                                {status === "all" ? "Tümü" : STATUS_COLORS[status]?.label || status}
                            </button>
                        ))}
                    </div>
                </div>

                {/* Tickets List */}
                <div className="space-y-3">
                    {filteredTickets.length === 0 ? (
                        <div className="bg-binance-gray/30 rounded-xl p-12 text-center">
                            <MessageSquare size={48} className="mx-auto mb-4 text-gray-600" />
                            <p className="text-gray-400">Henüz destek talebiniz yok</p>
                            <button
                                onClick={() => setShowNewTicket(true)}
                                className="mt-4 px-6 py-2 bg-binance-yellow text-black font-bold rounded-lg"
                            >
                                İlk Talebinizi Oluşturun
                            </button>
                        </div>
                    ) : (
                        filteredTickets.map(ticket => (
                            <div
                                key={ticket.id}
                                onClick={() => setSelectedTicket(ticket.id)}
                                className="bg-binance-gray/30 rounded-xl p-5 border border-binance-gray hover:border-binance-yellow/50 cursor-pointer transition-all"
                            >
                                <div className="flex items-start justify-between gap-4">
                                    <div className="flex-1">
                                        <div className="flex items-center gap-3 mb-2">
                                            <span className="text-xs text-gray-500 font-mono">{ticket.id}</span>
                                            <span className={`px-2 py-0.5 rounded-full text-xs ${STATUS_COLORS[ticket.status].bg} ${STATUS_COLORS[ticket.status].text}`}>
                                                {STATUS_COLORS[ticket.status].label}
                                            </span>
                                            <span className="text-lg">{CATEGORIES.find(c => c.id === ticket.category)?.icon}</span>
                                        </div>
                                        <h4 className="font-bold text-white">{ticket.subject}</h4>
                                        <div className="flex items-center gap-4 mt-2 text-xs text-gray-500">
                                            <span className="flex items-center gap-1">
                                                <Clock size={12} />
                                                {new Date(ticket.created_at).toLocaleDateString("tr-TR")}
                                            </span>
                                            <span className="flex items-center gap-1">
                                                <MessageSquare size={12} />
                                                {ticket.messages} mesaj
                                            </span>
                                        </div>
                                    </div>
                                    <ChevronDown size={20} className="text-gray-500" />
                                </div>
                            </div>
                        ))
                    )}
                </div>

                {/* New Ticket Modal */}
                {showNewTicket && (
                    <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4">
                        <div className="bg-binance-gray rounded-2xl w-full max-w-lg max-h-[90vh] overflow-y-auto">
                            <div className="p-6 border-b border-gray-700">
                                <h2 className="text-xl font-bold">Yeni Destek Talebi</h2>
                            </div>
                            <div className="p-6 space-y-4">
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Kategori</label>
                                    <div className="grid grid-cols-3 gap-2">
                                        {CATEGORIES.map(cat => (
                                            <button
                                                key={cat.id}
                                                onClick={() => setNewTicket({ ...newTicket, category: cat.id })}
                                                className={`p-3 rounded-lg text-center transition-all ${newTicket.category === cat.id
                                                    ? "bg-binance-yellow/20 border-binance-yellow border"
                                                    : "bg-binance-black/50 border border-gray-700 hover:border-gray-500"
                                                    }`}
                                            >
                                                <div className="text-xl mb-1">{cat.icon}</div>
                                                <div className="text-xs">{cat.name}</div>
                                            </button>
                                        ))}
                                    </div>
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Konu</label>
                                    <input
                                        type="text"
                                        value={newTicket.subject}
                                        onChange={(e) => setNewTicket({ ...newTicket, subject: e.target.value })}
                                        placeholder="Sorununuzu kısaca özetleyin"
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-binance-yellow outline-none"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Öncelik</label>
                                    <select
                                        value={newTicket.priority}
                                        onChange={(e) => setNewTicket({ ...newTicket, priority: e.target.value })}
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-binance-yellow outline-none"
                                    >
                                        <option value="low">Düşük</option>
                                        <option value="medium">Orta</option>
                                        <option value="high">Yüksek</option>
                                    </select>
                                </div>
                                <div>
                                    <label className="block text-sm text-gray-400 mb-2">Mesajınız</label>
                                    <textarea
                                        value={newTicket.message}
                                        onChange={(e) => setNewTicket({ ...newTicket, message: e.target.value })}
                                        placeholder="Sorununuzu detaylı açıklayın..."
                                        rows={5}
                                        className="w-full bg-binance-black border border-gray-700 rounded-lg px-4 py-3 focus:border-binance-yellow outline-none resize-none"
                                    />
                                </div>
                            </div>
                            <div className="p-6 border-t border-gray-700 flex gap-3">
                                <button
                                    onClick={() => setShowNewTicket(false)}
                                    className="flex-1 py-3 bg-gray-700 text-white rounded-lg font-bold hover:bg-gray-600"
                                >
                                    İptal
                                </button>
                                <button
                                    onClick={handleSubmitTicket}
                                    disabled={submitting}
                                    className="flex-1 py-3 bg-binance-yellow text-black rounded-lg font-bold hover:bg-binance-yellow/90 disabled:opacity-50 flex items-center justify-center gap-2"
                                >
                                    <Send size={18} />
                                    {submitting ? "Gönderiliyor..." : "Gönder"}
                                </button>
                            </div>
                        </div>
                    </div>
                )}
            </main>
        </div>
    );
}
