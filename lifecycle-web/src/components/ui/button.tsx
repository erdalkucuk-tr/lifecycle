import { ButtonHTMLAttributes, ReactNode } from 'react';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  children: ReactNode;
  variant?: 'default' | 'primary' | 'success' | 'error' | 'warning' | 'ghost' | 'outline' | 'destructive' | 'secondary';
  size?: 'sm' | 'md' | 'lg';
}

export function Button({ 
  children, 
  variant = 'default', 
  size = 'md',
  className = '', 
  disabled,
  ...props 
}: ButtonProps) {
  const variants = {
    default: 'bg-binance-gray text-white hover:bg-binance-gray/80',
    primary: 'bg-binance-yellow text-black hover:bg-binance-yellow/80',
    success: 'bg-trade-green text-white hover:bg-trade-green/80',
    error: 'bg-red-500 text-white hover:bg-red-500/80',
    warning: 'bg-yellow-500 text-black hover:bg-yellow-500/80',
    ghost: 'bg-transparent text-gray-300 hover:bg-white/5',
    outline: 'bg-transparent border border-binance-gray text-white hover:bg-binance-gray/50',
    destructive: 'bg-red-500 text-white hover:bg-red-500/80',
    secondary: 'bg-gray-500 text-white hover:bg-gray-500/80',
  };

  const sizes = {
    sm: 'px-3 py-1.5 text-sm',
    md: 'px-4 py-2 text-base',
    lg: 'px-6 py-3 text-lg',
  };

  return (
    <button
      className={`inline-flex items-center justify-center rounded-lg font-medium transition-all disabled:opacity-50 disabled:cursor-not-allowed ${variants[variant]} ${sizes[size]} ${className}`}
      disabled={disabled}
      {...props}
    >
      {children}
    </button>
  );
}

