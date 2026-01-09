"use client";

import { Moon, Sun, Monitor } from "lucide-react";
import { useTheme } from "@/providers/ThemeProvider";

interface ThemeToggleProps {
    className?: string;
    showLabel?: boolean;
}

export function ThemeToggle({ className = "", showLabel = false }: ThemeToggleProps) {
    const { theme, toggleTheme } = useTheme();

    return (
        <button
            onClick={toggleTheme}
            className={`
                flex items-center gap-2 px-3 py-2 rounded-lg
                bg-[var(--card-bg)] border border-[var(--card-border)]
                hover:border-binance-yellow transition-colors
                ${className}
            `}
            title={theme === "dark" ? "Aydınlık Temaya Geç" : "Karanlık Temaya Geç"}
        >
            {theme === "dark" ? (
                <Sun className="w-5 h-5 text-binance-yellow" />
            ) : (
                <Moon className="w-5 h-5 text-binance-yellow" />
            )}
            {showLabel && (
                <span className="text-sm text-[var(--foreground)]">
                    {theme === "dark" ? "Aydınlık" : "Karanlık"}
                </span>
            )}
        </button>
    );
}

export function ThemeSelector({ className = "" }: { className?: string }) {
    const { theme, setTheme } = useTheme();

    const options = [
        { value: "dark", label: "Karanlık", icon: Moon },
        { value: "light", label: "Aydınlık", icon: Sun },
    ] as const;

    return (
        <div className={`flex gap-2 ${className}`}>
            {options.map(({ value, label, icon: Icon }) => (
                <button
                    key={value}
                    onClick={() => setTheme(value)}
                    className={`
                        flex items-center gap-2 px-4 py-2 rounded-lg border transition-all
                        ${theme === value
                            ? "bg-binance-yellow text-black border-binance-yellow"
                            : "bg-[var(--card-bg)] border-[var(--card-border)] text-[var(--foreground)] hover:border-binance-yellow"
                        }
                    `}
                >
                    <Icon className="w-4 h-4" />
                    <span className="text-sm font-medium">{label}</span>
                </button>
            ))}
        </div>
    );
}
