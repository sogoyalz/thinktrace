import type { ComponentPropsWithRef } from 'react';
import { Spinner } from './Icon.tsx';
import { type ButtonSize, type ButtonVariant, buttonClasses } from './styles.ts';

interface ButtonProps extends ComponentPropsWithRef<'button'> {
  readonly variant?: ButtonVariant;
  readonly size?: ButtonSize;
  /**
   * Shows a spinner, blocks clicks and tells screen readers the action is under way. The button
   * keeps the focus: one that is really disabled drops it, and whoever pressed it with the
   * keyboard no longer sees where they are.
   */
  readonly loading?: boolean;
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled,
  type = 'button',
  className,
  children,
  onClick,
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled}
      aria-disabled={loading || undefined}
      aria-busy={loading || undefined}
      className={buttonClasses(variant, size, className)}
      onClick={(event) => {
        // Also stops a form from being sent twice: Enter in a field presses this button.
        if (loading) event.preventDefault();
        else onClick?.(event);
      }}
      {...rest}
    >
      {loading && <Spinner />}
      {children}
    </button>
  );
}
