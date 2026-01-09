"use client";
import { useEffect, useRef } from 'react';
import { createChart, ColorType } from 'lightweight-charts';

export const BacktestChart = ({ data, height = 300 }: { data: { time: number, value: number }[], height?: number }) => {
    const chartContainerRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        if (!chartContainerRef.current || !data || data.length === 0) return;

        const chart = createChart(chartContainerRef.current, {
            layout: {
                background: { type: ColorType.Solid, color: 'transparent' },
                textColor: '#848E9C',
                fontFamily: "'Inter', sans-serif",
            },
            width: chartContainerRef.current.clientWidth,
            height: height,
            grid: {
                vertLines: { color: '#1E2329', style: 1 },
                horzLines: { color: '#1E2329', style: 1 }
            },
            rightPriceScale: {
                borderColor: '#2B3139',
            },
            timeScale: {
                borderColor: '#2B3139',
                timeVisible: true,
                secondsVisible: false
            }
        });

        const series = chart.addAreaSeries({
            lineColor: '#FCD535',
            topColor: 'rgba(252, 213, 53, 0.4)',
            bottomColor: 'rgba(252, 213, 53, 0.05)',
            lineWidth: 2,
        });

        // Ensure data is sorted by time
        const sortedData = [...data]
            .map(d => ({ time: d.time as any, value: d.value }))
            .sort((a, b) => (a.time as number) - (b.time as number));

        series.setData(sortedData);
        chart.timeScale().fitContent();

        const resizeObserver = new ResizeObserver(entries => {
            if (entries.length === 0 || !entries[0].contentRect) return;
            chart.applyOptions({ width: entries[0].contentRect.width });
        });
        resizeObserver.observe(chartContainerRef.current);

        return () => {
            chart.remove();
            resizeObserver.disconnect();
        };
    }, [data, height]);

    return <div ref={chartContainerRef} className="w-full h-full rounded-lg overflow-hidden border border-gray-800 bg-binance-black" />;
};
