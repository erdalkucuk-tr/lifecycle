"use client";

/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                    🏛️ LIFECYCLE THEME PROVIDER                               ║
 * ║                    Merkezi UI Tema Yönetimi                                  ║
 * ╠══════════════════════════════════════════════════════════════════════════════╣
 * ║  Sovereign Binance Edition tema değerleri merkezi konfigürasyondan alınır.   ║
 * ║  - Primary: #F3BA2F (Binance Yellow)                                         ║
 * ║  - Background: #0B0E11 (Deep Black)                                          ║
 * ║  - Typography: Inter (UI), JetBrains Mono (Data)                             ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */

import { createContext, useContext, useMemo, type ReactNode } from "react";
import { UI, TRADING } from "@/lib/constants";

// =============================================================================
// TYPES
// =============================================================================
interface ThemeColors {
  primary: string;
  secondary: string;
  background: string;
  surface: string;
  surfaceHover: string;
  success: string;
  danger: string;
  warning: string;
  info: string;
  text: string;
  textSecondary: string;
  border: string;
}

interface ThemeTypography {
  primary: string;
  mono: string;
}

interface ThemeSpacing {
  xs: string;
  sm: string;
  md: string;
  lg: string;
  xl: string;
}

interface ThemeContext {
  colors: ThemeColors;
  typography: ThemeTypography;
  spacing: ThemeSpacing;
  // Utility functions
  getPnlColor: (value: number) => string;
  getConfidenceColor: (confidence: number) => string;
  getSideColor: (side: "BUY" | "SELL" | "LONG" | "SHORT") => string;
}

// =============================================================================
// CONTEXT
// =============================================================================
const ThemeContext = createContext<ThemeContext | null>(null);

// =============================================================================
// PROVIDER
// =============================================================================
interface ThemeProviderProps {
  children: ReactNode;
}

export function ThemeProvider({ children }: ThemeProviderProps) {
  const theme = useMemo<ThemeContext>(() => ({
    colors: {
      primary: UI.COLORS.PRIMARY,
      secondary: UI.COLORS.SECONDARY,
      background: UI.COLORS.BACKGROUND,
      surface: UI.COLORS.SURFACE,
      surfaceHover: UI.COLORS.SURFACE_HOVER,
      success: UI.COLORS.SUCCESS,
      danger: UI.COLORS.DANGER,
      warning: UI.COLORS.WARNING,
      info: UI.COLORS.INFO,
      text: UI.COLORS.TEXT,
      textSecondary: UI.COLORS.TEXT_SECONDARY,
      border: UI.COLORS.BORDER,
    },
    typography: {
      primary: UI.TYPOGRAPHY.PRIMARY,
      mono: UI.TYPOGRAPHY.MONO,
    },
    spacing: {
      xs: UI.SPACING.XS,
      sm: UI.SPACING.SM,
      md: UI.SPACING.MD,
      lg: UI.SPACING.LG,
      xl: UI.SPACING.XL,
    },
    // PnL color: green for positive, red for negative
    getPnlColor: (value: number) => {
      if (value > 0) return UI.COLORS.SUCCESS;
      if (value < 0) return UI.COLORS.DANGER;
      return UI.COLORS.TEXT_SECONDARY;
    },
    // Confidence color: yellow for high, gradient to red for low
    getConfidenceColor: (confidence: number) => {
      if (confidence >= TRADING.FUTURES_MIN_CONFIDENCE) return UI.COLORS.PRIMARY; // Binance Yellow - FUTURES ready
      if (confidence >= TRADING.SPOT_MIN_CONFIDENCE) return UI.COLORS.SUCCESS; // Green - SPOT ready
      if (confidence >= 0.50) return UI.COLORS.WARNING; // Warning
      return UI.COLORS.DANGER; // Red - No trade
    },
    // Side color: green for buy/long, red for sell/short
    getSideColor: (side: "BUY" | "SELL" | "LONG" | "SHORT") => {
      if (side === "BUY" || side === "LONG") return UI.COLORS.SUCCESS;
      return UI.COLORS.DANGER;
    },
  }), []);

  return (
    <ThemeContext.Provider value={theme}>
      {children}
    </ThemeContext.Provider>
  );
}

// =============================================================================
// HOOK
// =============================================================================
export function useTheme() {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error("useTheme must be used within ThemeProvider");
  }
  return context;
}

// =============================================================================
// CSS VARIABLES INJECTION
// =============================================================================
export function ThemeStyles() {
  return (
    <style jsx global>{`
      :root {
        /* Sovereign Binance Edition Colors */
        --color-primary: ${UI.COLORS.PRIMARY};
        --color-secondary: ${UI.COLORS.SECONDARY};
        --color-background: ${UI.COLORS.BACKGROUND};
        --color-surface: ${UI.COLORS.SURFACE};
        --color-surface-hover: ${UI.COLORS.SURFACE_HOVER};
        --color-success: ${UI.COLORS.SUCCESS};
        --color-danger: ${UI.COLORS.DANGER};
        --color-warning: ${UI.COLORS.WARNING};
        --color-info: ${UI.COLORS.INFO};
        --color-text: ${UI.COLORS.TEXT};
        --color-text-secondary: ${UI.COLORS.TEXT_SECONDARY};
        --color-border: ${UI.COLORS.BORDER};

        /* Typography */
        --font-primary: ${UI.TYPOGRAPHY.PRIMARY};
        --font-mono: ${UI.TYPOGRAPHY.MONO};

        /* Spacing */
        --spacing-xs: ${UI.SPACING.XS};
        --spacing-sm: ${UI.SPACING.SM};
        --spacing-md: ${UI.SPACING.MD};
        --spacing-lg: ${UI.SPACING.LG};
        --spacing-xl: ${UI.SPACING.XL};

        /* Border Radius */
        --radius-sm: ${UI.BORDER_RADIUS.SM};
        --radius-md: ${UI.BORDER_RADIUS.MD};
        --radius-lg: ${UI.BORDER_RADIUS.LG};
        --radius-full: ${UI.BORDER_RADIUS.FULL};
      }

      body {
        background-color: var(--color-background);
        color: var(--color-text);
        font-family: var(--font-primary);
      }

      /* Data elements use mono font */
      .font-mono,
      [data-mono="true"],
      .price,
      .amount,
      .percentage {
        font-family: var(--font-mono);
      }

      /* PnL Colors */
      .pnl-positive { color: var(--color-success); }
      .pnl-negative { color: var(--color-danger); }
      .pnl-neutral { color: var(--color-text-secondary); }

      /* Side Colors */
      .side-buy, .side-long { color: var(--color-success); }
      .side-sell, .side-short { color: var(--color-danger); }

      /* Confidence Colors */
      .confidence-high { color: var(--color-primary); }
      .confidence-medium { color: var(--color-success); }
      .confidence-low { color: var(--color-warning); }
      .confidence-none { color: var(--color-danger); }
    `}</style>
  );
}

export default ThemeProvider;
