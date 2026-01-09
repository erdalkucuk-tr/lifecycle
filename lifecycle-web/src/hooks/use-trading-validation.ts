/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                    🏛️ TRADING VALIDATION HOOK                                ║
 * ║                    Merkezi Trading Kuralları                                 ║
 * ╠══════════════════════════════════════════════════════════════════════════════╣
 * ║  Bu hook merkezi konfigürasyondaki trading kurallarını uygular.              ║
 * ║  - Confidence gates (SPOT: 75%, FUTURES: 98%)                                ║
 * ║  - Reserve ratio (1/3 locked)                                                ║
 * ║  - Position limits                                                           ║
 * ║  - Minimum trade amount                                                      ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */

import { useMemo, useCallback } from "react";
import { TRADING } from "@/lib/constants";
import { TRADING_THRESHOLDS } from "@/lib/config";
import { usePortfolioStore, selectTotalValue } from "@/store";
import { useTradingStore, selectPositions } from "@/store";

// =============================================================================
// TYPES
// =============================================================================
interface ValidationResult {
  valid: boolean;
  error?: string;
  warnings: string[];
}

interface TradeParams {
  symbol: string;
  side: "BUY" | "SELL";
  amount: number;
  confidence?: number;
  isFutures?: boolean;
  leverage?: number;
}

// =============================================================================
// HOOK
// =============================================================================
export function useTradingValidation() {
  const totalBalance = usePortfolioStore(selectTotalValue);
  const positions = useTradingStore(selectPositions);

  // Calculate available balance (respecting 1/3 reserve)
  const availableBalance = useMemo(() => {
    return totalBalance * TRADING.USABLE_RATIO;
  }, [totalBalance]);

  // Calculate reserve balance
  const reserveBalance = useMemo(() => {
    return totalBalance * TRADING.RESERVE_RATIO;
  }, [totalBalance]);

  // Check if can open new position
  const canOpenNewPosition = useMemo(() => {
    return positions.length < TRADING.MAX_POSITIONS;
  }, [positions.length]);

  // Get positions for a specific symbol
  const getSymbolPositionCount = useCallback((symbol: string) => {
    return positions.filter(p => p.symbol === symbol).length;
  }, [positions]);

  // Validate confidence for trade type
  const validateConfidence = useCallback((confidence: number, isFutures: boolean): ValidationResult => {
    const warnings: string[] = [];
    
    if (isFutures) {
      if (confidence < TRADING.FUTURES_MIN_CONFIDENCE) {
        return {
          valid: false,
          error: `FUTURES için minimum ${TRADING.FUTURES_MIN_CONFIDENCE * 100}% güven skoru gerekli. Mevcut: ${(confidence * 100).toFixed(1)}%`,
          warnings,
        };
      }
    } else {
      if (confidence < TRADING.SPOT_MIN_CONFIDENCE) {
        return {
          valid: false,
          error: `SPOT için minimum ${TRADING.SPOT_MIN_CONFIDENCE * 100}% güven skoru gerekli. Mevcut: ${(confidence * 100).toFixed(1)}%`,
          warnings,
        };
      }
      
      // Warning if close to futures threshold
      if (confidence >= 0.90 && confidence < TRADING.FUTURES_MIN_CONFIDENCE) {
        warnings.push(`Güven skoru ${(confidence * 100).toFixed(1)}% - FUTURES için ${TRADING.FUTURES_MIN_CONFIDENCE * 100}% gerekli`);
      }
    }

    return { valid: true, warnings };
  }, []);

  // Validate trade amount
  const validateAmount = useCallback((amount: number, isBuy: boolean): ValidationResult => {
    const warnings: string[] = [];

    // Minimum trade amount check
    if (amount < TRADING.MIN_TRADE_AMOUNT) {
      return {
        valid: false,
        error: `Minimum işlem tutarı ${TRADING.MIN_TRADE_AMOUNT} USDT`,
        warnings,
      };
    }

    // Reserve check for BUY orders
    if (isBuy) {
      if (amount > availableBalance) {
        return {
          valid: false,
          error: `Yetersiz bakiye. Kullanılabilir: ${availableBalance.toFixed(2)} USDT (1/3 rezerv koruması)`,
          warnings,
        };
      }

      // Warning if using more than 50% of available
      if (amount > availableBalance * 0.5) {
        warnings.push(`Bu işlem kullanılabilir bakiyenin %${((amount / availableBalance) * 100).toFixed(0)}'ini kullanacak`);
      }
    }

    return { valid: true, warnings };
  }, [availableBalance]);

  // Validate position limits
  const validatePositionLimits = useCallback((symbol: string): ValidationResult => {
    const warnings: string[] = [];

    // Max total positions
    if (!canOpenNewPosition) {
      return {
        valid: false,
        error: `Maksimum pozisyon sayısına ulaşıldı (${TRADING.MAX_POSITIONS})`,
        warnings,
      };
    }

    // Max positions per symbol
    const symbolCount = getSymbolPositionCount(symbol);
    if (symbolCount >= TRADING.MAX_POSITIONS_PER_SYMBOL) {
      return {
        valid: false,
        error: `${symbol} için maksimum pozisyon sayısına ulaşıldı (${TRADING.MAX_POSITIONS_PER_SYMBOL})`,
        warnings,
      };
    }

    // Warning if approaching limit
    if (symbolCount === TRADING.MAX_POSITIONS_PER_SYMBOL - 1) {
      warnings.push(`${symbol} için son pozisyon hakkı`);
    }

    return { valid: true, warnings };
  }, [canOpenNewPosition, getSymbolPositionCount]);

  // Full trade validation
  const validateTrade = useCallback((params: TradeParams): ValidationResult => {
    const { symbol, side, amount, confidence, isFutures = false } = params;
    const allWarnings: string[] = [];

    // 1. Confidence validation (if provided)
    if (confidence !== undefined) {
      const confResult = validateConfidence(confidence, isFutures);
      if (!confResult.valid) return confResult;
      allWarnings.push(...confResult.warnings);
    }

    // 2. Amount validation
    const amountResult = validateAmount(amount, side === "BUY");
    if (!amountResult.valid) return amountResult;
    allWarnings.push(...amountResult.warnings);

    // 3. Position limits (only for BUY)
    if (side === "BUY") {
      const posResult = validatePositionLimits(symbol);
      if (!posResult.valid) return posResult;
      allWarnings.push(...posResult.warnings);
    }

    return { valid: true, warnings: allWarnings };
  }, [validateConfidence, validateAmount, validatePositionLimits]);

  // Get recommended trade type based on confidence
  const getRecommendedTradeType = useCallback((confidence: number): "FUTURES" | "SPOT" | "NO_TRADE" => {
    if (confidence >= TRADING.FUTURES_MIN_CONFIDENCE) return "FUTURES";
    if (confidence >= TRADING.SPOT_MIN_CONFIDENCE) return "SPOT";
    return "NO_TRADE";
  }, []);

  // Calculate max trade amount
  const getMaxTradeAmount = useCallback(() => {
    return availableBalance;
  }, [availableBalance]);

  return {
    // State
    totalBalance,
    availableBalance,
    reserveBalance,
    canOpenNewPosition,
    positionCount: positions.length,
    maxPositions: TRADING.MAX_POSITIONS,

    // Thresholds (from central config)
    thresholds: TRADING_THRESHOLDS,
    minTradeAmount: TRADING.MIN_TRADE_AMOUNT,
    reserveRatio: TRADING.RESERVE_RATIO,

    // Validation functions
    validateTrade,
    validateConfidence,
    validateAmount,
    validatePositionLimits,

    // Helpers
    getRecommendedTradeType,
    getMaxTradeAmount,
    getSymbolPositionCount,
  };
}

export default useTradingValidation;
