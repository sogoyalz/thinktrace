/** Page links for long lists (the API pages at most 50 items). */
import { cx } from '../../lib/cx.ts';
import { Icon } from './Icon.tsx';
import { pageWindow } from './pageWindow.ts';

interface PaginationProps {
  readonly page: number;
  readonly pageSize: number;
  readonly total: number;
  readonly onPageChange: (page: number) => void;
  /** Names the navigation, e.g. "Problem pages". */
  readonly label?: string;
}

const ITEM =
  'inline-flex min-h-11 min-w-11 items-center justify-center rounded-control px-2 font-semibold';

export function Pagination({
  page,
  pageSize,
  total,
  onPageChange,
  label = 'Pages',
}: PaginationProps) {
  const pages = Math.max(1, Math.ceil(total / Math.max(1, pageSize)));
  if (pages <= 1) return null;
  return (
    <nav aria-label={label}>
      <ul className="flex flex-wrap items-center gap-1">
        <li>
          <button
            type="button"
            className={cx(
              ITEM,
              'gap-1 text-pen hover:bg-pen-soft disabled:text-graphite disabled:hover:bg-transparent',
            )}
            disabled={page <= 1}
            onClick={() => {
              onPageChange(page - 1);
            }}
          >
            <Icon name="chevron-left" size={18} />
            Previous <span className="sr-only">page</span>
          </button>
        </li>
        {pageWindow(page, pages).map((item, index) =>
          item === 'gap' ? (
            <li key={`gap-${String(index)}`} aria-hidden="true" className="px-1 text-graphite">
              …
            </li>
          ) : (
            <li key={item}>
              <button
                type="button"
                aria-current={item === page ? 'page' : undefined}
                className={cx(
                  ITEM,
                  item === page ? 'bg-pen text-on-pen' : 'text-ink hover:bg-pen-soft',
                )}
                onClick={() => {
                  onPageChange(item);
                }}
              >
                <span className="sr-only">Page</span> {item}
              </button>
            </li>
          ),
        )}
        <li>
          <button
            type="button"
            className={cx(
              ITEM,
              'gap-1 text-pen hover:bg-pen-soft disabled:text-graphite disabled:hover:bg-transparent',
            )}
            disabled={page >= pages}
            onClick={() => {
              onPageChange(page + 1);
            }}
          >
            Next <span className="sr-only">page</span>
            <Icon name="chevron-right" size={18} />
          </button>
        </li>
      </ul>
    </nav>
  );
}
