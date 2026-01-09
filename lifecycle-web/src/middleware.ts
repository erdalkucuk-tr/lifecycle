import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

// Comprehensive list of bot User-Agents to block from internal pages
const BOT_KEYWORDS = [
    // Search Engine Bots
    'googlebot', 'bingbot', 'yandexbot', 'duckduckbot', 'slurp', 'baiduspider',
    'sogou', 'exabot', 'ia_archiver', 'msnbot', 'teoma', 'gigabot',
    // Social Media Bots
    'facebookexternalhit', 'twitterbot', 'linkedinbot', 'pinterestbot',
    'discordbot', 'telegrambot', 'whatsapp', 'slackbot', 'vkshare',
    // SEO & Analytics Tools
    'semrushbot', 'ahrefsbot', 'mj12bot', 'dotbot', 'rogerbot', 'screaming frog',
    'seokicks', 'sistrix', 'blexbot', 'linkdexbot', 'megaindex', 'serpstatbot',
    'dataforseo', 'seobilitybot', 'petalbot', 'bytespider',
    // Other Crawlers
    'applebot', 'redditbot', 'embedly', 'quora', 'outbrain', 'flipboard',
    'tumblr', 'bitlybot', 'skypeuripreview', 'nuzzel', 'qwantify',
    'crawler', 'spider', 'bot/', 'crawl', 'archive'
];

// Paths that are always public (no bot blocking)
const PUBLIC_PATHS = ['/', '/robots.txt', '/sitemap.xml', '/favicon.ico'];

export function middleware(request: NextRequest) {
    const { pathname } = request.nextUrl;
    const userAgent = request.headers.get('user-agent')?.toLowerCase() || '';

    // 1. Allow public paths and static assets
    if (PUBLIC_PATHS.includes(pathname) || 
        pathname.startsWith('/_next') || 
        pathname.match(/\.(ico|png|jpg|jpeg|svg|webp|css|js|woff|woff2)$/)) {
        return NextResponse.next();
    }

    // 2. SEO Gating: Block ALL bots from internal pages
    const isBot = BOT_KEYWORDS.some(keyword => userAgent.includes(keyword));

    if (isBot) {
        // Return 403 with noindex header
        return new NextResponse(
            JSON.stringify({ error: '403 Forbidden - Access Restricted' }),
            { 
                status: 403, 
                headers: { 
                    'content-type': 'application/json',
                    'X-Robots-Tag': 'noindex, nofollow, noarchive, nosnippet'
                } 
            }
        );
    }

    // 3. Add noindex header to all non-public pages for extra protection
    const response = NextResponse.next();
    response.headers.set('X-Robots-Tag', 'noindex, nofollow, noarchive, nosnippet');
    
    return response;
}

export const config = {
    matcher: [
        '/((?!_next/static|_next/image|favicon.ico).*)',
    ],
};
