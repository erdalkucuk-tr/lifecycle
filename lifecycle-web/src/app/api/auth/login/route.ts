import { NextRequest, NextResponse } from "next/server";

const INTERNAL_API_URL = process.env.INTERNAL_API_URL || "http://lifecycle-core:8000";

export async function POST(request: NextRequest) {
    try {
        const body = await request.json();
        
        const res = await fetch(`${INTERNAL_API_URL}/api/v1/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
        });

        const data = await res.json();
        
        return NextResponse.json(data, { status: res.status });
    } catch (error) {
        return NextResponse.json(
            { detail: "Internal server error" },
            { status: 500 }
        );
    }
}
