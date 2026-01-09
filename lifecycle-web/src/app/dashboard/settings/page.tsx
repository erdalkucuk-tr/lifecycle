'use client';

import { Button } from '@/components/ui/button';

export default function SettingsPage() {
    return (
        <div className="space-y-6 max-w-2xl">
            <h2 className="text-2xl font-bold tracking-tight">System Settings</h2>

            <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-6 space-y-4">
                <h3 className="text-lg font-semibold">API Configuration</h3>
                <div className="space-y-2">
                    <label className="text-sm text-zinc-400">Binance API Key</label>
                    <input type="password" value="************************" disabled className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-2 text-sm text-zinc-500" />
                </div>
                <div className="space-y-2">
                    <label className="text-sm text-zinc-400">Binance Secret Key</label>
                    <input type="password" value="************************" disabled className="w-full bg-zinc-950 border border-zinc-800 rounded px-3 py-2 text-sm text-zinc-500" />
                </div>
                <Button variant="outline">Update Keys</Button>
            </div>

            <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-6 space-y-4">
                <h3 className="text-lg font-semibold">Notification Preferences</h3>
                <div className="flex items-center space-x-2">
                    <input type="checkbox" checked className="rounded border-zinc-700 bg-zinc-900" readOnly />
                    <span className="text-sm">Email Notifications</span>
                </div>
                <div className="flex items-center space-x-2">
                    <input type="checkbox" checked className="rounded border-zinc-700 bg-zinc-900" readOnly />
                    <span className="text-sm">Telegram Alerts</span>
                </div>
            </div>
        </div>
    );
}
