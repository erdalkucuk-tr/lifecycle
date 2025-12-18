import React from "react";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

// Utility for merging tailwind classes
function cn(...inputs: ClassValue[]) {
    return twMerge(clsx(inputs));
}

interface ResponsiveGridProps extends React.HTMLAttributes<HTMLDivElement> {
    children: React.ReactNode;
    cols?: {
        sm?: number; // Mobile (< 640px)
        md?: number; // Tablet (640px - 1024px)
        lg?: number; // Desktop (1024px - 1536px)
        xl?: number; // Large Desktop (1536px - 1920px)
        "2xl"?: number; // Ultra Wide (1920px - 3840px)
        "4k"?: number; // Wall Mode (> 3840px)
    };
    gap?: "sm" | "md" | "lg" | "none";
}

/**
 * High-Performance Responsive Grid Component.
 * Automatically adapts column count from Mobile to 4K Wall Mode.
 * No runtime JavaScript re-calculations - uses pure CSS Grid via Tailwind.
 */
export const ResponsiveGrid = ({
    children,
    className,
    cols = {
        sm: 1,
        md: 2,
        lg: 3,
        xl: 4,
        "2xl": 5,
        "4k": 6,
    },
    gap = "md",
    ...props
}: ResponsiveGridProps) => {
    // Map prop values to Tailwind classes
    const gapClass = {
        none: "gap-0",
        sm: "gap-2",
        md: "gap-4",
        lg: "gap-6",
    }[gap];

    // Generate column classes based on props
    // We use style overrides or dynamic class mapping would require a huge whitelist.
    // However, since we defined specific values, we can map them.
    // Note: Tailwind v3+ supports arbitrary values like grid-cols-[N]

    return (
        <div
            className={cn(
                "grid w-full",
                gapClass,
                // Mobile (Default)
                `grid-cols-${cols.sm}`,
                // Tablet
                cols.md && `md:grid-cols-${cols.md}`,
                // Desktop
                cols.lg && `lg:grid-cols-${cols.lg}`,
                // XL Desktop
                cols.xl && `xl:grid-cols-${cols.xl}`,
                // 3XL (1920px+)
                cols["2xl"] && `3xl:grid-cols-${cols["2xl"]}`,
                // 4K (3840px+)
                cols["4k"] && `4k:grid-cols-${cols["4k"]}`,
                className
            )}
            {...props}
        >
            {children}
        </div>
    );
};

interface GridItemProps extends React.HTMLAttributes<HTMLDivElement> {
    span?: {
        sm?: number;
        md?: number;
        lg?: number;
        "4k"?: number;
    } | "full";
}

export const GridItem = ({ children, className, span, ...props }: GridItemProps) => {
    let spanClasses = "";

    if (span === "full") {
        spanClasses = "col-span-full";
    } else if (typeof span === "object") {
        if (span.sm) spanClasses += `col-span-${span.sm} `;
        if (span.md) spanClasses += `md:col-span-${span.md} `;
        if (span.lg) spanClasses += `lg:col-span-${span.lg} `;
        if (span["4k"]) spanClasses += `4k:col-span-${span["4k"]} `;
    }

    return (
        <div className={cn("min-h-[100px]", spanClasses, className)} {...props}>
            {children}
        </div>
    );
};
