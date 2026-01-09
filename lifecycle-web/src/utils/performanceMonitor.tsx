/**
 * Performance Monitoring and Analytics
 * Tracks and reports application performance metrics
 */

import React from 'react';

interface PerformanceMetrics {
    // Core Web Vitals
    FCP?: number;  // First Contentful Paint
    LCP?: number;  // Largest Contentful Paint
    FID?: number;  // First Input Delay
    CLS?: number;  // Cumulative Layout Shift
    TTFB?: number; // Time to First Byte

    // Custom metrics
    pageLoadTime?: number;
    apiResponseTime?: number;
    renderTime?: number;
    memoryUsage?: number;
}

class PerformanceMonitor {
    private metrics: PerformanceMetrics = {};
    private observers: PerformanceObserver[] = [];

    constructor() {
        if (typeof window !== 'undefined') {
            this.initializeObservers();
            this.trackPageLoad();
        }
    }

    private initializeObservers() {
        // Observe paint timing
        if ('PerformanceObserver' in window) {
            try {
                // LCP Observer
                const lcpObserver = new PerformanceObserver((list) => {
                    const entries = list.getEntries();
                    const lastEntry = entries[entries.length - 1] as any;
                    this.metrics.LCP = lastEntry.renderTime || lastEntry.loadTime;
                    if (this.metrics.LCP !== undefined) this.reportMetric('LCP', this.metrics.LCP);
                });
                lcpObserver.observe({ entryTypes: ['largest-contentful-paint'] });
                this.observers.push(lcpObserver);

                // FID Observer
                const fidObserver = new PerformanceObserver((list) => {
                    const entries = list.getEntries();
                    entries.forEach((entry: any) => {
                        this.metrics.FID = entry.processingStart - entry.startTime;
                        if (this.metrics.FID !== undefined) this.reportMetric('FID', this.metrics.FID);
                    });
                });
                fidObserver.observe({ entryTypes: ['first-input'] });
                this.observers.push(fidObserver);

                // CLS Observer
                let clsValue = 0;
                const clsObserver = new PerformanceObserver((list) => {
                    for (const entry of list.getEntries() as any[]) {
                        if (!entry.hadRecentInput) {
                            clsValue += entry.value;
                            this.metrics.CLS = clsValue;
                            if (this.metrics.CLS !== undefined) this.reportMetric('CLS', this.metrics.CLS);
                        }
                    }
                });
                clsObserver.observe({ entryTypes: ['layout-shift'] });
                this.observers.push(clsObserver);
            } catch (e) {
//                console.warn('Performance observers not fully supported');
            }
        }
    }

    private trackPageLoad() {
        if ('performance' in window) {
            window.addEventListener('load', () => {
                setTimeout(() => {
                    const perfData = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming;

                    if (perfData) {
                        this.metrics.FCP = perfData.responseStart - perfData.fetchStart;
                        this.metrics.TTFB = perfData.responseStart - perfData.requestStart;
                        this.metrics.pageLoadTime = perfData.loadEventEnd - perfData.fetchStart;

                        this.reportMetric('FCP', this.metrics.FCP);
                        this.reportMetric('TTFB', this.metrics.TTFB);
                        this.reportMetric('PageLoad', this.metrics.pageLoadTime);
                    }

                    // Memory usage
                    if ((performance as any).memory) {
                        const memory = (performance as any).memory;
                        this.metrics.memoryUsage = memory.usedJSHeapSize / memory.jsHeapSizeLimit;
                        this.reportMetric('Memory', this.metrics.memoryUsage * 100);
                    }
                }, 0);
            });
        }
    }

    public trackAPICall(url: string, duration: number) {
        this.metrics.apiResponseTime = duration;
        this.reportMetric('API', duration, { url });
    }

    public trackRender(componentName: string, duration: number) {
        this.metrics.renderTime = duration;
        this.reportMetric('Render', duration, { component: componentName });
    }

    private reportMetric(name: string, value: number, extra?: any) {
        // Console log in development
        if (process.env.NODE_ENV === 'development') {
//            // console.log(`[Performance] ${name}:`, value.toFixed(2), extra || '');
        }

        // Send to analytics service (e.g., Google Analytics, Mixpanel)
        if (typeof window !== 'undefined' && (window as any).gtag) {
            (window as any).gtag('event', 'performance_metric', {
                metric_name: name,
                metric_value: value,
                ...extra
            });
        }

        // Store in localStorage for debugging
        if (process.env.NODE_ENV === 'development') {
            const perfLog = JSON.parse(localStorage.getItem('perf_log') || '[]');
            perfLog.push({
                timestamp: new Date().toISOString(),
                metric: name,
                value,
                ...extra
            });
            // Keep only last 100 entries
            if (perfLog.length > 100) perfLog.shift();
            localStorage.setItem('perf_log', JSON.stringify(perfLog));
        }
    }

    public getMetrics(): PerformanceMetrics {
        return { ...this.metrics };
    }

    public getScore(): number {
        // Calculate performance score (0-100)
        let score = 100;

        // LCP: Good < 2.5s, Needs Improvement < 4s, Poor >= 4s
        if (this.metrics.LCP) {
            if (this.metrics.LCP > 4000) score -= 30;
            else if (this.metrics.LCP > 2500) score -= 15;
        }

        // FID: Good < 100ms, Needs Improvement < 300ms, Poor >= 300ms
        if (this.metrics.FID) {
            if (this.metrics.FID > 300) score -= 20;
            else if (this.metrics.FID > 100) score -= 10;
        }

        // CLS: Good < 0.1, Needs Improvement < 0.25, Poor >= 0.25
        if (this.metrics.CLS) {
            if (this.metrics.CLS > 0.25) score -= 25;
            else if (this.metrics.CLS > 0.1) score -= 10;
        }

        // TTFB: Good < 800ms, Needs Improvement < 1800ms, Poor >= 1800ms
        if (this.metrics.TTFB) {
            if (this.metrics.TTFB > 1800) score -= 15;
            else if (this.metrics.TTFB > 800) score -= 5;
        }

        return Math.max(0, Math.min(100, score));
    }

    public cleanup() {
        this.observers.forEach(observer => observer.disconnect());
        this.observers = [];
    }
}

// Singleton instance
let performanceMonitor: PerformanceMonitor | null = null;

export function getPerformanceMonitor(): PerformanceMonitor {
    if (!performanceMonitor) {
        performanceMonitor = new PerformanceMonitor();
    }
    return performanceMonitor;
}

// React hook for performance monitoring
export function usePerformanceMonitor() {
    const monitor = getPerformanceMonitor();

    return {
        trackAPICall: (url: string, duration: number) => monitor.trackAPICall(url, duration),
        trackRender: (component: string, duration: number) => monitor.trackRender(component, duration),
        getMetrics: () => monitor.getMetrics(),
        getScore: () => monitor.getScore()
    };
}

// HOC for tracking component render time
export function withPerformanceTracking<P extends object>(
    Component: React.ComponentType<P>,
    componentName: string
) {
    return function PerformanceTrackedComponent(props: P) {
        const startTime = performance.now();

        React.useEffect(() => {
            const endTime = performance.now();
            const duration = endTime - startTime;
            getPerformanceMonitor().trackRender(componentName, duration);
        }, []);

        return <Component {...props} />;
    };
}

// Utility to track API calls
export async function trackAPICall<T>(
    url: string,
    fetchFn: () => Promise<T>
): Promise<T> {
    const startTime = performance.now();

    try {
        const result = await fetchFn();
        const duration = performance.now() - startTime;
        getPerformanceMonitor().trackAPICall(url, duration);
        return result;
    } catch (error) {
        const duration = performance.now() - startTime;
        getPerformanceMonitor().trackAPICall(url, duration);
        throw error;
    }
}
