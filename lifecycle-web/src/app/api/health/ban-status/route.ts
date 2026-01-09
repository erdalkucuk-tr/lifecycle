/**
 * Ban Status Proxy Route
 * Fetches ban status from backend
 */
import { NextResponse } from 'next/server';

const CORE_URL = process.env.INTERNAL_API_URL || 'http://lifecycle-core:8000';

export async function GET() {
  try {
    const response = await fetch(`${CORE_URL}/api/v1/health/ban-status`, {
      cache: 'no-store',
      next: { revalidate: 0 }
    });

    if (response.ok) {
      const data = await response.json();
      return NextResponse.json(data);
    }

    return NextResponse.json({
      status: 'unknown',
      is_banned: false,
      message: 'Could not fetch ban status'
    });
  } catch (error) {
    return NextResponse.json({
      status: 'error',
      is_banned: false,
      message: 'Backend unreachable'
    });
  }
}
