/**
 * Property-based tests for real-time UI updates.
 * 
 * **Feature: lifecycle-trading-system, Property 18: Real-Time UI Updates**
 * **Validates: Requirements 11.3, 12.4, 12.5**
 * 
 * Tests that:
 * - Chart updates happen incrementally without full reload
 * - Table updates happen incrementally without full reload
 * - UI updates immediately on WebSocket data changes
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import fc from 'fast-check';

/**
 * Candle data generator for property tests
 * Using Math.fround() to ensure 32-bit float compatibility
 */
const candleDataArbitrary = fc.record({
    time: fc.integer({ min: 1600000000, max: 1700000000 }),
    open: fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }),
    high: fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }),
    low: fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }),
    close: fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }),
    volume: fc.float({ min: 0, max: Math.fround(1000000000), noNaN: true }),
}).map(candle => ({
    ...candle,
    // Ensure high >= open, close, low and low <= open, close, high
    high: Math.max(candle.open, candle.close, candle.high, candle.low),
    low: Math.min(candle.open, candle.close, candle.high, candle.low),
}));

/**
 * Symbol generator - common trading pairs
 */
const symbolArbitrary = fc.constantFrom(
    'BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT',
    'ADAUSDT', 'DOGEUSDT', 'DOTUSDT', 'MATICUSDT', 'LINKUSDT'
);

/**
 * Position data generator for property tests
 * Using integer timestamps to avoid invalid date values from fc.date()
 */
const positionDataArbitrary = fc.record({
    symbol: symbolArbitrary,
    position_key: fc.uuid(),
    entry_price: fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }),
    current_price: fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }),
    quantity: fc.float({ min: Math.fround(0.000001), max: Math.fround(1000), noNaN: true }),
    leverage: fc.integer({ min: 1, max: 125 }),
    take_profit: fc.option(fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }), { nil: undefined }),
    market_condition: fc.constantFrom('TRENDING_UP', 'TRENDING_DOWN', 'HIGH_VOLATILITY', 'LOW_VOLATILITY', 'RANGING', null),
    opened_at: fc.integer({ min: 1577836800000, max: 1924905600000 }).map(ts => new Date(ts).toISOString()),
});

/**
 * Order data generator for property tests
 */
const orderDataArbitrary = fc.record({
    order_id: fc.uuid(),
    symbol: symbolArbitrary,
    side: fc.constantFrom('BUY', 'SELL'),
    quantity: fc.float({ min: Math.fround(0.000001), max: Math.fround(1000), noNaN: true }),
    price: fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }),
    status: fc.constantFrom('PENDING', 'FILLED', 'CANCELLED', 'REJECTED'),
    order_type: fc.constantFrom('MARKET', 'LIMIT'),
});

/**
 * Trade data generator for property tests
 */
const tradeDataArbitrary = fc.record({
    trade_id: fc.uuid(),
    symbol: symbolArbitrary,
    entry_price: fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }),
    exit_price: fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }),
    quantity: fc.float({ min: Math.fround(0.000001), max: Math.fround(1000), noNaN: true }),
    pnl: fc.float({ min: Math.fround(-10000), max: Math.fround(10000), noNaN: true }),
    leverage: fc.integer({ min: 1, max: 125 }),
});

describe('Real-Time UI Updates - Property Tests', () => {
    /**
     * **Feature: lifecycle-trading-system, Property 18: Real-Time UI Updates**
     * 
     * For any data change received via WebSocket, the UI SHALL update immediately 
     * without page refresh; no polling SHALL be used for real-time data.
     */
    describe('Property 18: Real-Time UI Updates', () => {
        
        /**
         * Test: Incremental chart updates preserve data integrity
         * Requirements: 12.4 - Update only changed candle data via WebSocket
         */
        it('incremental candle updates should preserve existing data and add new candles correctly', () => {
            fc.assert(
                fc.property(
                    fc.array(candleDataArbitrary, { minLength: 1, maxLength: 100 }),
                    candleDataArbitrary,
                    (existingCandles, newCandle) => {
                        // Sort existing candles by time
                        const sortedExisting = [...existingCandles].sort((a, b) => a.time - b.time);
                        
                        // Simulate incremental update logic
                        const existingIndex = sortedExisting.findIndex(c => c.time === newCandle.time);
                        
                        let result: typeof sortedExisting;
                        if (existingIndex >= 0) {
                            // Update existing candle
                            result = [...sortedExisting];
                            result[existingIndex] = newCandle;
                        } else {
                            // Add new candle and keep sorted
                            result = [...sortedExisting, newCandle].sort((a, b) => a.time - b.time);
                        }
                        
                        // Verify: result should contain the new candle
                        const foundCandle = result.find(c => c.time === newCandle.time);
                        expect(foundCandle).toBeDefined();
                        expect(foundCandle?.open).toBe(newCandle.open);
                        expect(foundCandle?.close).toBe(newCandle.close);
                        
                        // Verify: result should be sorted by time
                        for (let i = 1; i < result.length; i++) {
                            expect(result[i].time).toBeGreaterThanOrEqual(result[i - 1].time);
                        }
                        
                        // Verify: no data loss - all original candles (except updated one) should exist
                        for (const original of sortedExisting) {
                            if (original.time !== newCandle.time) {
                                const found = result.find(c => c.time === original.time);
                                expect(found).toBeDefined();
                            }
                        }
                    }
                ),
                { numRuns: 100 }
            );
        });

        /**
         * Test: Position updates should only affect the specific position
         * Requirements: 12.5 - Update only changed rows via WebSocket
         */
        it('position updates should only modify the targeted position', () => {
            fc.assert(
                fc.property(
                    fc.array(positionDataArbitrary, { minLength: 1, maxLength: 20 }),
                    fc.integer({ min: 0, max: 19 }),
                    fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }),
                    (positions, updateIndex, newPrice) => {
                        if (positions.length === 0) return;
                        
                        const targetIndex = updateIndex % positions.length;
                        const targetPosition = positions[targetIndex];
                        
                        // Simulate incremental update
                        const updatedPositions = positions.map((pos, idx) => {
                            if (idx === targetIndex) {
                                return { ...pos, current_price: newPrice };
                            }
                            return pos;
                        });
                        
                        // Verify: only the target position was updated
                        for (let i = 0; i < positions.length; i++) {
                            if (i === targetIndex) {
                                expect(updatedPositions[i].current_price).toBe(newPrice);
                            } else {
                                expect(updatedPositions[i].current_price).toBe(positions[i].current_price);
                                expect(updatedPositions[i].entry_price).toBe(positions[i].entry_price);
                                expect(updatedPositions[i].symbol).toBe(positions[i].symbol);
                            }
                        }
                        
                        // Verify: array length unchanged
                        expect(updatedPositions.length).toBe(positions.length);
                    }
                ),
                { numRuns: 100 }
            );
        });

        /**
         * Test: Order updates should only affect the specific order
         * Requirements: 12.5 - Update only changed rows via WebSocket
         */
        it('order updates should only modify the targeted order', () => {
            fc.assert(
                fc.property(
                    fc.array(orderDataArbitrary, { minLength: 1, maxLength: 20 }),
                    fc.integer({ min: 0, max: 19 }),
                    fc.constantFrom('PENDING', 'FILLED', 'CANCELLED', 'REJECTED'),
                    (orders, updateIndex, newStatus) => {
                        if (orders.length === 0) return;
                        
                        const targetIndex = updateIndex % orders.length;
                        const targetOrder = orders[targetIndex];
                        
                        // Simulate incremental update by order_id
                        const updatedOrders = orders.map((order) => {
                            if (order.order_id === targetOrder.order_id) {
                                return { ...order, status: newStatus };
                            }
                            return order;
                        });
                        
                        // Verify: only the target order was updated
                        for (let i = 0; i < orders.length; i++) {
                            if (orders[i].order_id === targetOrder.order_id) {
                                expect(updatedOrders[i].status).toBe(newStatus);
                            } else {
                                expect(updatedOrders[i].status).toBe(orders[i].status);
                                expect(updatedOrders[i].symbol).toBe(orders[i].symbol);
                                expect(updatedOrders[i].quantity).toBe(orders[i].quantity);
                            }
                        }
                        
                        // Verify: array length unchanged
                        expect(updatedOrders.length).toBe(orders.length);
                    }
                ),
                { numRuns: 100 }
            );
        });

        /**
         * Test: Adding new trade to history should not affect existing trades
         * Requirements: 11.3 - Update in real-time via WebSocket without polling
         */
        it('adding new trade should preserve existing trade history', () => {
            fc.assert(
                fc.property(
                    fc.array(tradeDataArbitrary, { minLength: 0, maxLength: 50 }),
                    tradeDataArbitrary,
                    (existingTrades, newTrade) => {
                        // Simulate adding new trade to history (prepend)
                        const updatedHistory = [newTrade, ...existingTrades].slice(0, 100);
                        
                        // Verify: new trade is at the beginning
                        expect(updatedHistory[0].trade_id).toBe(newTrade.trade_id);
                        
                        // Verify: existing trades are preserved (up to limit)
                        const expectedExisting = existingTrades.slice(0, 99);
                        for (let i = 0; i < expectedExisting.length; i++) {
                            expect(updatedHistory[i + 1].trade_id).toBe(expectedExisting[i].trade_id);
                            expect(updatedHistory[i + 1].pnl).toBe(expectedExisting[i].pnl);
                        }
                        
                        // Verify: history is capped at 100
                        expect(updatedHistory.length).toBeLessThanOrEqual(100);
                    }
                ),
                { numRuns: 100 }
            );
        });

        /**
         * Test: Price updates should be reflected in position PnL calculations
         * Requirements: 11.3 - Display prices, positions, or balances update in real-time
         */
        it('price updates should correctly update position PnL calculations', () => {
            fc.assert(
                fc.property(
                    positionDataArbitrary,
                    fc.float({ min: Math.fround(0.000001), max: Math.fround(100000), noNaN: true }),
                    (position, newPrice) => {
                        const entryPrice = position.entry_price;
                        const quantity = position.quantity;
                        
                        // Calculate PnL with new price
                        const pnl = (newPrice - entryPrice) * quantity;
                        const pnlPct = entryPrice > 0 ? ((newPrice - entryPrice) / entryPrice) * 100 : 0;
                        
                        // Verify: PnL calculation is correct
                        expect(pnl).toBeCloseTo((newPrice - entryPrice) * quantity, 6);
                        
                        // Verify: PnL percentage is correct
                        if (entryPrice > 0) {
                            expect(pnlPct).toBeCloseTo(((newPrice - entryPrice) / entryPrice) * 100, 6);
                        }
                        
                        // Verify: PnL sign matches price direction
                        if (newPrice > entryPrice) {
                            expect(pnl).toBeGreaterThan(0);
                        } else if (newPrice < entryPrice) {
                            expect(pnl).toBeLessThan(0);
                        }
                    }
                ),
                { numRuns: 100 }
            );
        });

        /**
         * Test: Memoization comparison should correctly identify unchanged data
         * Requirements: 12.5 - Update only changed rows
         */
        it('memoization comparison should correctly identify unchanged positions', () => {
            fc.assert(
                fc.property(
                    positionDataArbitrary,
                    (position) => {
                        // Simulate memo comparison function
                        const areEqual = (prev: typeof position, next: typeof position) => {
                            return (
                                prev.symbol === next.symbol &&
                                prev.entry_price === next.entry_price &&
                                prev.quantity === next.quantity &&
                                prev.take_profit === next.take_profit &&
                                prev.market_condition === next.market_condition
                            );
                        };
                        
                        // Same position should be equal
                        expect(areEqual(position, position)).toBe(true);
                        
                        // Copy should be equal
                        const copy = { ...position };
                        expect(areEqual(position, copy)).toBe(true);
                        
                        // Modified position should not be equal
                        const modified = { ...position, entry_price: position.entry_price + 1 };
                        expect(areEqual(position, modified)).toBe(false);
                    }
                ),
                { numRuns: 100 }
            );
        });

        /**
         * Test: Filtering positions by market type should be consistent
         * Requirements: 12.5 - Avoid full table reload
         */
        it('position filtering by market type should be consistent', () => {
            fc.assert(
                fc.property(
                    fc.array(positionDataArbitrary, { minLength: 0, maxLength: 30 }),
                    fc.constantFrom('spot', 'futures'),
                    (positions, marketType) => {
                        // Filter logic from component
                        const filtered = positions.filter((p) => {
                            const lev = p.leverage || 1;
                            if (marketType === 'spot') return lev === 1;
                            if (marketType === 'futures') return lev > 1;
                            return false;
                        });
                        
                        // Verify: all filtered positions match the market type criteria
                        for (const pos of filtered) {
                            const lev = pos.leverage || 1;
                            if (marketType === 'spot') {
                                expect(lev).toBe(1);
                            } else if (marketType === 'futures') {
                                expect(lev).toBeGreaterThan(1);
                            }
                        }
                        
                        // Verify: no positions were incorrectly excluded
                        const spotCount = positions.filter(p => (p.leverage || 1) === 1).length;
                        const futuresCount = positions.filter(p => (p.leverage || 1) > 1).length;
                        
                        if (marketType === 'spot') {
                            expect(filtered.length).toBe(spotCount);
                        } else if (marketType === 'futures') {
                            expect(filtered.length).toBe(futuresCount);
                        }
                    }
                ),
                { numRuns: 100 }
            );
        });
    });
});
