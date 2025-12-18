interface SkeletonProps {
    className?: string;
    variant?: 'text' | 'circular' | 'rectangular';
    width?: string | number;
    height?: string | number;
    count?: number;
}

export function Skeleton({
    className = '',
    variant = 'text',
    width,
    height,
    count = 1
}: SkeletonProps) {
    const baseClass = 'animate-pulse bg-gradient-to-r from-gray-800 via-gray-700 to-gray-800 bg-[length:200%_100%]';

    const variantClass = {
        text: 'h-4 rounded',
        circular: 'rounded-full',
        rectangular: 'rounded-lg'
    }[variant];

    const style: React.CSSProperties = {
        width: width || (variant === 'text' ? '100%' : undefined),
        height: height || (variant === 'text' ? '1rem' : undefined),
        animation: 'shimmer 2s infinite'
    };

    const skeletons = Array.from({ length: count }, (_, i) => (
        <div
            key={i}
            className={`${baseClass} ${variantClass} ${className}`}
            style={style}
        />
    ));

    return count > 1 ? <div className="space-y-2">{skeletons}</div> : skeletons[0];
}

// Specific skeleton components
export function CardSkeleton() {
    return (
        <div className="bg-[#1a1d29] rounded-xl border border-gray-800 p-6">
            <Skeleton variant="rectangular" height={200} className="mb-4" />
            <Skeleton width="60%" className="mb-2" />
            <Skeleton width="40%" />
        </div>
    );
}

export function TableSkeleton({ rows = 5 }: { rows?: number }) {
    return (
        <div className="bg-[#1a1d29] rounded-xl border border-gray-800 overflow-hidden">
            <div className="p-4 border-b border-gray-800">
                <Skeleton width="30%" />
            </div>
            {Array.from({ length: rows }, (_, i) => (
                <div key={i} className="p-4 border-b border-gray-800 flex gap-4">
                    <Skeleton variant="circular" width={40} height={40} />
                    <div className="flex-1 space-y-2">
                        <Skeleton width="70%" />
                        <Skeleton width="40%" />
                    </div>
                </div>
            ))}
        </div>
    );
}

export function ChartSkeleton() {
    return (
        <div className="bg-[#1a1d29] rounded-xl border border-gray-800 p-6">
            <Skeleton width="40%" className="mb-4" />
            <Skeleton variant="rectangular" height={300} />
        </div>
    );
}

export function DashboardSkeleton() {
    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <Skeleton width={200} height={40} />
                <div className="flex gap-2">
                    <Skeleton variant="rectangular" width={100} height={40} />
                    <Skeleton variant="rectangular" width={100} height={40} />
                </div>
            </div>

            {/* Stats Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                {Array.from({ length: 4 }, (_, i) => (
                    <div key={i} className="bg-[#1a1d29] rounded-xl border border-gray-800 p-6">
                        <Skeleton width="60%" className="mb-2" />
                        <Skeleton width="40%" height={32} />
                    </div>
                ))}
            </div>

            {/* Chart */}
            <ChartSkeleton />

            {/* Table */}
            <TableSkeleton />
        </div>
    );
}

// Add shimmer animation to globals.css
export const shimmerKeyframes = `
@keyframes shimmer {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}
`;
