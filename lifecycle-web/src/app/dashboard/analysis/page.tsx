'use client';

export default function AnalysisPage() {
    return (
        <div className="space-y-6">
            <h2 className="text-2xl font-bold tracking-tight">Market Analysis</h2>
            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
                <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-6 min-h-[200px]">
                    <h3 className="text-lg font-semibold mb-2">Sentiment Analysis</h3>
                    <p className="text-zinc-500 text-sm">AI-driven sentiment tracking from social sources.</p>
                    <div className="mt-4 text-4xl font-bold text-green-500">68/100</div>
                    <div className="text-xs text-zinc-400 mt-1">Greed</div>
                </div>

                <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-6 min-h-[200px]">
                    <h3 className="text-lg font-semibold mb-2">Trend Detection</h3>
                    <p className="text-zinc-500 text-sm">Long-term trend indicators.</p>
                    <div className="mt-4 text-xl font-mono text-blue-400">BULLISH (4H)</div>
                </div>
            </div>
        </div>
    );
}
