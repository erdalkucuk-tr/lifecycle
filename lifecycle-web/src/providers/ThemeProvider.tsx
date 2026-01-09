"use client";

import React, { createContext, useContext, useEffect, useState } from "react";

type Theme = "dark" | "light";

interface ThemeContextType {
    theme: Theme;
    setTheme: (theme: Theme) => void;
    toggleTheme: () => void;
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined);

const THEME_KEY = "lifecycle-theme";

export function ThemeProvider({ children }: { children: React.ReactNode }) {
    const [theme, setThemeState] = useState<Theme>("dark");
    const [mounted, setMounted] = useState(false);

    useEffect(() => {
        setMounted(true);
        const saved = localStorage.getItem(THEME_KEY) as Theme | null;
        if (saved && (saved === "dark" || saved === "light")) {
            setThemeState(saved);
        } else {
            // Check system preference
            const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
            setThemeState(prefersDark ? "dark" : "light");
        }
    }, []);

    useEffect(() => {
        if (!mounted) return;

        const root = document.documentElement;

        if (theme === "dark") {
            root.classList.add("dark");
            root.classList.remove("light");
            root.style.setProperty("--background", "#0B0E11");
            root.style.setProperty("--foreground", "#EAECEF");
            root.style.setProperty("--card-bg", "#1E2329");
            root.style.setProperty("--card-border", "#2B3139");
            root.style.setProperty("--muted", "#848E9C");
        } else {
            root.classList.remove("dark");
            root.classList.add("light");
            root.style.setProperty("--background", "#FAFAFA");
            root.style.setProperty("--foreground", "#1E2329");
            root.style.setProperty("--card-bg", "#FFFFFF");
            root.style.setProperty("--card-border", "#E5E7EB");
            root.style.setProperty("--muted", "#6B7280");
        }

        localStorage.setItem(THEME_KEY, theme);
    }, [theme, mounted]);

    const setTheme = (newTheme: Theme) => {
        setThemeState(newTheme);
    };

    const toggleTheme = () => {
        setThemeState(prev => prev === "dark" ? "light" : "dark");
    };

    // Prevent flash of wrong theme
    if (!mounted) {
        return <>{children}</>;
    }

    return (
        <ThemeContext.Provider value={{ theme, setTheme, toggleTheme }}>
            {children}
        </ThemeContext.Provider>
    );
}

export function useTheme() {
    const context = useContext(ThemeContext);
    if (!context) {
        throw new Error("useTheme must be used within a ThemeProvider");
    }
    return context;
}
