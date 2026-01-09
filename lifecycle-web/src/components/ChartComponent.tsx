"use client";

import { useEffect, useRef, useState, useCallback } from 'react';
import {
    createChart,
    ColorType,
    IChartApi,
    UTCTimestamp,
    CrosshairMode,
    ISeriesApi,
    CandlestickData,
    HistogramData
} from 'lightweight-charts';
import { UI } from '@/lib/constants';

/**
 * Candle data structure for chart
 * Requirements: 12.4 - Update via WebSocket without full chart reload
 */
export interface CandleData {
    time: number;
    open: number;
    high: number;
    low: number;
    close: number;
    volume?: number;
    color?: string;
}

interface ChartProps {
    symbol: string; // Unique identifier to force reset on change
    data: CandleData[];
    colors?: {
        backgroundColor?: string;
        textColor?: string;
        upColor?: string;
        downColor?: string;
        wickUpColor?: string;
        wickDownColor?: string;
    };
    height?: number;
    markers?: {
        time: number;
        position: 'aboveBar' | 'belowBar' | 'inBar';
        color: string;
        shape: 'circle' | 'square' | 'arrowUp' | 'arrowDown';
        text: string;
    }[];
    activeSignal?: any;
    /**
     * Callback to receive the incremental update function
     * Requirements: 12.4 - Incremental chart updates via WebSocket
     */
    onChartReady?: (updateFn: ChartUpdateFunctions) => void;
}

/**
 * Functions exposed for incremental chart updates
 * Requirements: 12.4 - Update only changed candle data via WebSocket
 */
export interface ChartUpdateFunctions {
    /**
     * Update or add a single candle without full chart reload
     * If candle with same time exists, it updates; otherwise adds new candle
     */
    updateCandle: (candle: CandleData) => void;
    /**
     * Update multiple candles incrementally
     */
    updateCandles: (candles: CandleData[]) => void;
    /**
     * Get the last candle time for comparison
     */
    getLastCandleTime: () => number | null;
}

// Simple Moving Average Calculator
const calculateMA = (data: any[], period: number) => {
    const maData = [];
    for (let i = 0; i < data.length; i++) {
        if (i < period - 1) {
            continue; // Not enough data
        }
        let sum = 0;
        for (let j = 0; j < period; j++) {
            sum += data[i - j].close;
        }
        maData.push({
            time: data[i].time,
            value: sum / period,
        });
    }
    return maData;
};

// SuperTrend Calculator
const calculateSuperTrend = (data: any[], period: number = 10, multiplier: number = 3) => {
    const upData: any[] = [];
    const downData: any[] = [];

    if (data.length < period) return { up: [], down: [] };

    const high = data.map(d => d.high);
    const low = data.map(d => d.low);
    const close = data.map(d => d.close);

    // TR
    const tr = [0]; // First TR is 0 or High-Low
    tr[0] = high[0] - low[0];
    for (let i = 1; i < data.length; i++) {
        tr.push(Math.max(high[i] - low[i], Math.abs(high[i] - close[i - 1]), Math.abs(low[i] - close[i - 1])));
    }

    // ATR (SMA)
    const atr = new Array(data.length).fill(0);
    for (let i = 0; i < data.length; i++) {
        if (i < period - 1) continue;
        let sum = 0;
        for (let j = 0; j < period; j++) { sum += tr[i - j]; }
        atr[i] = sum / period;
    }

    let finalUpper = 0;
    let finalLower = 0;
    let trend = 1; // 1 Up, -1 Down

    // Iterate
    for (let i = period; i < data.length; i++) {
        const hl2 = (high[i] + low[i]) / 2;
        const basicUpper = hl2 + (multiplier * atr[i]);
        const basicLower = hl2 - (multiplier * atr[i]);

        if (i === period) {
            finalUpper = basicUpper;
            finalLower = basicLower;
        } else {
            if (basicUpper < finalUpper || close[i - 1] > finalUpper) finalUpper = basicUpper;
            else finalUpper = finalUpper;

            if (basicLower > finalLower || close[i - 1] < finalLower) finalLower = basicLower;
            else finalLower = finalLower;
        }

        let superTrend = 0;
        if (trend === 1 && close[i] < finalLower) {
            trend = -1;
            superTrend = finalUpper;
        } else if (trend === -1 && close[i] > finalUpper) {
            trend = 1;
            superTrend = finalLower;
        } else if (trend === 1) {
            superTrend = finalLower;
        } else {
            superTrend = finalUpper;
        }

        if (trend === 1) upData.push({ time: data[i].time, value: superTrend });
        else downData.push({ time: data[i].time, value: superTrend });
    }

    return { up: upData, down: downData };
};

// EMA Helper
const calculateEMA = (values: number[], period: number) => {
    const k = 2 / (period + 1);
    const emaArray = new Array(values.length).fill(0);
    let sum = 0;
    for (let i = 0; i < period && i < values.length; i++) sum += values[i];
    if (values.length >= period) emaArray[period - 1] = sum / period;
    else if (values.length > 0) emaArray[values.length - 1] = sum / values.length;

    for (let i = period; i < values.length; i++) {
        emaArray[i] = (values[i] * k) + (emaArray[i - 1] * (1 - k));
    }
    return emaArray;
};

// TRIX Calculator
const calculateTRIX = (data: any[], period: number = 18) => {
    const close = data.map(d => d.close);
    if (close.length < period * 3) return [];

    const ema1 = calculateEMA(close, period);
    const ema2 = calculateEMA(ema1, period);
    const ema3 = calculateEMA(ema2, period);

    const trixData = [];
    for (let i = 1; i < ema3.length; i++) {
        if (ema3[i - 1] === 0) continue;
        const val = ((ema3[i] - ema3[i - 1]) / ema3[i - 1]) * 10000;
        trixData.push({ time: data[i].time, value: val });
    }
    return trixData;
};

export const ChartComponent = (props: ChartProps) => {
    const {
        symbol, // Destructure symbol
        data,
        colors: {
            backgroundColor = UI.COLORS.BACKGROUND, // Binance Black
            textColor = '#848E9C',      // Muted Gray
            upColor = UI.COLORS.SUCCESS,        // Binance Green
            downColor = UI.COLORS.DANGER,         // Binance Red
            wickUpColor = UI.COLORS.SUCCESS,
            wickDownColor = UI.COLORS.DANGER,
        } = {},
        height = 450,
        onChartReady,
    } = props;

    const chartContainerRef = useRef<HTMLDivElement>(null);
    // ... existing refs ...

    const chartRef = useRef<IChartApi | null>(null);
    const candleSeriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
    const volumeSeriesRef = useRef<ISeriesApi<"Histogram"> | null>(null);

    // MA References
    const ma7SeriesRef = useRef<ISeriesApi<"Line"> | null>(null);
    const ma25SeriesRef = useRef<ISeriesApi<"Line"> | null>(null);
    const ma99SeriesRef = useRef<ISeriesApi<"Line"> | null>(null);
    const stUpSeriesRef = useRef<ISeriesApi<"Line"> | null>(null);
    const stDownSeriesRef = useRef<ISeriesApi<"Line"> | null>(null);
    const trixSeriesRef = useRef<ISeriesApi<"Line"> | null>(null);

    // Track current data for incremental updates
    // Requirements: 12.4 - Avoid full chart reload
    const currentDataRef = useRef<CandleData[]>([]);
    const lastCandleTimeRef = useRef<number | null>(null);
    const dataLoadedOnceRef = useRef<boolean>(false); // Tracking for fitContent()

    // ✅ FORCE RESET ON SYMBOL CHANGE
    // Requirements: Clear old data to prevent Y-scale destruction (e.g. 90k BTC range vs 0.07 KAVA range)
    useEffect(() => {
        // 1. Clear internal data refs
        currentDataRef.current = [];
        lastCandleTimeRef.current = null;
        dataLoadedOnceRef.current = false; // Reset on symbol change

        // 2. Clear visible chart series
        if (candleSeriesRef.current) candleSeriesRef.current.setData([]);
        if (volumeSeriesRef.current) volumeSeriesRef.current.setData([]);

        // 3. Clear indicators
        if (ma7SeriesRef.current) ma7SeriesRef.current.setData([]);
        if (ma25SeriesRef.current) ma25SeriesRef.current.setData([]);
        if (ma99SeriesRef.current) ma99SeriesRef.current.setData([]);
        if (stUpSeriesRef.current) stUpSeriesRef.current.setData([]);
        if (stDownSeriesRef.current) stDownSeriesRef.current.setData([]);
        if (trixSeriesRef.current) trixSeriesRef.current.setData([]);

        //        // console.log(`[Chart] Resetting data for new symbol: ${symbol}`);
    }, [symbol]);

    /**
     * Incremental candle update function
     * Requirements: 12.4 - Update only changed candle data via WebSocket
     * Uses lightweight-charts update() method to avoid full chart reload
     */
    const updateCandle = useCallback((candle: CandleData) => {
        if (!candleSeriesRef.current || !volumeSeriesRef.current) return;

        const candleUpdate: CandlestickData = {
            time: candle.time as UTCTimestamp,
            open: candle.open,
            high: candle.high,
            low: candle.low,
            close: candle.close,
        };

        const volumeUpdate: HistogramData = {
            time: candle.time as UTCTimestamp,
            value: candle.volume || 0,
            color: candle.close >= candle.open
                ? 'rgba(14, 203, 129, 0.5)'
                : 'rgba(246, 70, 93, 0.5)',
        };

        // Use update() for incremental updates - this is the key to avoiding full reload
        // Requirements: 12.4 - Update via WebSocket without full chart reload
        candleSeriesRef.current.update(candleUpdate);
        volumeSeriesRef.current.update(volumeUpdate);

        // Update internal tracking
        const existingIndex = currentDataRef.current.findIndex(c => c.time === candle.time);
        if (existingIndex >= 0) {
            currentDataRef.current[existingIndex] = candle;
        } else {
            currentDataRef.current.push(candle);
            // Keep sorted by time
            currentDataRef.current.sort((a, b) => a.time - b.time);
        }

        // Update last candle time
        if (!lastCandleTimeRef.current || candle.time >= lastCandleTimeRef.current) {
            lastCandleTimeRef.current = candle.time;
        }

        // Recalculate indicators for the updated data (only if we have enough data)
        if (currentDataRef.current.length >= 7 && ma7SeriesRef.current) {
            const ma7Data = calculateMA(currentDataRef.current, 7);
            if (ma7Data.length > 0) {
                const lastMA7 = ma7Data[ma7Data.length - 1];
                ma7SeriesRef.current.update(lastMA7);
            }
        }
        if (currentDataRef.current.length >= 25 && ma25SeriesRef.current) {
            const ma25Data = calculateMA(currentDataRef.current, 25);
            if (ma25Data.length > 0) {
                const lastMA25 = ma25Data[ma25Data.length - 1];
                ma25SeriesRef.current.update(lastMA25);
            }
        }
        if (currentDataRef.current.length >= 99 && ma99SeriesRef.current) {
            const ma99Data = calculateMA(currentDataRef.current, 99);
            if (ma99Data.length > 0) {
                const lastMA99 = ma99Data[ma99Data.length - 1];
                ma99SeriesRef.current.update(lastMA99);
            }
        }
    }, []);

    /**
     * Update multiple candles incrementally
     * Requirements: 12.4 - Incremental chart updates
     */
    const updateCandles = useCallback((candles: CandleData[]) => {
        candles.forEach(candle => updateCandle(candle));
    }, [updateCandle]);

    /**
     * Get the last candle time for comparison
     */
    const getLastCandleTime = useCallback((): number | null => {
        return lastCandleTimeRef.current;
    }, []);

    // Expose update functions via callback
    // Requirements: 12.4 - Allow external components to trigger incremental updates
    useEffect(() => {
        if (onChartReady && candleSeriesRef.current) {
            onChartReady({
                updateCandle,
                updateCandles,
                getLastCandleTime,
            });
        }
    }, [onChartReady, updateCandle, updateCandles, getLastCandleTime]);

    // Resize Observer to handle dynamic resizing
    useEffect(() => {
        if (!chartContainerRef.current || !chartRef.current) return;

        const resizeObserver = new ResizeObserver((entries) => {
            if (!chartRef.current || entries.length === 0) return;

            const { width, height: newHeight } = entries[0].contentRect;
            if (width > 0 && newHeight > 0) {
                chartRef.current.applyOptions({ width, height: newHeight });
            }
        });

        resizeObserver.observe(chartContainerRef.current);

        // Trigger initial resize after chart is created
        const initialResize = () => {
            if (chartRef.current && chartContainerRef.current) {
                const { clientWidth, clientHeight } = chartContainerRef.current;
                if (clientWidth > 0 && clientHeight > 0) {
                    chartRef.current.applyOptions({ width: clientWidth, height: clientHeight });
                    chartRef.current.timeScale().fitContent();
                }
            }
        };

        // Small delay to ensure DOM is ready
        const timer = setTimeout(initialResize, 100);

        return () => {
            clearTimeout(timer);
            resizeObserver.disconnect();
        };
    }, [data]); // Re-run when data changes (chart is recreated)

    useEffect(() => {
        if (!chartContainerRef.current) return;

        // Disable simple window resize listener as we use ResizeObserver now
        // const handleResize = () => { ... }

        // --- CHART CONFIGURATION ---
        const chart = createChart(chartContainerRef.current, {
            layout: {
                background: { type: ColorType.Solid, color: backgroundColor },
                textColor,
                fontFamily: "'Inter', sans-serif",
            },
            width: chartContainerRef.current.clientWidth,
            height: chartContainerRef.current.clientHeight || height, // Use container height if available
            grid: {
                vertLines: { color: '#1E2329', style: 1, visible: true },
                horzLines: { color: '#1E2329', style: 1, visible: true },
            },
            crosshair: {
                mode: CrosshairMode.Normal,
                vertLine: {
                    width: 1,
                    color: '#848E9C',
                    style: 3, // Dashed
                    labelBackgroundColor: '#1E2329',
                },
                horzLine: {
                    width: 1,
                    color: '#848E9C',
                    style: 3, // Dashed
                    labelBackgroundColor: '#1E2329',
                },
            },
            timeScale: {
                borderColor: '#2B3139',
                timeVisible: true,
                secondsVisible: false,
                barSpacing: 10,
                minBarSpacing: 3,
            },
            rightPriceScale: {
                borderColor: '#2B3139',
                autoScale: true, // Ensure autoscale is on
                scaleMargins: {
                    top: 0.1,
                    bottom: 0.2, // Leave space for volume
                },
            },
            watermark: {
                visible: false,
            }
        });

        chartRef.current = chart;

        // --- 1. CANDLESTICK SERIES (6 decimal places) ---
        const candleSeries = chart.addCandlestickSeries({
            upColor,
            downColor,
            borderVisible: false,
            wickUpColor,
            wickDownColor,
            priceFormat: {
                type: 'price',
                precision: 6,
                minMove: 0.000001,
            },
        });
        candleSeriesRef.current = candleSeries;

        // --- 2. VOLUME SERIES (Separate scale to prevent price scale compression) ---
        const volumeSeries = chart.addHistogramSeries({
            color: '#26a69a',
            priceFormat: {
                type: 'volume',
            },
            priceScaleId: 'volume', // MUST BE SEPARATE SCALE
        });

        // Push volume to bottom 20%
        chart.priceScale('volume').applyOptions({
            scaleMargins: {
                top: 0.8,
                bottom: 0,
            },
            visible: false, // Hide the volume axis numbers
        });
        volumeSeriesRef.current = volumeSeries;

        // --- 3. MOVING AVERAGES (6 decimal places) ---
        const priceFormat6 = { type: 'price' as const, precision: 6, minMove: 0.000001 };

        const ma7Series = chart.addLineSeries({
            color: '#FCD535',
            lineWidth: 1,
            title: 'MA7',
            priceFormat: priceFormat6,
            priceLineVisible: false, // Hide 0-line label
            lastValueVisible: false,
        });
        ma7SeriesRef.current = ma7Series;

        const ma25Series = chart.addLineSeries({
            color: '#E53ECA',
            lineWidth: 1,
            title: 'MA25',
            priceFormat: priceFormat6,
            priceLineVisible: false,
            lastValueVisible: false,
        });
        ma25SeriesRef.current = ma25Series;

        const ma99Series = chart.addLineSeries({
            color: '#965DF4',
            lineWidth: 2,
            title: 'MA99',
            priceFormat: priceFormat6,
            priceLineVisible: false,
            lastValueVisible: false,
        });
        ma99SeriesRef.current = ma99Series;

        // --- 4. SUPERTREND SERIES (6 decimal places) ---
        const stUpSeries = chart.addLineSeries({
            color: UI.COLORS.SUCCESS,
            lineWidth: 2,
            title: 'ST Yukarı',
            priceFormat: priceFormat6,
            priceLineVisible: false,
            lastValueVisible: false,
        });
        stUpSeriesRef.current = stUpSeries;

        const stDownSeries = chart.addLineSeries({
            color: UI.COLORS.DANGER,
            lineWidth: 2,
            title: 'ST Aşağı',
            priceFormat: priceFormat6,
            priceLineVisible: false,
            lastValueVisible: false,
        });
        stDownSeriesRef.current = stDownSeries;

        // --- 5. TRIX SERIES ---
        const trixSeries = chart.addLineSeries({
            color: '#34d399',
            lineWidth: 2,
            priceScaleId: 'trix',
            title: 'TRIX',
            priceFormat: { type: 'price' as const, precision: 2, minMove: 0.01 },
            priceLineVisible: false,
            lastValueVisible: true, // TRIX value is useful but on own scale
        });
        trixSeries.priceScale().applyOptions({
            scaleMargins: {
                top: 0.85,
                bottom: 0,
            },
            visible: false, // Hide TRIX axis entirely to prevent '0' box clutter
        });
        trixSeriesRef.current = trixSeries;

        return () => {
            chart.remove();
        };
    }, [backgroundColor, textColor, upColor, downColor]); // Remove height dependency to prevent re-creation

    // --- DATA UPDATE ---
    // Requirements: 12.4 - Initial data load and incremental updates
    useEffect(() => {
        if (!chartRef.current || !candleSeriesRef.current || !data || data.length === 0) return;

        // ✅ DATA VALIDATION: Filter out invalid candles and ensure proper number types
        const validatedData = data
            .filter(d => {
                // Check for valid time (must be a positive number)
                if (!d.time || typeof d.time !== 'number' || d.time <= 0) return false;
                // Check for valid OHLC values (must be numbers)
                if (typeof d.open !== 'number' || isNaN(d.open)) return false;
                if (typeof d.high !== 'number' || isNaN(d.high)) return false;
                if (typeof d.low !== 'number' || isNaN(d.low)) return false;
                if (typeof d.close !== 'number' || isNaN(d.close)) return false;
                // Check for valid OHLC logic (high >= low, prices > 0)
                if (d.high < d.low) return false;
                if (d.open <= 0 || d.close <= 0) return false;
                return true;
            })
            // ✅ SORT: Lightweight Charts requires ascending time order
            .sort((a, b) => a.time - b.time);

        if (validatedData.length === 0) {
            //            console.warn('[ChartComponent] No valid candle data after validation');
            return;
        }

        //        // console.log(`[ChartComponent] Processing ${validatedData.length} valid candles (from ${data.length} received)`);

        // Check if this is an incremental update or full reload needed
        // Requirements: 12.4 - Update only changed candle data via WebSocket
        const isIncrementalUpdate = currentDataRef.current.length > 0 &&
            validatedData.length > 0 &&
            validatedData.length <= currentDataRef.current.length + 5; // Allow small additions

        if (isIncrementalUpdate && validatedData.length > 0) {
            // Find new or updated candles and apply incrementally
            const lastKnownTime = lastCandleTimeRef.current || 0;
            const newOrUpdatedCandles = validatedData.filter(d => d.time >= lastKnownTime);

            if (newOrUpdatedCandles.length > 0 && newOrUpdatedCandles.length <= 5) {
                // Apply incremental updates for small changes
                newOrUpdatedCandles.forEach(candle => updateCandle(candle));

                // Update markers if needed
                if (props.markers && props.markers.length > 0) {
                    candleSeriesRef.current.setMarkers(props.markers.map(m => ({
                        ...m,
                        time: m.time as UTCTimestamp
                    })));
                }
                return; // Skip full reload
            }
        }

        // Full data load (initial load or significant data change)
        // Store current data for future incremental updates
        currentDataRef.current = [...validatedData];
        if (validatedData.length > 0) {
            lastCandleTimeRef.current = validatedData[validatedData.length - 1].time;
        }

        // Format Data
        const candleData = validatedData.map(d => ({
            time: d.time as UTCTimestamp,
            open: d.open,
            high: d.high,
            low: d.low,
            close: d.close,
        }));

        const volumeData = validatedData.map(d => ({
            time: d.time as UTCTimestamp,
            value: d.volume || 0,
            color: d.close >= d.open ? 'rgba(14, 203, 129, 0.5)' : 'rgba(246, 70, 93, 0.5)', // Green/Red volume
        }));

        // Set Data
        candleSeriesRef.current.setData(candleData);
        if (volumeSeriesRef.current) volumeSeriesRef.current.setData(volumeData);

        // Calculate and Set MAs
        if (ma7SeriesRef.current) ma7SeriesRef.current.setData(calculateMA(validatedData, 7));
        if (ma25SeriesRef.current) ma25SeriesRef.current.setData(calculateMA(validatedData, 25));
        if (ma99SeriesRef.current) ma99SeriesRef.current.setData(calculateMA(validatedData, 99));

        // Calculate SuperTrend
        const stData = calculateSuperTrend(validatedData, 10, 3);
        if (stUpSeriesRef.current) stUpSeriesRef.current.setData(stData.up);
        if (stDownSeriesRef.current) stDownSeriesRef.current.setData(stData.down);

        // Calculate TRIX
        if (trixSeriesRef.current) trixSeriesRef.current.setData(calculateTRIX(validatedData, 18));

        // Set Markers
        if (props.markers && props.markers.length > 0) {
            candleSeriesRef.current.setMarkers(props.markers.map(m => ({
                ...m,
                time: m.time as UTCTimestamp
            })));
        } else {
            candleSeriesRef.current.setMarkers([]);
        }

        // ✅ FIT CONTENT: ONLY IF INITIAL LOAD OR SYMBOL CHANGE
        // Requirements: Prevent jitter and over-zooming on every tick
        if (chartRef.current && (dataLoadedOnceRef.current === false || validatedData.length > currentDataRef.current.length + 10)) {
            chartRef.current.timeScale().fitContent();
            dataLoadedOnceRef.current = true;
        }

        // Notify parent that chart is ready for incremental updates
        // Requirements: 12.4 - Expose update functions
        if (onChartReady) {
            onChartReady({
                updateCandle,
                updateCandles,
                getLastCandleTime,
            });
        }

    }, [data, props.markers, updateCandle, updateCandles, getLastCandleTime, onChartReady]);

    return (
        <div className="relative group w-full h-full">
            <div className="absolute top-2 left-2 z-10 flex gap-4 text-[10px] font-mono pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity">
                <span className="text-[#FCD535]">MA(7)</span>
                <span className="text-[#E53ECA]">MA(25)</span>
                <span className="text-[#965DF4]">MA(99)</span>
                <span style={{ color: UI.COLORS.SUCCESS }} className="ml-2">ST(10,3)</span>
                <span className="text-[#34d399] ml-2">TRIX(18)</span>
            </div>
            {(!data || data.length === 0) && (
                <div className="absolute inset-0 z-20 flex flex-col items-center justify-center bg-[#0B0E11]/80 backdrop-blur-sm">
                    <div className="w-8 h-8 border-2 border-binance-yellow/20 rounded-full animate-spin border-t-binance-yellow shadow-[0_0_10px_rgba(243,186,47,0.2)] mb-3" />
                    <span className="text-xs text-gray-400 font-mono animate-pulse">PİYASA VERİLERİ YÜKLENİYOR...</span>
                    <span className="text-[10px] text-gray-600 mt-1">Eğer uzun sürerse botu yeniden başlatın</span>
                </div>
            )}
            <div
                ref={chartContainerRef}
                className="w-full h-full rounded-lg overflow-hidden"
            />
        </div>
    );
};
