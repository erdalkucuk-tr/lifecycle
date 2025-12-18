/**
 * Property-based tests for formatting utilities.
 * 
 * **Feature: lifecycle-trading-system, Property 3: Decimal Precision Formatting**
 * **Validates: Requirements 2.3, 4.3, 7.6, 12.1, 12.2, 12.3**
 */

import { describe, it, expect } from 'vitest';
import fc from 'fast-check';
import {
    formatPrice,
    formatQuantity,
    formatBalance,
    formatPnL,
    formatPercentage,
    formatPnLPercentage,
    formatCurrency,
    formatCurrencyWithSign,
    FORMATTING_DECIMAL_PLACES
} from '../utils/formatting';

describe('Formatting Utilities - Property Tests', () => {
    /**
     * **Feature: lifecycle-trading-system, Property 3: Decimal Precision Formatting**
     * 
     * For any price, quantity, or balance value displayed in UI, 
     * the formatted string SHALL contain exactly 6 decimal places.
     */
    describe('Property 3: Decimal Precision Formatting', () => {
        it('formatPrice should always produce exactly 6 decimal places', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: 0, max: 1000000, noNaN: true }),
                    (value) => {
                        const formatted = formatPrice(value);
                        const parts = formatted.split('.');
                        
                        // Must have decimal point
                        expect(parts.length).toBe(2);
                        // Must have exactly 6 decimal places
                        expect(parts[1].length).toBe(FORMATTING_DECIMAL_PLACES);
                    }
                ),
                { numRuns: 100 }
            );
        });

        it('formatQuantity should always produce exactly 6 decimal places', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: 0, max: 1000000, noNaN: true }),
                    (value) => {
                        const formatted = formatQuantity(value);
                        const parts = formatted.split('.');
                        
                        expect(parts.length).toBe(2);
                        expect(parts[1].length).toBe(FORMATTING_DECIMAL_PLACES);
                    }
                ),
                { numRuns: 100 }
            );
        });

        it('formatBalance should always produce exactly 6 decimal places', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: 0, max: 1000000, noNaN: true }),
                    (value) => {
                        const formatted = formatBalance(value);
                        const parts = formatted.split('.');
                        
                        expect(parts.length).toBe(2);
                        expect(parts[1].length).toBe(FORMATTING_DECIMAL_PLACES);
                    }
                ),
                { numRuns: 100 }
            );
        });

        it('formatPnL should always produce exactly 6 decimal places', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: -1000000, max: 1000000, noNaN: true }),
                    (value) => {
                        const formatted = formatPnL(value);
                        // Remove sign prefix if present
                        const numericPart = formatted.replace(/^[+-]/, '');
                        const parts = numericPart.split('.');
                        
                        expect(parts.length).toBe(2);
                        expect(parts[1].length).toBe(FORMATTING_DECIMAL_PLACES);
                    }
                ),
                { numRuns: 100 }
            );
        });

        it('formatting functions should handle string inputs correctly', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: 0, max: 1000000, noNaN: true }),
                    (value) => {
                        const stringValue = value.toString();
                        const formattedFromNumber = formatPrice(value);
                        const formattedFromString = formatPrice(stringValue);
                        
                        // Both should produce valid 6 decimal place output
                        const partsFromNumber = formattedFromNumber.split('.');
                        const partsFromString = formattedFromString.split('.');
                        
                        expect(partsFromNumber[1].length).toBe(FORMATTING_DECIMAL_PLACES);
                        expect(partsFromString[1].length).toBe(FORMATTING_DECIMAL_PLACES);
                    }
                ),
                { numRuns: 100 }
            );
        });

        it('formatting functions should handle null/undefined as 0', () => {
            fc.assert(
                fc.property(
                    fc.constantFrom(null, undefined),
                    (value) => {
                        const formatted = formatPrice(value);
                        expect(formatted).toBe('0.000000');
                    }
                ),
                { numRuns: 10 }
            );
        });

        it('formatPercentage should always produce exactly 2 decimal places with % suffix', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: -100, max: 1000, noNaN: true }),
                    (value) => {
                        const formatted = formatPercentage(value);
                        
                        // Must end with %
                        expect(formatted.endsWith('%')).toBe(true);
                        
                        // Remove % and check decimal places
                        const numericPart = formatted.slice(0, -1);
                        const parts = numericPart.split('.');
                        
                        expect(parts.length).toBe(2);
                        expect(parts[1].length).toBe(2);
                    }
                ),
                { numRuns: 100 }
            );
        });

        it('formatCurrency should always produce exactly 2 decimal places with $ prefix', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: 0, max: 1000000, noNaN: true }),
                    (value) => {
                        const formatted = formatCurrency(value);
                        
                        // Must start with $
                        expect(formatted.startsWith('$')).toBe(true);
                        
                        // Remove $ and check decimal places
                        const numericPart = formatted.slice(1);
                        const parts = numericPart.split('.');
                        
                        expect(parts.length).toBe(2);
                        expect(parts[1].length).toBe(2);
                    }
                ),
                { numRuns: 100 }
            );
        });
    });

    describe('Sign Handling Properties', () => {
        it('formatPnL should add + prefix for positive values only', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: Math.fround(0.001), max: Math.fround(100000), noNaN: true }),
                    (value) => {
                        const formatted = formatPnL(value);
                        expect(formatted.startsWith('+')).toBe(true);
                    }
                ),
                { numRuns: 100 }
            );
        });

        it('formatPnL should not add + prefix for negative or zero values', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: Math.fround(-100000), max: 0, noNaN: true }),
                    (value) => {
                        const formatted = formatPnL(value);
                        expect(formatted.startsWith('+')).toBe(false);
                    }
                ),
                { numRuns: 100 }
            );
        });

        it('formatCurrencyWithSign should handle positive values correctly', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: Math.fround(0.01), max: Math.fround(100000), noNaN: true }),
                    (value) => {
                        const formatted = formatCurrencyWithSign(value);
                        expect(formatted.startsWith('+$')).toBe(true);
                    }
                ),
                { numRuns: 100 }
            );
        });

        it('formatCurrencyWithSign should handle negative values correctly', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: Math.fround(-100000), max: Math.fround(-0.01), noNaN: true }),
                    (value) => {
                        const formatted = formatCurrencyWithSign(value);
                        expect(formatted.startsWith('-$')).toBe(true);
                    }
                ),
                { numRuns: 100 }
            );
        });
    });

    describe('Consistency Properties', () => {
        it('all 6-decimal formatters should produce consistent output for same input', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: 0, max: 1000000, noNaN: true }),
                    (value) => {
                        const priceFormatted = formatPrice(value);
                        const quantityFormatted = formatQuantity(value);
                        const balanceFormatted = formatBalance(value);
                        
                        // All should produce the same output for the same input
                        expect(priceFormatted).toBe(quantityFormatted);
                        expect(quantityFormatted).toBe(balanceFormatted);
                    }
                ),
                { numRuns: 100 }
            );
        });

        it('formatting should be idempotent when re-parsing', () => {
            fc.assert(
                fc.property(
                    fc.float({ min: 0, max: 1000000, noNaN: true }),
                    (value) => {
                        const formatted1 = formatPrice(value);
                        const formatted2 = formatPrice(formatted1);
                        
                        // Formatting the formatted string should produce same result
                        expect(formatted1).toBe(formatted2);
                    }
                ),
                { numRuns: 100 }
            );
        });
    });
});
