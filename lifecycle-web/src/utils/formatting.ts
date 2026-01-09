import { toNumber } from "./decimal";
/**
 * Formatting utilities for consistent decimal precision across the application.
 * All financial values (prices, quantities, balances) are displayed with 6 decimal places.
 * 
 * **Feature: lifecycle-trading-system**
 * **Validates: Requirements 2.3, 4.3, 7.6, 12.1, 12.2, 12.3**
 */

const DECIMAL_PLACES = 6;

/**
 * Format a price value with 6 decimal places.
 * Used for displaying entry prices, current prices, exit prices, etc.
 * 
 * @param value - The price value to format (number, string, or null/undefined)
 * @returns Formatted string with exactly 6 decimal places
 * 
 * @example
 * formatPrice(123.456789012) // "123.456789"
 * formatPrice(100) // "100.000000"
 * formatPrice("50.5") // "50.500000"
 * formatPrice(null) // "0.000000"
 */
export function formatPrice(value: number | string | null | undefined): string {
    const numValue = parseNumericValue(value);
    return numValue.toFixed(DECIMAL_PLACES);
}

/**
 * Format a quantity value with 6 decimal places.
 * Used for displaying position sizes, order quantities, etc.
 * 
 * @param value - The quantity value to format (number, string, or null/undefined)
 * @returns Formatted string with exactly 6 decimal places
 * 
 * @example
 * formatQuantity(0.00123456789) // "0.001235"
 * formatQuantity(10) // "10.000000"
 * formatQuantity("5.5") // "5.500000"
 */
export function formatQuantity(value: number | string | null | undefined): string {
    const numValue = parseNumericValue(value);
    return numValue.toFixed(DECIMAL_PLACES);
}

/**
 * Format a balance value with 6 decimal places.
 * Used for displaying account balances, equity, reserved amounts, etc.
 * 
 * @param value - The balance value to format (number, string, or null/undefined)
 * @returns Formatted string with exactly 6 decimal places
 * 
 * @example
 * formatBalance(1000.123456789) // "1000.123457"
 * formatBalance(300) // "300.000000"
 * formatBalance("250.5") // "250.500000"
 */
export function formatBalance(value: number | string | null | undefined): string {
    const numValue = parseNumericValue(value);
    return numValue.toFixed(DECIMAL_PLACES);
}

/**
 * Format a PnL (Profit and Loss) value with 6 decimal places.
 * Includes sign prefix for positive values.
 * 
 * @param value - The PnL value to format
 * @returns Formatted string with sign and 6 decimal places
 * 
 * @example
 * formatPnL(50.123456) // "+50.123456"
 * formatPnL(-25.5) // "-25.500000"
 * formatPnL(0) // "0.000000"
 */
export function formatPnL(value: number | string | null | undefined): string {
    const numValue = parseNumericValue(value);
    const formatted = numValue.toFixed(DECIMAL_PLACES);
    return numValue > 0 ? `+${formatted}` : formatted;
}

/**
 * Format a percentage value with 2 decimal places.
 * Used for PnL percentages, change percentages, etc.
 * 
 * @param value - The percentage value to format
 * @returns Formatted string with 2 decimal places and % suffix
 * 
 * @example
 * formatPercentage(5.5678) // "5.57%"
 * formatPercentage(-2.1) // "-2.10%"
 */
export function formatPercentage(value: number | string | null | undefined): string {
    const numValue = parseNumericValue(value);
    return `${numValue.toFixed(2)}%`;
}

/**
 * Format a percentage value with sign prefix.
 * 
 * @param value - The percentage value to format
 * @returns Formatted string with sign, 2 decimal places and % suffix
 * 
 * @example
 * formatPnLPercentage(5.5678) // "+5.57%"
 * formatPnLPercentage(-2.1) // "-2.10%"
 */
export function formatPnLPercentage(value: number | string | null | undefined): string {
    const numValue = parseNumericValue(value);
    const formatted = numValue.toFixed(2);
    return numValue > 0 ? `+${formatted}%` : `${formatted}%`;
}

/**
 * Format a currency value (USD) with 2 decimal places.
 * Used for displaying dollar amounts in summaries.
 * 
 * @param value - The currency value to format
 * @returns Formatted string with $ prefix and 2 decimal places
 * 
 * @example
 * formatCurrency(1234.567) // "$1234.57"
 * formatCurrency(100) // "$100.00"
 */
export function formatCurrency(value: number | string | null | undefined): string {
    const numValue = parseNumericValue(value);
    return `$${numValue.toFixed(2)}`;
}

/**
 * Format a currency value (USD) with 6 decimal places.
 * Used for detailed position analysis.
 */
export function formatCurrency6(value: number | string | null | undefined): string {
    const numValue = parseNumericValue(value);
    return `$${numValue.toFixed(6)}`;
}

/**
 * Format a currency value with sign prefix.
 * 
 * @param value - The currency value to format
 * @returns Formatted string with sign, $ prefix and 2 decimal places
 * 
 * @example
 * formatCurrencyWithSign(50.5) // "+$50.50"
 * formatCurrencyWithSign(-25) // "-$25.00"
 */
export function formatCurrencyWithSign(value: number | string | null | undefined): string {
    const numValue = parseNumericValue(value);
    const absFormatted = Math.abs(numValue).toFixed(2);
    if (numValue > 0) return `+$${absFormatted}`;
    if (numValue < 0) return `-$${absFormatted}`;
    return `$${absFormatted}`;
}

/**
 * Parse a value to a number, handling various input types.
 * Returns 0 for invalid/null/undefined values.
 * 
 * @param value - The value to parse
 * @returns Parsed number or 0 if invalid
 */
function parseNumericValue(value: number | string | null | undefined): number {
    if (value === null || value === undefined) {
        return 0;
    }

    const numValue = typeof value === 'string' ? toNumber(value) : value;

    if (isNaN(numValue) || !isFinite(numValue)) {
        return 0;
    }

    return numValue;
}

/**
 * Get the number of decimal places used for formatting.
 * Useful for configuration and testing.
 */
export const FORMATTING_DECIMAL_PLACES = DECIMAL_PLACES;
