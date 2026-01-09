/**
 * Server Components and Static Generation Utilities
 * Maximizes Next.js 14 capabilities for %100 performance
 */

import { Metadata } from 'next';
import React from 'react';

// Metadata generation for SEO and performance
export function generateMetadata(
    title: string,
    description: string,
    keywords?: string[]
): Metadata {
    return {
        title: `${title} | Lifecycle Scalping AI`,
        description,
        keywords: keywords?.join(', '),
        authors: [{ name: 'Lifecycle Team' }],
        openGraph: {
            title,
            description,
            type: 'website',
            siteName: 'Lifecycle Scalping AI',
        },
        twitter: {
            card: 'summary_large_image',
            title,
            description,
        },
        robots: {
            index: true,
            follow: true,
        },
    };
}

// Static params generation for dynamic routes
export async function generateStaticParams() {
    // Pre-generate static pages for common routes
    return [
        { slug: 'dashboard' },
        { slug: 'performance' },
        { slug: 'trades' },
        { slug: 'settings' },
    ];
}

// Revalidation configuration
export const revalidate = 60; // Revalidate every 60 seconds

// Dynamic configuration
export const dynamic = 'force-dynamic'; // For real-time data
export const dynamicParams = true;

// Fetch cache configuration
export const fetchCache = 'default-cache';

// Runtime configuration
export const runtime = 'nodejs'; // or 'edge' for edge runtime

/**
 * Server-side data fetching with caching
 */
export async function fetchServerData<T>(
    url: string,
    options?: RequestInit
): Promise<T> {
    const response = await fetch(url, {
        ...options,
        next: {
            revalidate: 60, // Cache for 60 seconds
            tags: ['api-data'],
        },
    });

    if (!response.ok) {
        throw new Error(`Failed to fetch: ${response.statusText}`);
    }

    return response.json();
}



/**
 * Parallel data fetching
 */
export async function fetchParallelData() {
    const [tickers, portfolio, stats] = await Promise.all([
        fetchServerData('/api/tickers'),
        fetchServerData('/api/portfolio'),
        fetchServerData('/api/stats'),
    ]);

    return { tickers, portfolio, stats };
}

/**
 * Incremental Static Regeneration (ISR)
 */
export const ISRConfig = {
    revalidate: 60, // Regenerate every 60 seconds
    tags: ['market-data', 'user-data'],
};

/**
 * Edge runtime configuration for maximum performance
 */
export const EdgeConfig = {
    runtime: 'edge',
    regions: ['iad1', 'sfo1'], // Deploy to multiple edge locations
};
