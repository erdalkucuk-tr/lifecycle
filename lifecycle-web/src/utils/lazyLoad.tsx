/**
 * Dynamic Import Utilities for Code Splitting
 * Reduces initial bundle size and improves load time
 */

import dynamic from 'next/dynamic';
import React from 'react';

// Loading components
const DefaultLoading = () => (
    <div className="flex items-center justify-center p-12">
        <div className="w-8 h-8 border-4 border-binance-yellow border-t-transparent rounded-full animate-spin" />
    </div>
);

/**
 * Lazy load component with custom loading state
 */
export function lazyLoad<P extends object>(
    importFunc: () => Promise<{ default: React.ComponentType<P> }>,
    LoadingComponent: React.FC = DefaultLoading
) {
    return dynamic(importFunc, {
        loading: () => <LoadingComponent />,
        ssr: false
    });
}

/**
 * Preload component for better UX
 */
export function preloadComponent(importFunc: () => Promise<unknown>) {
    importFunc();
}

/**
 * Route-based code splitting configuration
 */
export const ROUTE_CHUNKS = {
    // Critical routes (preload)
    critical: [
        '/dashboard',
        '/login',
        '/register'
    ],

    // Important routes (load on demand)
    important: [
        '/performance',
        '/trades',
        '/settings'
    ],

    // Optional routes (lazy load)
    optional: [
        '/admin',
        '/backtest',
        '/social',
        '/marketplace'
    ]
};

/**
 * Preload critical routes on app init
 */
export function preloadCriticalRoutes() {
    if (typeof window !== 'undefined') {
        // Preload critical components
        ROUTE_CHUNKS.critical.forEach(route => {
            const link = document.createElement('link');
            link.rel = 'prefetch';
            link.href = route;
            document.head.appendChild(link);
        });
    }
}
