import React from 'react';
import { Loader2 } from 'lucide-react';
import { cn } from '@/utils/cn';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
  icon?: React.ReactNode;
  children: React.ReactNode;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ 
    variant = 'primary', 
    size = 'md', 
    loading = false,
    icon,
    children,
    className,
    disabled,
    ...props 
  }, ref) => {
    const baseClasses = `
      inline-flex items-center justify-center gap-2
      font-medium transition-all duration-200
      rounded-md focus:outline-none focus:ring-2
      focus:ring-offset-2 focus:ring-offset-bg-primary
      disabled:opacity-50 disabled:cursor-not-allowed
    `;
    
    const variants = {
      primary: 'bg-accent-primary text-white hover:bg-blue-600 focus:ring-accent-primary',
      secondary: 'bg-bg-secondary text-text-primary hover:bg-bg-tertiary border border-border-primary focus:ring-border-secondary',
      ghost: 'text-text-secondary hover:text-text-primary hover:bg-bg-secondary focus:ring-border-primary',
      danger: 'bg-accent-danger text-white hover:bg-red-600 focus:ring-accent-danger'
    };
    
    const sizes = {
      sm: 'px-3 py-1.5 text-sm',
      md: 'px-4 py-2 text-base',
      lg: 'px-6 py-3 text-lg'
    };
    
    return (
      <button
        ref={ref}
        className={cn(
          baseClasses,
          variants[variant],
          sizes[size],
          className
        )}
        disabled={disabled || loading}
        {...props}
      >
        {loading ? (
          <Loader2 className="w-4 h-4 animate-spin" />
        ) : icon}
        {children}
      </button>
    );
  }
);

Button.displayName = 'Button';