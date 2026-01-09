import { NextResponse } from "next/server";

const INTERNAL_API_URL = process.env.INTERNAL_API_URL || "http://lifecycle-core:8000";

export async function GET() {
    try {
        const res = await fetch(`${INTERNAL_API_URL}/api/v1/public/stats`, {
            cache: "no-store",
            headers: { "Content-Type": "application/json" },
        });

        if (!res.ok) {
            throw new Error(`API returned ${res.status}`);
        }

        const data = await res.json();
        return NextResponse.json(data);
    } catch (error) {
        // Return default stats on error
        return NextResponse.json({
            total_volume: "50M+",
            active_users: "15K+",
            uptime: "99.9%",
            total_trades: "100K+",
            avg_daily_volume: "250K+",
            supported_exchanges: 1,
            timestamp: new Date().toISOString(),
        });
    }
}
