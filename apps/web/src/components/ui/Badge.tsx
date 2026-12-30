import type { ReactNode } from 'react';
import { cx } from '../../lib/cx.ts';

export type BadgeTone = 'neutral' | 'info' | 'success' | 'warning' | 'danger' | 'mark';

const TONES: Record<BadgeTone, string> = {
  neutral: 'bg-sunken text-ink',
  info: 'bg-pen-soft text-pen',
  success: 'bg-ok-soft text-ok',
  warning: 'bg-warn-soft text-warn',
  danger: 'bg-bad-soft text-bad',
  mark: 'bg-mark text-on-mark',
};

/** A short status word ("Solved", "Easy"). The text itself carries the meaning, not the colour. */
export function Badge({
  tone = 'neutral',
  children,
}: {
  readonly tone?: BadgeTone;
  readonly children: ReactNode;
}) {
  return (
    <span
      className={cx(
        'inline-flex items-center rounded-[0.25rem] px-2 py-0.5 text-sm font-medium',
        TONES[tone],
      )}
    >
      {children}
    </span>
  );
}
