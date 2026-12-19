/** A table of facts. On a narrow screen it scrolls sideways inside its own box. */
import type { ReactNode } from 'react';
import { cx } from '../../lib/cx.ts';

interface TableProps {
  /** Says what the table holds. Shown above it unless hidden. */
  readonly caption: string;
  readonly captionHidden?: boolean;
  readonly columns: readonly { readonly label: string; readonly number?: boolean }[];
  /** The first cell of a row names the row. */
  readonly rows: readonly { readonly key: string; readonly cells: readonly ReactNode[] }[];
}

export function Table({ caption, captionHidden = false, columns, rows }: TableProps) {
  return (
    <div
      role="region"
      aria-label={caption}
      // The keyboard must be able to scroll a table that is wider than the screen.
      // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
      tabIndex={0}
      className="relative overflow-x-auto rounded-panel border border-rule bg-surface"
    >
      <table className="w-full border-collapse text-left">
        <caption className={captionHidden ? 'sr-only' : 'px-4 pt-3 pb-1 text-left font-semibold'}>
          {caption}
        </caption>
        <thead>
          <tr className="border-b border-rule">
            {columns.map((column) => (
              <th
                key={column.label}
                scope="col"
                className={cx(
                  'px-4 py-2 text-sm font-semibold text-graphite',
                  column.number && 'text-right',
                )}
              >
                {column.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key} className="border-b border-rule last:border-b-0">
              {row.cells.map((cell, at) => {
                const style = cx(
                  'px-4 py-2 align-top',
                  columns[at]?.number && 'text-right tabular-nums',
                );
                return at === 0 ? (
                  <th key={columns[at]?.label} scope="row" className={cx(style, 'font-semibold')}>
                    {cell}
                  </th>
                ) : (
                  <td key={columns[at]?.label} className={style}>
                    {cell}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
