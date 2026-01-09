/**
 * System Health Check API Route
 * Checks all services directly from web
 */
import { NextResponse } from 'next/server';

const CORE_URL = process.env.INTERNAL_API_URL || 'http://lifecycle-core:8000';
const ANALYSIS_URL = process.env.ANALYSIS_URL || 'http://lifecycle-analysis:8001';

interface HealthStatus {
  status: 'healthy' | 'unhealthy' | 'warning';
  latency_ms?: number;
  error?: string;
}

interface SystemHealth {
  api: HealthStatus;
  database: HealthStatus;
  redis: HealthStatus;
  executor: HealthStatus;
  binance: HealthStatus;
  analysis: HealthStatus;
  scheduler: HealthStatus;
  timestamp: string;
}

async function checkService(url: string, timeout = 5000): Promise<{ ok: boolean; data?: any; latency: number }> {
  const start = Date.now();
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeout);

    const response = await fetch(url, {
      signal: controller.signal,
      cache: 'no-store'
    });

    clearTimeout(timeoutId);
    const latency = Date.now() - start;

    if (response.ok) {
      const data = await response.json();
      return { ok: true, data, latency };
    }
    return { ok: false, latency };
  } catch (error) {
    return { ok: false, latency: Date.now() - start };
  }
}

export async function GET() {
  const health: SystemHealth = {
    api: { status: 'unhealthy' },
    database: { status: 'unhealthy' },
    redis: { status: 'unhealthy' },
    executor: { status: 'unhealthy' },
    binance: { status: 'unhealthy' },
    analysis: { status: 'unhealthy' },
    scheduler: { status: 'unhealthy' },
    timestamp: new Date().toISOString()
  };

  // Check Core API + dependencies
  const coreResult = await checkService(`${CORE_URL}/api/v1/health/detailed`);

  if (coreResult.ok && coreResult.data) {
    health.api = { status: 'healthy', latency_ms: coreResult.latency };

    const deps = coreResult.data.dependencies || {};

    // Database
    if (deps.database?.status === 'healthy') {
      health.database = { status: 'healthy', latency_ms: deps.database.latency_ms };
    } else {
      health.database = { status: 'unhealthy', error: deps.database?.status };
    }

    // Redis
    if (deps.redis?.status === 'healthy') {
      health.redis = { status: 'healthy', latency_ms: deps.redis.latency_ms };
    } else {
      health.redis = { status: 'unhealthy', error: deps.redis?.status };
    }

    // Executor
    if (deps.rust_executor?.status === 'healthy') {
      health.executor = { status: 'healthy', latency_ms: deps.rust_executor.latency_ms };
    } else {
      health.executor = { status: 'unhealthy', error: deps.rust_executor?.status };
    }

    // Binance
    const binanceStatus = deps.binance?.detailed_status;
    if (binanceStatus === 'healthy') {
      health.binance = { status: 'healthy' };
    } else if (binanceStatus === 'warning') {
      health.binance = { status: 'warning', error: deps.binance?.status };
    } else {
      health.binance = { status: 'unhealthy', error: deps.binance?.status };
    }

    // Scheduler
    if (deps.scheduler?.status === 'healthy') {
      health.scheduler = { status: 'healthy' };
    } else {
      health.scheduler = { status: 'unhealthy' };
    }
  } else {
    health.api = { status: 'unhealthy', latency_ms: coreResult.latency };
  }

  // Check Analysis Service (independent)
  const analysisResult = await checkService(`${ANALYSIS_URL}/health`);
  if (analysisResult.ok) {
    health.analysis = { status: 'healthy', latency_ms: analysisResult.latency };
  } else {
    health.analysis = { status: 'unhealthy', latency_ms: analysisResult.latency };
  }

  // Check Ban Status - if banned, override Binance status to warning
  try {
    const banResult = await checkService(`${CORE_URL}/api/v1/health/ban-status`);
    if (banResult.ok && banResult.data?.is_banned) {
      health.binance = {
        status: 'warning',
        error: `IP Banned - ${banResult.data.remaining_seconds}s remaining`
      };
    }
  } catch (e) {
    // Ignore ban check errors
  }

  return NextResponse.json(health);
}
