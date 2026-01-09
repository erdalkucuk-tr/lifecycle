import { HTMLAttributes, ReactNode } from 'react';

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  children: ReactNode;
  variant?: 'default' | 'success' | 'error' | 'warning' | 'info' | 'secondary' | 'destructive' | 'outline';
}

export function Badge({ children, variant = 'default', className = '', ...props }: BadgeProps) {
  const variants = {
    default: 'bg-binance-gray text-gray-300',
    success: 'bg-trade-green/20 text-trade-green',
    error: 'bg-red-500/20 text-red-500',
    warning: 'bg-yellow-500/20 text-yellow-500',
    info: 'bg-blue-500/20 text-blue-500',
    secondary: 'bg-gray-500/20 text-gray-300',
    destructive: 'bg-red-500/20 text-red-500',
    outline: 'bg-transparent border border-binance-gray text-gray-300',
  };

  return (
    <span className={`inline-flex items-center px-2 py-1 rounded-md text-xs font-medium ${variants[variant]} ${className}`} {...props}>
      {children}
    </span>
  );
}

