import Image from 'next/image';
import { useState } from 'react';

interface OptimizedImageProps {
    src: string;
    alt: string;
    width?: number;
    height?: number;
    className?: string;
    priority?: boolean;
    quality?: number;
    placeholder?: 'blur' | 'empty';
    blurDataURL?: string;
}

/**
 * Optimized Image Component using Next.js Image
 * Automatic lazy loading, responsive images, and WebP conversion
 */
export function OptimizedImage({
    src,
    alt,
    width,
    height,
    className = '',
    priority = false,
    quality = 75,
    placeholder = 'empty',
    blurDataURL
}: OptimizedImageProps) {
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(false);

    if (error) {
        return (
            <div className={`bg-gray-800 flex items-center justify-center ${className}`}>
                <span className="text-gray-500 text-sm">Görsel yüklenemedi</span>
            </div>
        );
    }

    return (
        <div className={`relative ${className}`}>
            <Image
                src={src}
                alt={alt}
                width={width}
                height={height}
                quality={quality}
                priority={priority}
                placeholder={placeholder}
                blurDataURL={blurDataURL}
                className={`transition-opacity duration-300 ${isLoading ? 'opacity-0' : 'opacity-100'
                    }`}
                onLoadingComplete={() => setIsLoading(false)}
                onError={() => setError(true)}
            />
            {isLoading && (
                <div className="absolute inset-0 bg-gray-800 animate-pulse" />
            )}
        </div>
    );
}

/**
 * Avatar component with optimized loading
 */
export function OptimizedAvatar({
    src,
    name,
    size = 40,
    className = ''
}: {
    src?: string;
    name: string;
    size?: number;
    className?: string;
}) {
    const initials = name
        .split(' ')
        .map(n => n[0])
        .join('')
        .toUpperCase()
        .slice(0, 2);

    if (!src) {
        return (
            <div
                className={`flex items-center justify-center bg-binance-yellow text-black font-bold rounded-full ${className}`}
                style={{ width: size, height: size, fontSize: size / 2.5 }}
            >
                {initials}
            </div>
        );
    }

    return (
        <OptimizedImage
            src={src}
            alt={name}
            width={size}
            height={size}
            className={`rounded-full ${className}`}
            quality={90}
        />
    );
}

/**
 * Logo component with optimized loading
 */
export function OptimizedLogo({
    variant = 'default',
    size = 'md'
}: {
    variant?: 'default' | 'white' | 'dark';
    size?: 'sm' | 'md' | 'lg';
}) {
    const sizes = {
        sm: { width: 120, height: 30 },
        md: { width: 180, height: 45 },
        lg: { width: 240, height: 60 }
    };

    const logos = {
        default: '/logo.png',
        white: '/logo-white.png',
        dark: '/logo-dark.png'
    };

    return (
        <OptimizedImage
            src={logos[variant]}
            alt="Lifecycle Logosu"
            width={sizes[size].width}
            height={sizes[size].height}
            priority={true}
            quality={100}
        />
    );
}
