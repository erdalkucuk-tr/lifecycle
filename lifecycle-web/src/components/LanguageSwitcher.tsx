"use client";

import { useState, useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import { Globe } from "lucide-react";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";

export default function LanguageSwitcher() {
    const router = useRouter();
    const pathname = usePathname();
    const [locale, setLocale] = useState("tr");
    const { sendCommand, connected } = useBackendWebSocket();

    // Load preference from localStorage on mount
    useEffect(() => {
        const saved = localStorage.getItem("preferred_language");
        if (saved) {
            setLocale(saved);
        }
    }, []);

    const switchLanguage = async (newLocale: string) => {
        setLocale(newLocale);

        // Store preference in localStorage
        localStorage.setItem("preferred_language", newLocale);

        // Update user profile via WebSocket (if connected)
        if (connected) {
            try {
                await sendCommand("SET_LANGUAGE_PREFERENCE", { language: newLocale });
            } catch (e) {
                // console.error("Failed to update language preference:", e);

            }
        }

        // Reload page to apply new language
        window.location.reload();
    };

    return (
        <div className="relative">
            <button
                onClick={() => switchLanguage(locale === "tr" ? "en" : "tr")}
                className="flex items-center gap-2 px-3 py-2 bg-binance-gray hover:bg-gray-700 rounded-lg transition-colors text-sm font-medium"
            >
                <Globe size={16} />
                <span>{locale === "tr" ? "🇹🇷 TR" : "🇬🇧 EN"}</span>
            </button>
        </div>
    );
}
