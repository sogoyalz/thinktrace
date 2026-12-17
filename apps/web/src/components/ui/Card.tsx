import type { ReactNode } from 'react';
import { cx } from '../../lib/cx.ts';

interface CardProps {
  readonly title?: string;
  /** Heading level for the title, to fit the page outline. */
  readonly headingLevel?: 2 | 3 | 4;
  readonly as?: 'section' | 'article' | 'div';
  /** Something on the right of the title row, e.g. a badge or a link. */
  readonly aside?: ReactNode;
  readonly className?: string;
  readonly children?: ReactNode;
}

/** A bordered panel that groups related things. Use it for grouping, not decoration. */
export function Card({
  title,
  headingLevel = 2,
  as: Tag = 'section',
  aside,
  className,
  children,
}: CardProps) {
  const Heading = `h${String(headingLevel)}` as 'h2' | 'h3' | 'h4';
  return (
    <Tag
      className={cx(
        'flex flex-col gap-3 rounded-panel border border-rule bg-surface p-5',
        className,
      )}
    >
      {(title ?? aside) !== undefined && (
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          {title !== undefined && <Heading className="text-lg">{title}</Heading>}
          {aside}
        </div>
      )}
      {children}
    </Tag>
  );
}
