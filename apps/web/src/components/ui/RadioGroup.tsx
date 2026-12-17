/** Native radio buttons in a fieldset: arrow keys move between options, as browsers do natively. */
import { useId } from 'react';
import { Icon } from './Icon.tsx';
import { ERROR_TEXT, HINT } from './styles.ts';

export interface RadioOption<V extends string> {
  readonly value: V;
  readonly label: string;
  readonly hint?: string | undefined;
}

interface RadioGroupProps<V extends string> {
  readonly legend: string;
  readonly options: readonly RadioOption<V>[];
  readonly value: V | null;
  readonly onChange: (value: V) => void;
  /** Used for the radios' ids; the first radio's id is `${name}-${first value}`. */
  readonly name?: string;
  readonly hint?: string | undefined;
  readonly error?: string | undefined;
  readonly disabled?: boolean;
}

export function RadioGroup<V extends string>({
  legend,
  options,
  value,
  onChange,
  name,
  hint,
  error,
  disabled = false,
}: RadioGroupProps<V>) {
  const auto = useId();
  const groupName = name ?? auto;
  const describedBy = [hint ? `${groupName}-hint` : null, error ? `${groupName}-error` : null]
    .filter(Boolean)
    .join(' ');
  return (
    <fieldset
      className="flex flex-col gap-2"
      aria-describedby={describedBy || undefined}
      disabled={disabled}
    >
      <legend className="mb-1 font-semibold text-ink">{legend}</legend>
      {hint && (
        <p id={`${groupName}-hint`} className={HINT}>
          {hint}
        </p>
      )}
      {options.map((option) => {
        const optionId = `${groupName}-${option.value}`;
        return (
          <div key={option.value} className="flex items-start gap-3">
            <input
              id={optionId}
              type="radio"
              name={groupName}
              value={option.value}
              checked={value === option.value}
              onChange={() => {
                onChange(option.value);
              }}
              aria-describedby={option.hint ? `${optionId}-hint` : undefined}
              className="mt-1 size-5 shrink-0 accent-pen"
            />
            <div className="flex flex-col">
              <label htmlFor={optionId} className="text-ink">
                {option.label}
              </label>
              {option.hint && (
                <p id={`${optionId}-hint`} className={HINT}>
                  {option.hint}
                </p>
              )}
            </div>
          </div>
        );
      })}
      {error && (
        <p id={`${groupName}-error`} className={ERROR_TEXT}>
          <Icon name="alert" size={18} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </p>
      )}
    </fieldset>
  );
}
