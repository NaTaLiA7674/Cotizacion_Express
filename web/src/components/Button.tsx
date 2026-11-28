import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { t } from '../i18n/es';

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'danger' | 'ghost';
  loading?: boolean;
  children: ReactNode;
}

export const Button = forwardRef<HTMLButtonElement, Props>(function Button(
  { variant = 'primary', loading = false, disabled, children, className = '', ...rest },
  ref
) {
  return (
    <button
      ref={ref}
      className={`btn btn-${variant} ${className}`}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...rest}
    >
      {loading ? t('common.loading') : children}
    </button>
  );
});
