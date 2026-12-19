/**
 * Placeholder lines while something loads. The shapes are hidden from screen readers; the
 * label is announced once instead ("Loading problems").
 */
import { cx } from '../../lib/cx.ts';

interface SkeletonProps {
  readonly label: string;
  readonly lines?: number;
  readonly className?: string;
}

const WIDTHS = ['w-11/12', 'w-4/5', 'w-2/3', 'w-5/6', 'w-3/5'];

export function Skeleton({ label, lines = 3, className }: SkeletonProps) {
  return (
    <div data-skeleton role="status" className={cx('flex flex-col gap-3', className)}>
      <span className="sr-only">{label}</span>
      {Array.from({ length: lines }, (_, index) => (
        <span
          key={index}
          aria-hidden="true"
          className={cx(
            'block h-4 rounded-control bg-sunken motion-safe:animate-[tt-shimmer_1.2s_ease-in-out_infinite_alternate]',
            WIDTHS[index % WIDTHS.length],
          )}
        />
      ))}
    </div>
  );
}
