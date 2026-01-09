'use client';

import { useEffect, useRef, useState } from 'react';
import { createChart, ColorType } from 'lightweight-charts';
import { RefreshCcw, TrendingUp, DollarSign } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';

export default function TradingPage() {
    return (
        <div className="flex h-full flex-col space-y-4">
            <div className="flex items-center justify-between">
                <h2 className="text-2xl font-bold tracking-tight">Trading Terminal</h2>
                <div className="flex items-center space-x-2">
                    <Button variant="outline" size="sm">
                        <RefreshCcw className="mr-2 h-4 w-4" />
                        Reset Layout
                    </Button>
                </div>
            </div>

            <div className="grid h-full grid-cols-12 gap-4">
                {/* Chart Area */}
                <div className="col-span-12 lg:col-span-9 rounded-xl border border-zinc-800 bg-zinc-900/50 p-4 min-h-[500px]">
                    <TradingChart />
                </div>

                {/* Order Form */}
                <div className="col-span-12 lg:col-span-3 space-y-4">
                    <OrderForm />
                    <OrderBook />
                </div>
            </div>

            <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-4">
                <h3 className="mb-4 font-semibold">Active Orders & Positions</h3>
                <div className="h-32 flex items-center justify-center text-zinc-500 text-sm">
                    No active positions
                </div>
            </div>
        </div>
    );
}

function TradingChart() {
    const chartContainerRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        if (!chartContainerRef.current) return;

        const chart = createChart(chartContainerRef.current, {
            layout: {
                background: { type: ColorType.Solid, color: 'transparent' },
                textColor: '#d1d5db',
            },
            grid: {
                vertLines: { color: '#334155' },
                horzLines: { color: '#334155' },
            },
            width: chartContainerRef.current.clientWidth,
            height: 500,
        });

        const candlestickSeries = chart.addCandlestickSeries({
            upColor: '#22c55e',
            downColor: '#ef4444',
            borderVisible: false,
            wickUpColor: '#22c55e',
            wickDownColor: '#ef4444',
        });

        // Mock Data
        const data = [
            { time: '2018-12-22', open: 75.16, high: 82.84, low: 36.16, close: 45.72 },
            { time: '2018-12-23', open: 45.12, high: 53.90, low: 45.12, close: 48.09 },
            { time: '2018-12-24', open: 60.71, high: 60.71, low: 53.39, close: 59.29 },
            { time: '2018-12-25', open: 68.26, high: 68.26, low: 59.04, close: 60.50 },
            { time: '2018-12-26', open: 67.71, high: 105.85, low: 66.67, close: 91.04 },
            { time: '2018-12-27', open: 91.04, high: 121.40, low: 82.70, close: 111.40 },
            { time: '2018-12-28', open: 111.51, high: 142.83, low: 103.34, close: 131.25 },
            { time: '2018-12-29', open: 131.33, high: 151.17, low: 77.68, close: 96.43 },
            { time: '2018-12-30', open: 106.33, high: 110.20, low: 90.39, close: 98.10 },
            { time: '2018-12-31', open: 109.87, high: 114.69, low: 85.66, close: 111.26 },
        ];
        // @ts-ignore
        candlestickSeries.setData(data);

        const handleResize = () => {
            if (chartContainerRef.current) {
                chart.applyOptions({ width: chartContainerRef.current.clientWidth });
            }
        };

        window.addEventListener('resize', handleResize);

        return () => {
            window.removeEventListener('resize', handleResize);
            chart.remove();
        };
    }, []);

    return <div ref={chartContainerRef} className="w-full h-full" />;
}

function OrderForm() {
    return (
        <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-4">
            <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold">Place Order</h3>
                <span className="text-xs text-zinc-500">Available: 0.00 USDT</span>
            </div>
            <div className="space-y-3">
                <div className="grid grid-cols-2 gap-2">
                    <Button className="bg-green-600 hover:bg-green-700 w-full">Buy</Button>
                    <Button className="bg-red-600 hover:bg-red-700 w-full">Sell</Button>
                </div>
                <input type="number" placeholder="Price (USDT)" className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-2 text-sm" />
                <input type="number" placeholder="Amount (BTC)" className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-2 text-sm" />

                <div className="pt-2">
                    <Button className="w-full" variant="secondary">Execute</Button>
                </div>
            </div>
        </div>
    )
}

function OrderBook() {
    return (
        <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-4 flex-1">
            <h3 className="font-semibold mb-2">Order Book</h3>
            <div className="space-y-1 text-xs">
                <div className="flex justify-between text-red-500"><span>42,100.50</span><span>0.523</span></div>
                <div className="flex justify-between text-red-500"><span>42,100.00</span><span>1.200</span></div>
                <div className="flex justify-between text-zinc-500 py-1 font-bold text-center">42,099.50</div>
                <div className="flex justify-between text-green-500"><span>42,099.00</span><span>0.150</span></div>
                <div className="flex justify-between text-green-500"><span>42,098.50</span><span>2.450</span></div>
            </div>
        </div>
    )
}
