'use client';

export default function WalletPage() {
    return (
        <div className="space-y-6">
            <h2 className="text-2xl font-bold tracking-tight">Wallet & Assets</h2>
            <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-6">
                <h3 className="text-lg font-semibold mb-4">Balances</h3>
                <div className="space-y-2">
                    <div className="flex justify-between p-3 bg-zinc-950/50 rounded border border-zinc-800/50">
                        <span className="font-bold">USDT</span>
                        <span className="font-mono">1,240.50</span>
                    </div>
                    <div className="flex justify-between p-3 bg-zinc-950/50 rounded border border-zinc-800/50">
                        <span className="font-bold">BTC</span>
                        <span className="font-mono">0.04210</span>
                    </div>
                    <div className="flex justify-between p-3 bg-zinc-950/50 rounded border border-zinc-800/50">
                        <span className="font-bold">ETH</span>
                        <span className="font-mono">1.50000</span>
                    </div>
                </div>
            </div>
        </div>
    );
}
