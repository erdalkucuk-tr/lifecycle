/**
 * Analysis Health Check API Route
 * Direct health check to lifecycle-analysis microservice
 */
import { NextResponse } from 'next/server';

const ANALYSIS_URL = process.env.ANALYSIS_URL || 'http://lifecycle-analysis:8001';

export async function GET() {
  try {
    const response = await fetch(`${ANALYSIS_URL}/health`, {
      cache: 'no-store',
    });

    if (!response.ok) {
      return NextResponse.json(
        { status: 'unhealthy', error: 'Analysis service unavailable' },
        { status: response.status }
      );
    }

    const data = await response.json();
    return NextResponse.json(data);
  } catch (error) {
    return NextResponse.json(
      { status: 'unhealthy', error: 'Failed to reach analysis service' },
      { status: 500 }
    );
  }
}
