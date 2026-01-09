/**
 * Analysis Stats API Route
 * Proxies requests to lifecycle-analysis microservice
 */
import { NextResponse } from 'next/server';

const ANALYSIS_URL = process.env.ANALYSIS_URL || 'http://lifecycle-analysis:8001';

export async function GET() {
  try {
    const response = await fetch(`${ANALYSIS_URL}/stats`, {
      next: { revalidate: 10 },
    });

    if (!response.ok) {
      return NextResponse.json(
        { error: 'Analysis service unavailable' },
        { status: response.status }
      );
    }

    const data = await response.json();
    return NextResponse.json(data);
  } catch (error) {
    return NextResponse.json(
      { error: 'Failed to fetch analysis stats' },
      { status: 500 }
    );
  }
}
