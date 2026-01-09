/** @type {import('next').NextConfig} */
const nextConfig = {
    reactStrictMode: true,
    output: 'standalone',

    // Image optimization
    images: {
        remotePatterns: [
            {
                protocol: 'https',
                hostname: 'localhost',
            },
            {
                protocol: 'https',
                hostname: 'binance.com',
            },
            {
                protocol: 'https',
                hostname: '*.binance.com',
            },
        ],
        formats: ['image/avif', 'image/webp'],
        deviceSizes: [640, 750, 828, 1080, 1200, 1920, 2048, 3840],
        imageSizes: [16, 32, 48, 64, 96, 128, 256, 384],
    },

    // TypeScript
    typescript: {
        ignoreBuildErrors: true,
    },

    // Compression
    compress: true,

    // Turbopack config (Next.js 16+)
    turbopack: {},

    // Security headers
    async headers() {
        return [
            {
                source: '/:path*',
                headers: [
                    {
                        key: 'X-DNS-Prefetch-Control',
                        value: 'on'
                    },
                    {
                        key: 'Strict-Transport-Security',
                        value: 'max-age=63072000; includeSubDomains; preload'
                    },
                    {
                        key: 'X-Frame-Options',
                        value: 'SAMEORIGIN'
                    },
                    {
                        key: 'X-Content-Type-Options',
                        value: 'nosniff'
                    },
                    {
                        key: 'X-XSS-Protection',
                        value: '1; mode=block'
                    },
                    {
                        key: 'Referrer-Policy',
                        value: 'strict-origin-when-cross-origin'
                    },
                ],
            },
        ];
    },

    // API Rewrites - Proxy to backend
    async rewrites() {
        // Use INTERNAL_API_URL for docker-to-docker communication
        const backendUrl = process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || 'http://core:8000';

        return [
            {
                source: '/api/:path*',
                destination: `${backendUrl}/api/:path*`,
            },
            {
                source: '/ws/:path*',
                destination: `${backendUrl}/ws/:path*`,
            },
            {
                source: '/health/:path*',
                destination: `${backendUrl}/health/:path*`,
            },
            {
                source: '/health',
                destination: `${backendUrl}/health`,
            },
        ];
    },

    // Redirects
    async redirects() {
        return [
            {
                source: '/logs',
                destination: '/dashboard/logs',
                permanent: true,
            },
        ];
    },

    // Environment variables
    env: {
        NEXT_PUBLIC_APP_VERSION: process.env.npm_package_version || '1.0.0',
        NEXT_PUBLIC_BUILD_TIME: new Date().toISOString(),
    },


    // Logging
    logging: {
        fetches: {
            fullUrl: true,
        },
    },

    // Experimental features
    experimental: {
        optimizePackageImports: ['lucide-react'],
    },
};

module.exports = nextConfig;
