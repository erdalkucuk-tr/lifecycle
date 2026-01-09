import { useEffect, useRef, useState } from 'react';

interface UseAutoSaveOptions<T> {
    data: T;
    onSave: (data: T) => Promise<void>;
    delay?: number; // milliseconds
    enabled?: boolean;
}

export function useAutoSave<T>({
    data,
    onSave,
    delay = 1000,
    enabled = true
}: UseAutoSaveOptions<T>) {
    const [isSaving, setIsSaving] = useState(false);
    const [lastSaved, setLastSaved] = useState<Date | null>(null);
    const [error, setError] = useState<string | null>(null);
    const timeoutRef = useRef<NodeJS.Timeout | undefined>(undefined);
    const previousDataRef = useRef<T>(data);

    useEffect(() => {
        if (!enabled) return;

        // Check if data has actually changed
        const hasChanged = JSON.stringify(data) !== JSON.stringify(previousDataRef.current);

        if (!hasChanged) return;

        // Clear existing timeout
        if (timeoutRef.current) {
            clearTimeout(timeoutRef.current);
        }

        // Set new timeout for auto-save
        timeoutRef.current = setTimeout(async () => {
            setIsSaving(true);
            setError(null);

            try {
                await onSave(data);
                setLastSaved(new Date());
                previousDataRef.current = data;
            } catch (err: any) {
                setError(err.message || 'Failed to save');
                // console.error('Auto-save error:', err);

            } finally {
                setIsSaving(false);
            }
        }, delay);

        return () => {
            if (timeoutRef.current) {
                clearTimeout(timeoutRef.current);
            }
        };
    }, [data, onSave, delay, enabled]);

    const saveNow = async () => {
        if (timeoutRef.current) {
            clearTimeout(timeoutRef.current);
        }

        setIsSaving(true);
        setError(null);

        try {
            await onSave(data);
            setLastSaved(new Date());
            previousDataRef.current = data;
        } catch (err: any) {
            setError(err.message || 'Failed to save');
            throw err;
        } finally {
            setIsSaving(false);
        }
    };

    return {
        isSaving,
        lastSaved,
        error,
        saveNow
    };
}

// Auto-save indicator component
export function AutoSaveIndicator({
    isSaving,
    lastSaved,
    error
}: {
    isSaving: boolean;
    lastSaved: Date | null;
    error: string | null;
}) {
    const getTimeAgo = (date: Date) => {
        const seconds = Math.floor((new Date().getTime() - date.getTime()) / 1000);
        if (seconds < 60) return 'just now';
        const minutes = Math.floor(seconds / 60);
        if (minutes < 60) return `${minutes}m ago`;
        const hours = Math.floor(minutes / 60);
        return `${hours}h ago`;
    };

    if (error) {
        return (
            <div className="flex items-center gap-2 text-red-500 text-sm">
                <div className="w-2 h-2 rounded-full bg-red-500" />
                <span>Failed to save: {error}</span>
            </div>
        );
    }

    if (isSaving) {
        return (
            <div className="flex items-center gap-2 text-yellow-500 text-sm">
                <div className="w-2 h-2 rounded-full bg-yellow-500 animate-pulse" />
                <span>Saving...</span>
            </div>
        );
    }

    if (lastSaved) {
        return (
            <div className="flex items-center gap-2 text-green-500 text-sm">
                <div className="w-2 h-2 rounded-full bg-green-500" />
                <span>Saved {getTimeAgo(lastSaved)}</span>
            </div>
        );
    }

    return null;
}
