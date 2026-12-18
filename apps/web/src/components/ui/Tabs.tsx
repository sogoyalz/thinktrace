/**
 * Tabs (WAI-ARIA tabs pattern, automatic activation): Tab moves into the tab list and out to
 * the panel; Left/Right arrows move between tabs and wrap; Home and End jump to the ends.
 */
import { type KeyboardEvent, type ReactNode, useId, useRef, useState } from 'react';
import { cx } from '../../lib/cx.ts';

export interface TabItem {
  readonly id: string;
  readonly label: string;
  readonly content: ReactNode;
}

interface TabsProps {
  /** Names the tab list for screen readers, e.g. "Problem details". */
  readonly label: string;
  readonly items: readonly TabItem[];
  readonly selectedId?: string;
  readonly defaultSelectedId?: string;
  readonly onSelect?: (id: string) => void;
}

export function Tabs({ label, items, selectedId, defaultSelectedId, onSelect }: TabsProps) {
  const base = useId();
  const [ownSelected, setOwnSelected] = useState(defaultSelectedId ?? items[0]?.id ?? '');
  const current = selectedId ?? ownSelected;
  const tabRefs = useRef(new Map<string, HTMLButtonElement>());

  function select(id: string, focus: boolean) {
    if (selectedId === undefined) setOwnSelected(id);
    onSelect?.(id);
    if (focus) tabRefs.current.get(id)?.focus();
  }

  function onKeyDown(event: KeyboardEvent<HTMLButtonElement>) {
    const index = items.findIndex((item) => item.id === current);
    let next: number | null = null;
    if (event.key === 'ArrowRight') next = (index + 1) % items.length;
    else if (event.key === 'ArrowLeft') next = (index - 1 + items.length) % items.length;
    else if (event.key === 'Home') next = 0;
    else if (event.key === 'End') next = items.length - 1;
    const target = next === null ? undefined : items[next];
    if (target === undefined) return;
    event.preventDefault();
    select(target.id, true);
  }

  return (
    <div className="flex flex-col gap-4">
      <div
        role="tablist"
        aria-label={label}
        className="flex gap-1 overflow-x-auto overflow-y-hidden border-b border-rule"
      >
        {items.map((item) => {
          const selected = item.id === current;
          return (
            <button
              key={item.id}
              ref={(node) => {
                if (node) tabRefs.current.set(item.id, node);
                else tabRefs.current.delete(item.id);
              }}
              type="button"
              role="tab"
              id={`${base}-tab-${item.id}`}
              aria-selected={selected}
              aria-controls={`${base}-panel-${item.id}`}
              tabIndex={selected ? 0 : -1}
              onClick={() => {
                select(item.id, false);
              }}
              onKeyDown={onKeyDown}
              className={cx(
                '-mb-px min-h-11 border-b-3 px-3 font-semibold whitespace-nowrap',
                selected
                  ? 'border-pen text-ink'
                  : 'border-transparent text-graphite hover:text-ink',
              )}
            >
              {item.label}
            </button>
          );
        })}
      </div>
      {items.map((item) => (
        <div
          key={item.id}
          role="tabpanel"
          id={`${base}-panel-${item.id}`}
          aria-labelledby={`${base}-tab-${item.id}`}
          tabIndex={0}
          hidden={item.id !== current}
        >
          {item.content}
        </div>
      ))}
    </div>
  );
}
