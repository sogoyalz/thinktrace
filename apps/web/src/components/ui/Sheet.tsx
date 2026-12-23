/**
 * A sheet: one row for each thing to work through, with its state at the end of the row. The whole
 * row opens it. The rows sit in a tray, so a page of sheets reads as one list for each subject.
 */
import type { ReactNode } from 'react';
import { cx } from '../../lib/cx.ts';
import { Icon } from './Icon.tsx';
import { RowLink } from './Link.tsx';

interface SheetProps {
  readonly label?: string;
  /** The order matters, as it does for chapters. */
  readonly ordered?: boolean;
  readonly className?: string;
  readonly children: ReactNode;
}

export function Sheet({ label, ordered = false, className, children }: SheetProps) {
  const List = ordered ? 'ol' : 'ul';
  return (
    <List aria-label={label} className={cx('flex flex-col gap-1.5', className)}>
      {children}
    </List>
  );
}

interface SheetRowProps {
  readonly to: string;
  readonly title: string;
  /** Makes the title a heading. */
  readonly level?: 2 | 3;
  /** A drawing or a number, before the title. */
  readonly start?: ReactNode;
  /** What it is about, under the title. */
  readonly about?: ReactNode;
  /** How it stands: a level, a length, how much is done. */
  readonly end?: ReactNode;
}

export function SheetRow({ to, title, level, start, about, end }: SheetRowProps) {
  const link = <RowLink to={to}>{title}</RowLink>;
  const Heading = level === 2 ? 'h2' : 'h3';
  return (
    <li className="group relative flex items-center gap-3 rounded-panel border border-rule bg-surface px-3 py-3 transition-colors hover:border-pen sm:gap-4 sm:px-4">
      {start}
      <div className="flex min-w-0 flex-1 flex-col gap-x-6 gap-y-2 sm:flex-row sm:items-center">
        <div className="flex min-w-0 flex-1 flex-col gap-0.5">
          {level === undefined ? link : <Heading className="text-base">{link}</Heading>}
          {about}
        </div>
        {end !== undefined && (
          <div className="flex shrink-0 flex-wrap items-center gap-x-4 gap-y-2 text-sm text-graphite tabular-nums sm:justify-end">
            {end}
          </div>
        )}
      </div>
      <Icon
        name="chevron-right"
        size={18}
        className="shrink-0 text-graphite transition-transform group-hover:translate-x-0.5"
      />
    </li>
  );
}
