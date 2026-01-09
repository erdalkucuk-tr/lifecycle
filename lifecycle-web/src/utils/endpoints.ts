// Merkezi konfigürasyon - inline tanımlar (shared config import sorunlarını önlemek için)
import { SERVICE_REGISTRY, getServiceUrl } from '../lib/config';

// Helper to get current domain for production-ready defaults
const getBaseUrl = () => {
    // Önce merkezi config'den al
    try {
        return getServiceUrl('core', false); // External URL
    } catch {
        // Fallback to environment detection
        if (typeof window !== 'undefined') {
            const hostname = window.location.hostname;
            const protocol = window.location.protocol;

            // Match any lifecycle.tr domain (including subdomains)
            if (hostname.endsWith('lifecycle.tr')) {
                return `${protocol}//api.lifecycle.tr`;
            }

            // Local development or IP access
            if (hostname === 'localhost' || hostname === '127.0.0.1') {
                return "http://localhost:8000";
            }
        }
        // Fallback to production API if unknown
        return "https://api.lifecycle.tr";
    }
};

const getWsBaseUrl = () => {
    // Merkezi config'den core URL'ini al ve WebSocket'e çevir
    try {
        const coreUrl = getServiceUrl('core', false);
        const url = new URL(coreUrl);
        const protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
        return `${protocol}//${url.host}`;
    } catch {
        // Fallback
        if (typeof window !== 'undefined') {
            const hostname = window.location.hostname;
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';

            if (hostname.endsWith('lifecycle.tr')) {
                return `${protocol}//api.lifecycle.tr`;
            }

            if (hostname === 'localhost' || hostname === '127.0.0.1') {
                return "ws://localhost:8000";
            }
        }
        return "wss://api.lifecycle.tr";
    }
};

// For REST calls, prefer relative paths to leverage Next.js proxy/rewrites
// This helps avoid CORS issues and works better behind reverse proxies
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || getBaseUrl();

const deriveWsUrl = (baseUrl: string) => {
    // If we have an explicit absolute API URL, derive WS from it
    if (baseUrl && baseUrl.startsWith('http')) {
        try {
            const url = new URL(baseUrl);
            const protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
            return `${protocol}//${url.host}`;
        } catch {
            return getWsBaseUrl();
        }
    }
    // Otherwise use detected base
    return getWsBaseUrl();
};

export const WS_BASE_URL = process.env.NEXT_PUBLIC_WS_URL || deriveWsUrl(API_BASE_URL);

export const ENDPOINTS = {
    AUTH: {
        LOGIN: `${API_BASE_URL}/api/v1/auth/login`,
        REGISTER: `${API_BASE_URL}/api/v1/auth/register`,
        ME: `${API_BASE_URL}/api/v1/auth/me`,
    },
    KYC: {
        SUBMIT: `${API_BASE_URL}/api/v1/kyc/submit`,
    },
    PUBLIC: {
        STATS: `${API_BASE_URL}/api/v1/public/stats`,
    },
    LIVE: {
        BALANCE: `${API_BASE_URL}/api/v1/live/balance`,
        POSITIONS: `${API_BASE_URL}/api/v1/live/positions`,
        ORDERS: `${API_BASE_URL}/api/v1/live/orders`,
        ORDER: `${API_BASE_URL}/api/v1/live/order`,
        TEST: `${API_BASE_URL}/api/v1/live/test`,
        DUST_SWEEP: `${API_BASE_URL}/api/v1/live/dust-sweep`,
    },
    WALLET: {
        HISTORY: `${API_BASE_URL}/api/v1/portfolio/trades`,
    },
    AI: {
        LOGS: `${API_BASE_URL}/api/v1/ai/logs`,
        STATS: `${API_BASE_URL}/api/v1/ai/stats`,
    },
    WS: {
        V1: `${WS_BASE_URL}/ws/v1`
    }
};
