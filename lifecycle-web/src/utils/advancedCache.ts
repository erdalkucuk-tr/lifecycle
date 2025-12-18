/**
 * Multi-Layer Caching Strategy for %100 Performance
 * Implements browser cache, memory cache, and service worker cache
 */

// Cache configuration
const CACHE_CONFIG = {
    // Browser cache (IndexedDB)
    browser: {
        name: 'lifecycle-cache',
        version: 1,
        stores: {
            api: 'api-cache',
            static: 'static-cache',
            images: 'image-cache',
        },
    },
    // Memory cache (in-memory)
    memory: {
        maxSize: 100, // Maximum items
        ttl: 300000, // 5 minutes
    },
    // Service worker cache
    serviceWorker: {
        static: 'static-v1',
        dynamic: 'dynamic-v1',
        images: 'images-v1',
    },
};

/**
 * Memory Cache Implementation
 */
class MemoryCache<T> {
    private cache = new Map<string, { data: T; timestamp: number }>();
    private maxSize: number;
    private ttl: number;

    constructor(maxSize: number = 100, ttl: number = 300000) {
        this.maxSize = maxSize;
        this.ttl = ttl;
    }

    set(key: string, data: T): void {
        // Remove oldest if at capacity
        if (this.cache.size >= this.maxSize) {
            const firstKey = this.cache.keys().next().value;
            if (firstKey !== undefined) {
                this.cache.delete(firstKey);
            }
        }

        this.cache.set(key, {
            data,
            timestamp: Date.now(),
        });
    }

    get(key: string): T | null {
        const item = this.cache.get(key);

        if (!item) return null;

        // Check if expired
        if (Date.now() - item.timestamp > this.ttl) {
            this.cache.delete(key);
            return null;
        }

        return item.data;
    }

    clear(): void {
        this.cache.clear();
    }

    has(key: string): boolean {
        return this.cache.has(key) && this.get(key) !== null;
    }
}

/**
 * IndexedDB Cache Implementation
 */
class IndexedDBCache {
    private dbName: string;
    private version: number;
    private db: IDBDatabase | null = null;

    constructor(dbName: string, version: number) {
        this.dbName = dbName;
        this.version = version;
    }

    async init(): Promise<void> {
        return new Promise((resolve, reject) => {
            const request = indexedDB.open(this.dbName, this.version);

            request.onerror = () => reject(request.error);
            request.onsuccess = () => {
                this.db = request.result;
                resolve();
            };

            request.onupgradeneeded = (event) => {
                const db = (event.target as IDBOpenDBRequest).result;

                // Create object stores
                if (!db.objectStoreNames.contains('api-cache')) {
                    db.createObjectStore('api-cache', { keyPath: 'key' });
                }
                if (!db.objectStoreNames.contains('static-cache')) {
                    db.createObjectStore('static-cache', { keyPath: 'key' });
                }
                if (!db.objectStoreNames.contains('image-cache')) {
                    db.createObjectStore('image-cache', { keyPath: 'key' });
                }
            };
        });
    }

    async set(store: string, key: string, data: any, ttl?: number): Promise<void> {
        if (!this.db) await this.init();

        return new Promise((resolve, reject) => {
            const transaction = this.db!.transaction([store], 'readwrite');
            const objectStore = transaction.objectStore(store);

            const request = objectStore.put({
                key,
                data,
                timestamp: Date.now(),
                ttl: ttl || 3600000, // 1 hour default
            });

            request.onsuccess = () => resolve();
            request.onerror = () => reject(request.error);
        });
    }

    async get(store: string, key: string): Promise<any | null> {
        if (!this.db) await this.init();

        return new Promise((resolve, reject) => {
            const transaction = this.db!.transaction([store], 'readonly');
            const objectStore = transaction.objectStore(store);
            const request = objectStore.get(key);

            request.onsuccess = () => {
                const result = request.result;

                if (!result) {
                    resolve(null);
                    return;
                }

                // Check if expired
                if (Date.now() - result.timestamp > result.ttl) {
                    this.delete(store, key);
                    resolve(null);
                    return;
                }

                resolve(result.data);
            };
            request.onerror = () => reject(request.error);
        });
    }

    async delete(store: string, key: string): Promise<void> {
        if (!this.db) await this.init();

        return new Promise((resolve, reject) => {
            const transaction = this.db!.transaction([store], 'readwrite');
            const objectStore = transaction.objectStore(store);
            const request = objectStore.delete(key);

            request.onsuccess = () => resolve();
            request.onerror = () => reject(request.error);
        });
    }

    async clear(store: string): Promise<void> {
        if (!this.db) await this.init();

        return new Promise((resolve, reject) => {
            const transaction = this.db!.transaction([store], 'readwrite');
            const objectStore = transaction.objectStore(store);
            const request = objectStore.clear();

            request.onsuccess = () => resolve();
            request.onerror = () => reject(request.error);
        });
    }
}

/**
 * Multi-Layer Cache Manager
 */
class CacheManager {
    private memoryCache: MemoryCache<any>;
    private indexedDBCache: IndexedDBCache;

    constructor() {
        this.memoryCache = new MemoryCache(
            CACHE_CONFIG.memory.maxSize,
            CACHE_CONFIG.memory.ttl
        );
        this.indexedDBCache = new IndexedDBCache(
            CACHE_CONFIG.browser.name,
            CACHE_CONFIG.browser.version
        );
    }

    async get(key: string, store: string = 'api-cache'): Promise<any | null> {
        // Try memory cache first (fastest)
        const memoryData = this.memoryCache.get(key);
        if (memoryData !== null) {
            return memoryData;
        }

        // Try IndexedDB (slower but persistent)
        const dbData = await this.indexedDBCache.get(store, key);
        if (dbData !== null) {
            // Populate memory cache
            this.memoryCache.set(key, dbData);
            return dbData;
        }

        return null;
    }

    async set(key: string, data: any, store: string = 'api-cache', ttl?: number): Promise<void> {
        // Set in both caches
        this.memoryCache.set(key, data);
        await this.indexedDBCache.set(store, key, data, ttl);
    }

    async delete(key: string, store: string = 'api-cache'): Promise<void> {
        this.memoryCache.clear();
        await this.indexedDBCache.delete(store, key);
    }

    async clearAll(): Promise<void> {
        this.memoryCache.clear();
        await this.indexedDBCache.clear('api-cache');
        await this.indexedDBCache.clear('static-cache');
        await this.indexedDBCache.clear('image-cache');
    }
}

// Singleton instance
let cacheManager: CacheManager | null = null;

export function getCacheManager(): CacheManager {
    if (!cacheManager) {
        cacheManager = new CacheManager();
    }
    return cacheManager;
}

/**
 * Cached fetch wrapper
 */
export async function cachedFetch<T>(
    url: string,
    options?: RequestInit,
    ttl?: number
): Promise<T> {
    const cache = getCacheManager();
    const cacheKey = `fetch:${url}:${JSON.stringify(options || {})}`;

    // Try cache first
    const cached = await cache.get(cacheKey);
    if (cached !== null) {
        return cached;
    }

    // Fetch and cache
    const response = await fetch(url, options);
    const data = await response.json();

    await cache.set(cacheKey, data, 'api-cache', ttl);

    return data;
}
