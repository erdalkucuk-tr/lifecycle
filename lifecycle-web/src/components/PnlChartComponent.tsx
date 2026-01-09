"use client";

import { useEffect, useRef } from 'react';
import { createChart, ColorType, IChartApi, ISeriesApi } from 'lightweight-charts';

interface PnlChartProps {
    data: { time: string; value: number }[];
    colors?: {
        backgroundColor?: string;
        lineColor?: string;
        textColor?: string;
        areaTopColor?: string;
        areaBottomColor?: string;
    };
    height?: number;
}

export const PnlChartComponent = (props: PnlChartProps) => {
    const {
        data,
        colors: {
            backgroundColor = '#0B0E11',
            lineColor = '#F3BA2F', // Binance Yellow
            textColor = '#848E9C',
            areaTopColor = 'rgba(243, 186, 47, 0.28)',
            areaBottomColor = 'rgba(243, 186, 47, 0.01)',
        } = {},
        height = 300,
    } = props;

    const chartContainerRef = useRef<HTMLDivElement>(null);
    const chartRef = useRef<IChartApi | null>(null);
    const areaSeriesRef = useRef<ISeriesApi<"Area"> | null>(null);

    useEffect(() => {
        if (!chartContainerRef.current) return;

        const chart = createChart(chartContainerRef.current, {
            layout: {
                background: { type: ColorType.Solid, color: backgroundColor },
                textColor,
                fontFamily: "'Inter', sans-serif",
            },
            width: chartContainerRef.current.clientWidth,
            height: height,
            grid: {
                vertLines: { visible: false },
                horzLines: { color: '#1E2329', style: 1, visible: true },
            },
            rightPriceScale: {
                borderVisible: false,
                scaleMargins: {
                    top: 0.1,
                    bottom: 0.1,
                },
            },
            timeScale: {
                borderVisible: false,
                timeVisible: true,
                secondsVisible: false,
            },
            crosshair: {
                vertLine: {
                    width: 1,
                    color: '#848E9C',
                    style: 3,
                    labelBackgroundColor: '#1E2329',
                },
                horzLine: {
                    width: 1,
                    color: '#848E9C',
                    style: 3,
                    labelBackgroundColor: '#1E2329',
                },
            },
        });

        const areaSeries = chart.addAreaSeries({
            lineColor,
            topColor: areaTopColor,
            bottomColor: areaBottomColor,
            lineWidth: 2,
            priceFormat: {
                type: 'price',
                precision: 2,
                minMove: 0.01,
            },
        });

        areaSeriesRef.current = areaSeries;
        chartRef.current = chart;

        // Resize handler
        const resizeObserver = new ResizeObserver((entries) => {
            if (!chartRef.current || entries.length === 0) return;
            const { width } = entries[0].contentRect;
            chartRef.current.applyOptions({ width });
        });
        resizeObserver.observe(chartContainerRef.current);

        return () => {
            resizeObserver.disconnect();
            chart.remove();
        };
    }, [backgroundColor, lineColor, textColor, areaTopColor, areaBottomColor, height]);

    // Data Update
    useEffect(() => {
        if (!areaSeriesRef.current || !data) return;

        // Lightweight charts expects data sorted by time. 
        // We assume API returns sorted, but just in case:
        // Also map string dates to business days or leave as strings if format is YYYY-MM-DD

        areaSeriesRef.current.setData(data as any);

        if (data.length > 0) {
            chartRef.current?.timeScale().fitContent();
        }
    }, [data]);

    return (
        <div ref={chartContainerRef} className="w-full rounded-lg overflow-hidden" />
    );
};
