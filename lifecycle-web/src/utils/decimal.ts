/**
 * Decimal.js utility wrapper for financial operations
 * Provides consistent decimal arithmetic across the frontend
 */
import Decimal from 'decimal.js';

// Configure Decimal for financial operations
Decimal.set({
    precision: 20,
    rounding: Decimal.ROUND_DOWN,
    toExpNeg: -9,
    toExpPos: 20,
});

/**
 * Safely parse a string/number/Decimal to Decimal
 * Replaces parseFloat for financial calculations
 */
export function toDecimal(value: Decimal | string | number | undefined | null): Decimal {
    if (value === undefined || value === null || value === '') {
        return new Decimal(0);
    }
    if (value instanceof Decimal) {
        return value;
    }
    try {
        return new Decimal(value);
    } catch {
        return new Decimal(0);
    }
}

/**
 * Convert Decimal back to number for display/components that need numbers
 */
export function toNumber(value: Decimal | string | number | undefined | null): number {
    if (value === undefined || value === null) {
        return 0;
    }
    if (value instanceof Decimal) {
        return value.toNumber();
    }
    return toDecimal(value).toNumber();
}

/**
 * Format Decimal for display with specified precision
 */
export function formatDecimal(value: Decimal | string | number, decimals: number = 2): string {
    const dec = value instanceof Decimal ? value : toDecimal(value);
    return dec.toFixed(decimals);
}

/**
 * Compare two values
 */
export function decimalGt(a: Decimal | string | number, b: Decimal | string | number): boolean {
    return toDecimal(a).gt(toDecimal(b));
}

export function decimalLt(a: Decimal | string | number, b: Decimal | string | number): boolean {
    return toDecimal(a).lt(toDecimal(b));
}

export function decimalEq(a: Decimal | string | number, b: Decimal | string | number): boolean {
    return toDecimal(a).eq(toDecimal(b));
}

/**
 * Basic arithmetic
 */
export function decimalAdd(a: Decimal | string | number, b: Decimal | string | number): Decimal {
    return toDecimal(a).plus(toDecimal(b));
}

export function decimalSub(a: Decimal | string | number, b: Decimal | string | number): Decimal {
    return toDecimal(a).minus(toDecimal(b));
}

export function decimalMul(a: Decimal | string | number, b: Decimal | string | number): Decimal {
    return toDecimal(a).times(toDecimal(b));
}

export function decimalDiv(a: Decimal | string | number, b: Decimal | string | number): Decimal {
    const divisor = toDecimal(b);
    if (divisor.isZero()) {
        return new Decimal(0);
    }
    return toDecimal(a).dividedBy(divisor);
}

// Re-export Decimal class for direct usage
export { Decimal };
