import { HTMLAttributes } from 'react';

interface ProgressProps extends HTMLAttributes<HTMLDivElement> {
  value?: number;
  max?: number;
}

export function Progress({ value = 0, max = 100, className = '', ...props }: ProgressProps) {
  const percentage = Math.min(Math.max((value / max) * 100, 0), 100);

  return (
    <div className={`w-full h-2 bg-binance-gray rounded-full overflow-hidden ${className}`} {...props}>
      <div
        className="h-full bg-binance-yellow transition-all duration-300"
        style={{ width: `${percentage}%` }}
      />
    </div>
  );
}

