import { useEffect, useState } from 'react';

/**
 * Hook to detect if the current tab is visible
 * Useful for pausing/resuming intervals when tab is not active
 */
export function useTabVisibility() {
    const [isVisible, setIsVisible] = useState(!document.hidden);

    useEffect(() => {
        const handleVisibilityChange = () => {
            setIsVisible(!document.hidden);
        };

        document.addEventListener('visibilitychange', handleVisibilityChange);

        return () => {
            document.removeEventListener('visibilitychange', handleVisibilityChange);
        };
    }, []);

    return isVisible;
}

/**
 * Hook to run an interval only when tab is visible
 * Automatically pauses when tab is hidden
 */
export function useVisibleInterval(
    callback: () => void,
    delay: number | null,
    enabled: boolean = true
) {
    const isVisible = useTabVisibility();

    useEffect(() => {
        if (!enabled || delay === null || !isVisible) {
            return;
        }

        const interval = setInterval(callback, delay);

        return () => clearInterval(interval);
    }, [callback, delay, enabled, isVisible]);
}

/**
 * Hook to detect if user is idle (no interaction)
 * Useful for reducing updates when user is not active
 */
export function useIdleDetection(timeout: number = 60000) {
    const [isIdle, setIsIdle] = useState(false);

    useEffect(() => {
        let idleTimer: NodeJS.Timeout;

        const resetTimer = () => {
            setIsIdle(false);
            clearTimeout(idleTimer);
            idleTimer = setTimeout(() => setIsIdle(true), timeout);
        };

        const events = ['mousedown', 'mousemove', 'keypress', 'scroll', 'touchstart'];

        events.forEach(event => {
            document.addEventListener(event, resetTimer, true);
        });

        resetTimer();

        return () => {
            clearTimeout(idleTimer);
            events.forEach(event => {
                document.removeEventListener(event, resetTimer, true);
            });
        };
    }, [timeout]);

    return isIdle;
}

/**
 * Combined hook for smart resource management
 * Reduces activity when tab is hidden or user is idle
 */
export function useSmartActivity(idleTimeout: number = 60000) {
    const isVisible = useTabVisibility();
    const isIdle = useIdleDetection(idleTimeout);

    return {
        isVisible,
        isIdle,
        isActive: isVisible && !isIdle,
        shouldUpdate: isVisible && !isIdle
    };
}
