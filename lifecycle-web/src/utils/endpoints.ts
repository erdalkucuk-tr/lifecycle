
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const WS_BASE_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";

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
    WS: {
        V1: `${WS_BASE_URL}/ws/v1`
    }
};
