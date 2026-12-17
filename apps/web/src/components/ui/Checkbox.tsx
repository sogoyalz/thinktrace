import { type ComponentPropsWithRef, type ReactNode, useId } from 'react';
import { Icon } from './Icon.tsx';
import { ERROR_TEXT, HINT } from './styles.ts';

interface CheckboxProps extends Omit<ComponentPropsWithRef<'input'>, 'type' | 'children'> {
  readonly label: string;
  /** Extra detail under the label; may hold links (e.g. to the terms being agreed to). */
  readonly hint?: ReactNode;
  readonly error?: string | undefined;
}

export function Checkbox({ label, hint, error, id, ...rest }: CheckboxProps) {
  const auto = useId();
  const inputId = id ?? auto;
  const hasHint = hint !== undefined && hint !== null && hint !== false;
  const describedBy = [hasHint ? `${inputId}-hint` : null, error ? `${inputId}-error` : null]
    .filter(Boolean)
    .join(' ');
  return (
    <div className="flex items-start gap-3">
      <input
        id={inputId}
        type="checkbox"
        aria-describedby={describedBy || undefined}
        aria-invalid={error ? true : undefined}
        className="mt-1 size-5 shrink-0 accent-pen"
        {...rest}
      />
      <div className="flex flex-col gap-0.5">
        <label htmlFor={inputId} className="font-semibold text-ink">
          {label}
        </label>
        {hasHint && (
          <p id={`${inputId}-hint`} className={HINT}>
            {hint}
          </p>
        )}
        {error && (
          <p id={`${inputId}-error`} className={ERROR_TEXT}>
            <Icon name="alert" size={18} className="mt-0.5 shrink-0" />
            <span>{error}</span>
          </p>
        )}
      </div>
    </div>
  );
}
