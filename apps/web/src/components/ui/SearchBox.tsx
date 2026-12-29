/**
 * A search form (role "search"). Enter searches; Escape or the clear button empties the box
 * and searches again for everything.
 */
import { type SubmitEvent, useId, useRef } from 'react';
import { cx } from '../../lib/cx.ts';
import { Icon } from './Icon.tsx';
import { CONTROL, LABEL } from './styles.ts';

interface SearchBoxProps {
  readonly label: string;
  readonly value: string;
  readonly onChange: (value: string) => void;
  readonly onSearch: (value: string) => void;
  /** What can be searched for. Under the label and not in the box, where phones cut it off. */
  readonly hint?: string;
  readonly labelHidden?: boolean;
  readonly className?: string;
}

const MAX_LENGTH = 200; // the API's limit for q

export function SearchBox({
  label,
  value,
  onChange,
  onSearch,
  hint,
  labelHidden = false,
  className,
}: SearchBoxProps) {
  const id = useId();
  const input = useRef<HTMLInputElement>(null);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    onSearch(value.trim());
  }

  function clear() {
    onChange('');
    onSearch('');
    input.current?.focus();
  }

  return (
    <form role="search" onSubmit={submit} className={cx('flex w-full flex-col gap-1.5', className)}>
      <label htmlFor={id} className={labelHidden ? 'sr-only' : LABEL}>
        {label}
      </label>
      {hint !== undefined && (
        <p id={`${id}-hint`} className="-mt-1 text-sm text-graphite">
          {hint}
        </p>
      )}
      <div className="flex gap-2">
        <div className="relative min-w-0 flex-1">
          <Icon
            name="search"
            className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-graphite"
          />
          <input
            ref={input}
            id={id}
            type="search"
            value={value}
            maxLength={MAX_LENGTH}
            aria-describedby={hint === undefined ? undefined : `${id}-hint`}
            onChange={(event) => {
              onChange(event.target.value);
            }}
            onKeyDown={(event) => {
              if (event.key === 'Escape' && value !== '') {
                event.preventDefault();
                clear();
              }
            }}
            className={cx(CONTROL, 'min-h-11 pr-11 pl-10 [&::-webkit-search-cancel-button]:hidden')}
          />
          {value !== '' && (
            <button
              type="button"
              onClick={clear}
              className="absolute top-1/2 right-1 inline-flex size-9 -translate-y-1/2 items-center justify-center rounded-control text-graphite hover:bg-sunken hover:text-ink"
            >
              <Icon name="close" size={18} />
              <span className="sr-only">Clear search</span>
            </button>
          )}
        </div>
        <button
          type="submit"
          className="inline-flex min-h-11 items-center rounded-control border border-transparent bg-act px-4 font-semibold text-on-act hover:bg-act-strong"
        >
          Search
        </button>
      </div>
    </form>
  );
}
