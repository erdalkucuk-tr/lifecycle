import { MetadataRoute } from 'next';

/**
 * 🛡️ IRON DOME SEO PROTOCOL
 * 
 * This file strictly controls crawler access.
 * Rule 1: The designated User Agent '*' (everyone) is allowed on the Landing Page.
 * Rule 2: ALL other paths are strictly Forbidden to ensure data sovereignty.
 */
export default function robots(): MetadataRoute.Robots {
    return {
        rules: {
            userAgent: '*',
            allow: '/$', // Only allow the exact root path
            disallow: '/', // Disallow everything else (Wildcard block)
        },
    };
}
