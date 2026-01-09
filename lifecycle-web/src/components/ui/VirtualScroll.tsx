import { useEffect, useRef, useState, ReactNode } from 'react';

interface VirtualScrollProps<T> {
    items: T[];
    itemHeight: number;
    containerHeight: number;
    renderItem: (item: T, index: number) => ReactNode;
    overscan?: number;
    className?: string;
}

export function VirtualScroll<T>({
    items,
    itemHeight,
    containerHeight,
    renderItem,
    overscan = 3,
    className = ''
}: VirtualScrollProps<T>) {
    const [scrollTop, setScrollTop] = useState(0);
    const containerRef = useRef<HTMLDivElement>(null);

    const totalHeight = items.length * itemHeight;
    const startIndex = Math.max(0, Math.floor(scrollTop / itemHeight) - overscan);
    const endIndex = Math.min(
        items.length - 1,
        Math.ceil((scrollTop + containerHeight) / itemHeight) + overscan
    );

    const visibleItems = items.slice(startIndex, endIndex + 1);
    const offsetY = startIndex * itemHeight;

    const handleScroll = (e: React.UIEvent<HTMLDivElement>) => {
        setScrollTop(e.currentTarget.scrollTop);
    };

    return (
        <div
            ref={containerRef}
            onScroll={handleScroll}
            className={`overflow-auto ${className}`}
            style={{ height: containerHeight }}
        >
            <div style={{ height: totalHeight, position: 'relative' }}>
                <div style={{ transform: `translateY(${offsetY}px)` }}>
                    {visibleItems.map((item, index) => (
                        <div
                            key={startIndex + index}
                            style={{ height: itemHeight }}
                        >
                            {renderItem(item, startIndex + index)}
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}

// Optimized list component with virtual scrolling
interface OptimizedListProps<T> {
    items: T[];
    renderItem: (item: T, index: number) => ReactNode;
    estimatedItemHeight?: number;
    containerClassName?: string;
    emptyMessage?: string;
}

export function OptimizedList<T>({
    items,
    renderItem,
    estimatedItemHeight = 80,
    containerClassName = '',
    emptyMessage = 'No items found'
}: OptimizedListProps<T>) {
    if (items.length === 0) {
        return (
            <div className="flex items-center justify-center py-12 text-gray-400">
                {emptyMessage}
            </div>
        );
    }

    // Use virtual scrolling for large lists
    if (items.length > 50) {
        return (
            <VirtualScroll
                items={items}
                itemHeight={estimatedItemHeight}
                containerHeight={600}
                renderItem={renderItem}
                className={containerClassName}
            />
        );
    }

    // Regular rendering for small lists
    return (
        <div className={containerClassName}>
            {items.map((item, index) => (
                <div key={index}>{renderItem(item, index)}</div>
            ))}
        </div>
    );
}
