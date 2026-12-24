/**
 * Labelled form controls. Every control has a visible label (or an sr-only one when the
 * context makes it obvious), an optional hint and an error message, all linked through
 * aria-describedby, and aria-invalid when there is an error.
 */
import { type ComponentPropsWithRef, type ReactNode, useId, useState } from 'react';
import { cx } from '../../lib/cx.ts';
import { Icon } from './Icon.tsx';
import { CONTROL, ERROR_TEXT, HINT, LABEL, buttonClasses } from './styles.ts';

interface FieldParts {
  readonly label: string;
  readonly hint?: string | undefined;
  readonly error?: string | undefined;
  /** Hide the label visually (it is still read out). Use only when the purpose is obvious. */
  readonly labelHidden?: boolean | undefined;
  /** Mark the field "(optional)"; required fields are the default in forms. */
  readonly optional?: boolean | undefined;
}

function useFieldIds(id: string | undefined, hint: string | undefined, error: string | undefined) {
  const auto = useId();
  const controlId = id ?? auto;
  const hintId = `${controlId}-hint`;
  const errorId = `${controlId}-error`;
  const describedBy =
    [hint ? hintId : null, error ? errorId : null].filter(Boolean).join(' ') || undefined;
  return { controlId, hintId, errorId, describedBy };
}

interface FieldFrameProps extends FieldParts {
  readonly controlId: string;
  readonly hintId: string;
  readonly errorId: string;
  readonly children: ReactNode;
  readonly className?: string | undefined;
}

function FieldFrame({
  label,
  hint,
  error,
  labelHidden,
  optional,
  controlId,
  hintId,
  errorId,
  children,
  className,
}: FieldFrameProps) {
  return (
    <div className={cx('flex flex-col gap-1.5', className)}>
      <label htmlFor={controlId} className={labelHidden ? 'sr-only' : LABEL}>
        {label}
        {optional && (
          <>
            {' '}
            <span className="font-normal text-graphite">(optional)</span>
          </>
        )}
      </label>
      {hint && (
        <p id={hintId} className={HINT}>
          {hint}
        </p>
      )}
      {children}
      {error && (
        <p id={errorId} className={ERROR_TEXT}>
          <Icon name="alert" size={18} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </p>
      )}
    </div>
  );
}

type InputProps = FieldParts & Omit<ComponentPropsWithRef<'input'>, 'children'>;

export function Input({
  label,
  hint,
  error,
  labelHidden,
  optional,
  id,
  className,
  ...rest
}: InputProps) {
  const ids = useFieldIds(id, hint, error);
  return (
    <FieldFrame {...{ label, hint, error, labelHidden, optional }} {...ids}>
      <input
        id={ids.controlId}
        aria-describedby={ids.describedBy}
        aria-invalid={error ? true : undefined}
        required={!optional}
        className={cx(CONTROL, 'min-h-11', className)}
        {...rest}
      />
    </FieldFrame>
  );
}

type PasswordInputProps = FieldParts & Omit<ComponentPropsWithRef<'input'>, 'children' | 'type'>;

/**
 * A password field with a Show/Hide button, so people can check what they typed (WCAG 3.3.8
 * accepts this instead of a second "confirm" field). The change is announced as well as shown.
 */
export function PasswordInput({
  label,
  hint,
  error,
  labelHidden,
  optional,
  id,
  className,
  ...rest
}: PasswordInputProps) {
  const ids = useFieldIds(id, hint, error);
  const [visible, setVisible] = useState(false);
  const [announcement, setAnnouncement] = useState('');
  return (
    <FieldFrame {...{ label, hint, error, labelHidden, optional }} {...ids}>
      <div className="flex items-stretch gap-2">
        <input
          id={ids.controlId}
          type={visible ? 'text' : 'password'}
          aria-describedby={ids.describedBy}
          aria-invalid={error ? true : undefined}
          required={!optional}
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          className={cx(CONTROL, 'min-h-11 min-w-0 flex-1', className)}
          {...rest}
        />
        <button
          type="button"
          aria-controls={ids.controlId}
          onClick={() => {
            const next = !visible;
            setVisible(next);
            setAnnouncement(next ? 'Your password is shown.' : 'Your password is hidden.');
          }}
          className={buttonClasses('secondary', 'md', 'w-20 shrink-0 px-2')}
        >
          {visible ? 'Hide' : 'Show'} <span className="sr-only">password</span>
        </button>
      </div>
      <span role="status" className="sr-only">
        {announcement}
      </span>
    </FieldFrame>
  );
}

type TextareaProps = FieldParts &
  Omit<ComponentPropsWithRef<'textarea'>, 'children'> & {
    /** Take the height that is left in a flex column, in place of `rows`. */
    readonly fill?: boolean;
  };

export function Textarea({
  label,
  hint,
  error,
  labelHidden,
  optional,
  id,
  className,
  rows = 4,
  fill = false,
  ...rest
}: TextareaProps) {
  const ids = useFieldIds(id, hint, error);
  return (
    <FieldFrame
      {...{ label, hint, error, labelHidden, optional }}
      {...ids}
      className={fill ? 'flex-1' : undefined}
    >
      <textarea
        id={ids.controlId}
        // Its own height would stop it from shrinking to fit: when it fills, it only grows.
        rows={fill ? 2 : rows}
        aria-describedby={ids.describedBy}
        aria-invalid={error ? true : undefined}
        required={!optional}
        className={cx(CONTROL, 'py-2 leading-relaxed', fill && 'min-h-28 flex-1', className)}
        {...rest}
      />
    </FieldFrame>
  );
}

export interface SelectOption {
  readonly value: string;
  readonly label: string;
}

type SelectProps = FieldParts &
  Omit<ComponentPropsWithRef<'select'>, 'children'> & { readonly options: readonly SelectOption[] };

export function Select({
  label,
  hint,
  error,
  labelHidden,
  optional,
  id,
  className,
  options,
  ...rest
}: SelectProps) {
  const ids = useFieldIds(id, hint, error);
  return (
    <FieldFrame {...{ label, hint, error, labelHidden, optional }} {...ids}>
      <select
        id={ids.controlId}
        aria-describedby={ids.describedBy}
        aria-invalid={error ? true : undefined}
        required={!optional}
        className={cx(CONTROL, 'min-h-11 pr-8', className)}
        {...rest}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </FieldFrame>
  );
}
