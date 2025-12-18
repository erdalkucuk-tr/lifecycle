"use client";

import React, { useState, useRef, useEffect } from "react";
import { MessageSquare, Send, X, Bot, User, Loader2, Sparkles } from "lucide-react";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

interface Message {
    id: string;
    role: "user" | "assistant";
    content: string;
    timestamp: number;
}

interface AIChatWidgetProps {
    isOpen?: boolean;
    onClose?: () => void;
}

export const AIChatWidget = ({ isOpen: externalIsOpen, onClose }: AIChatWidgetProps) => {
    const [internalIsOpen, setInternalIsOpen] = useState(false);
    const isOpen = externalIsOpen !== undefined ? externalIsOpen : internalIsOpen;
    const handleClose = () => {
        if (onClose) onClose();
        else setInternalIsOpen(false);
    };
    const { sendCommand } = useBackendWebSocket();
    const [messages, setMessages] = useState<Message[]>([
        {
            id: "welcome",
            role: "assistant",
            content: "Merhaba! Ben Lifecycle AI Asistanı. Portföyünüz, piyasa analizleri veya sistem durumu hakkında bana soru sorabilirsiniz.",
            timestamp: Date.now()
        }
    ]);
    const [input, setInput] = useState("");
    const [isLoading, setIsLoading] = useState(false);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    // Auto-scroll to bottom
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, isOpen]);

    const handleSend = async () => {
        if (!input.trim() || isLoading) return;

        const userMsg: Message = {
            id: Date.now().toString(),
            role: "user",
            content: input,
            timestamp: Date.now()
        };

        setMessages(prev => [...prev, userMsg]);
        setInput("");
        setIsLoading(true);

        try {
            // Refactored to WebSocket
            const data = await sendCommand<{ response: string }>("SEND_CHAT_MESSAGE", { message: userMsg.content });

            setMessages(prev => [...prev, {
                id: (Date.now() + 1).toString(),
                role: "assistant",
                content: data.response || "Bir hata oluştu.",
                timestamp: Date.now()
            }]);

        } catch (error) {
            setMessages(prev => [...prev, {
                id: (Date.now() + 1).toString(),
                role: "assistant",
                content: "Üzgünüm, şu an bağlantı kuramıyorum. Lütfen daha sonra tekrar deneyin.",
                timestamp: Date.now()
            }]);
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="fixed bottom-6 right-6 z-50 flex flex-col items-end">
            {/* Chat Window */}
            {isOpen && (
                <div className="mb-4 w-[350px] md:w-[400px] h-[500px] bg-binance-gray/95 backdrop-blur-md rounded-2xl border border-binance-yellow/20 shadow-2xl flex flex-col overflow-hidden animate-in slide-in-from-bottom-10 fade-in duration-200">
                    {/* Header */}
                    <div className="p-4 bg-gradient-to-r from-binance-gray to-binance-black border-b border-binance-gray flex justify-between items-center">
                        <div className="flex items-center gap-2">
                            <div className="w-8 h-8 rounded-full bg-binance-yellow/20 flex items-center justify-center">
                                <Sparkles size={16} className="text-binance-yellow" />
                            </div>
                            <div>
                                <h3 className="text-sm font-bold text-white">AI Asistan</h3>
                                <p className="text-[10px] text-trade-green flex items-center gap-1">
                                    <span className="w-1.5 h-1.5 rounded-full bg-trade-green animate-pulse" />
                                    Çevrimiçi
                                </p>
                            </div>
                        </div>
                        <button
                            onClick={handleClose}
                            className="text-gray-400 hover:text-white transition-colors"
                        >
                            <X size={18} />
                        </button>
                    </div>

                    {/* Messages Area */}
                    <div className="flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar">
                        {messages.map((msg) => (
                            <div
                                key={msg.id}
                                className={`flex gap-3 ${msg.role === "user" ? "flex-row-reverse" : ""}`}
                            >
                                <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 
                                    ${msg.role === "assistant" ? "bg-binance-yellow/10" : "bg-gray-700"}`}>
                                    {msg.role === "assistant" ?
                                        <Bot size={16} className="text-binance-yellow" /> :
                                        <User size={16} className="text-white" />
                                    }
                                </div>
                                <div className={`max-w-[80%] rounded-2xl p-3 text-sm 
                                    ${msg.role === "assistant"
                                        ? "bg-binance-black/50 text-gray-200 rounded-tl-none border border-binance-gray"
                                        : "bg-binance-yellow text-binance-black font-medium rounded-tr-none"
                                    }`}>
                                    {msg.content}
                                </div>
                            </div>
                        ))}
                        {isLoading && (
                            <div className="flex gap-3">
                                <div className="w-8 h-8 rounded-full bg-binance-yellow/10 flex items-center justify-center">
                                    <Bot size={16} className="text-binance-yellow" />
                                </div>
                                <div className="bg-binance-black/50 rounded-2xl p-3 rounded-tl-none border border-binance-gray flex items-center gap-2">
                                    <Loader2 size={16} className="text-binance-yellow animate-spin" />
                                    <span className="text-xs text-gray-400">Yazıyor...</span>
                                </div>
                            </div>
                        )}
                        <div ref={messagesEndRef} />
                    </div>

                    {/* Input Area */}
                    <div className="p-4 border-t border-binance-gray bg-binance-black/30">
                        <div className="relative">
                            <input
                                type="text"
                                value={input}
                                onChange={(e) => setInput(e.target.value)}
                                onKeyDown={(e) => e.key === "Enter" && handleSend()}
                                placeholder="Bir şeyler sorun..."
                                className="w-full bg-binance-gray text-white text-sm rounded-xl pl-4 pr-12 py-3 focus:outline-none focus:ring-1 focus:ring-binance-yellow disabled:opacity-50"
                                disabled={isLoading}
                            />
                            <button
                                onClick={handleSend}
                                disabled={!input.trim() || isLoading}
                                className="absolute right-2 top-2 p-1.5 bg-binance-yellow text-binance-black rounded-lg hover:bg-yellow-400 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                            >
                                <Send size={16} />
                            </button>
                        </div>
                    </div>
                </div>
            )}

        </div>
    );
};
