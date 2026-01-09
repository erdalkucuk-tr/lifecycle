/**
 * Throttle function - limits function calls to once per specified time
 */
export function throttle<T extends (...args: any[]) => any>(
    func: T,
    limit: number
): (...args: Parameters<T>) => void {
    let inThrottle: boolean;
    let lastResult: ReturnType<T>;

    return function (this: any, ...args: Parameters<T>): void {
        if (!inThrottle) {
            inThrottle = true;
            lastResult = func.apply(this, args);

            setTimeout(() => {
                inThrottle = false;
            }, limit);
        }
    };
}

/**
 * Debounce function - delays function execution until after wait time
 */
export function debounce<T extends (...args: any[]) => any>(
    func: T,
    wait: number
): (...args: Parameters<T>) => void {
    let timeout: NodeJS.Timeout | null = null;

    return function (this: any, ...args: Parameters<T>): void {
        const later = () => {
            timeout = null;
            func.apply(this, args);
        };

        if (timeout) clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * Batch updates - collects multiple updates and processes them together
 */
export class BatchProcessor<T> {
    private batch: T[] = [];
    private timeout: NodeJS.Timeout | null = null;
    private readonly delay: number;
    private readonly processor: (items: T[]) => void;

    constructor(processor: (items: T[]) => void, delay: number = 100) {
        this.processor = processor;
        this.delay = delay;
    }

    add(item: T): void {
        this.batch.push(item);

        if (this.timeout) {
            clearTimeout(this.timeout);
        }

        this.timeout = setTimeout(() => {
            this.flush();
        }, this.delay);
    }

    flush(): void {
        if (this.batch.length > 0) {
            this.processor([...this.batch]);
            this.batch = [];
        }
        this.timeout = null;
    }
}

/**
 * Request Animation Frame throttle - for smooth animations
 */
export function rafThrottle<T extends (...args: any[]) => any>(
    func: T
): (...args: Parameters<T>) => void {
    let rafId: number | null = null;

    return function (this: any, ...args: Parameters<T>): void {
        if (rafId === null) {
            rafId = requestAnimationFrame(() => {
                func.apply(this, args);
                rafId = null;
            });
        }
    };
}

/**
 * Memoize expensive calculations
 */
export function memoize<T extends (...args: any[]) => any>(
    func: T,
    resolver?: (...args: Parameters<T>) => string
): T {
    const cache = new Map<string, ReturnType<T>>();

    return ((...args: Parameters<T>): ReturnType<T> => {
        const key = resolver ? resolver(...args) : JSON.stringify(args);

        if (cache.has(key)) {
            return cache.get(key)!;
        }

        const result = func(...args);
        cache.set(key, result);
        return result;
    }) as T;
}
