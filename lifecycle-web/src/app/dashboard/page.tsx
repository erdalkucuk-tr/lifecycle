'use client';

import { useEffect, useState } from 'react';
import { cn } from '@/lib/utils';
import { Activity, Server, Shield, Cpu } from 'lucide-react';

export default function DashboardPage() {
    const [health, setHealth] = useState<any>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        // This connects to the backend via Next.js rewrites in next.config.js
        // /health -> http://lifecycle-gateway:8080/health
        fetch('/health')
            .then((res) => res.json())
            .then((data) => {
                setHealth(data);
                setLoading(false);
            })
            .catch((err) => {
                console.error("Health Check Failed", err);
                setLoading(false);
            });
    }, []);

    return (
        <div className="space-y-8">
            <div>
                <h2 className="text-3xl font-bold tracking-tight">System Overview</h2>
                <p className="text-zinc-500">Real-time operational status of the sovereign trading engine.</p>
            </div>

            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                <StatusCard
                    title="Gateway Status"
                    value={health?.status === 'healthy' ? 'Operational' : 'Unavailable'}
                    icon={<Server className="h-4 w-4 text-zinc-400" />}
                    status={health?.status === 'healthy' ? 'success' : 'error'}
                />
                <StatusCard
                    title="Active Services"
                    value="13/13"
                    icon={<Activity className="h-4 w-4 text-zinc-400" />}
                    status="success"
                />
                <StatusCard
                    title="Security Shield"
                    value="Active"
                    icon={<Shield className="h-4 w-4 text-zinc-400" />}
                    status="success"
                />
                <StatusCard
                    title="AI Engine"
                    value="Standby"
                    icon={<Cpu className="h-4 w-4 text-zinc-400" />}
                    status="warning"
                />
            </div>

            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-7">
                <div className="col-span-4 rounded-xl border border-zinc-800 bg-zinc-900/50 p-6">
                    <h3 className="font-semibold mb-4">Live Activity</h3>
                    <div className="h-[200px] flex items-center justify-center text-zinc-500 text-sm">
                        Activity Chart Placeholder
                    </div>
                </div>
                <div className="col-span-3 rounded-xl border border-zinc-800 bg-zinc-900/50 p-6">
                    <h3 className="font-semibold mb-4">Recent Alerts</h3>
                    <div className="space-y-4">
                        <AlertItem title="System Started" time="Just now" type="info" />
                        <AlertItem title="Market Data Connected" time="2m ago" type="success" />
                        <AlertItem title="Audit Log Synced" time="5m ago" type="info" />
                    </div>
                </div>
            </div>
        </div>
    );
}

function StatusCard({ title, value, icon, status }: { title: string, value: string, icon: any, status: 'success' | 'warning' | 'error' | 'neutral' }) {
    const colorMap = {
        success: 'text-green-500',
        warning: 'text-yellow-500',
        error: 'text-red-500',
        neutral: 'text-zinc-500'
    };

    return (
        <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-6 shadow-sm">
            <div className="flex flex-row items-center justify-between space-y-0 pb-2">
                <div className="text-sm font-medium text-zinc-400">{title}</div>
                {icon}
            </div>
            <div className={cn("text-2xl font-bold", colorMap[status])}>
                {value}
            </div>
        </div>
    )
}

function AlertItem({ title, time, type }: { title: string, time: string, type: 'info' | 'success' | 'warning' | 'error' }) {
    const bgMap = {
        info: 'bg-blue-500/10 text-blue-500',
        success: 'bg-green-500/10 text-green-500',
        warning: 'bg-yellow-500/10 text-yellow-500',
        error: 'bg-red-500/10 text-red-500'
    };

    return (
        <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
                <div className={cn("h-2 w-2 rounded-full", type === 'success' ? 'bg-green-500' : 'bg-blue-500')}></div>
                <span className="text-sm font-medium">{title}</span>
            </div>
            <span className="text-xs text-zinc-500">{time}</span>
        </div>
    )
}
