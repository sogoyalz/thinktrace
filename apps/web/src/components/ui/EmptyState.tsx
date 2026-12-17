import type { ReactNode } from 'react';

interface EmptyStateProps {
  readonly title: string;
  /** What to do next, in a sentence. */
  readonly children?: ReactNode;
  /** The next step, usually a ButtonLink or Button. */
  readonly action?: ReactNode;
  readonly headingLevel?: 2 | 3;
}

/** Nothing here yet: say so plainly and offer the next step. */
export function EmptyState({ title, children, action, headingLevel = 2 }: EmptyStateProps) {
  const Heading = headingLevel === 2 ? 'h2' : 'h3';
  return (
    <div className="flex flex-col items-start gap-3 rounded-panel border border-dashed border-edge p-6">
      <svg
        width="64"
        height="24"
        viewBox="0 0 64 24"
        aria-hidden="true"
        focusable="false"
        className="text-pen"
      >
        <path
          d="M2 18c8 0 8-12 16-12s8 12 16 12 8-12 16-12 8 6 12 6"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.2"
          strokeLinecap="round"
        />
      </svg>
      <Heading className="text-xl">{title}</Heading>
      {children && <div className="max-w-prose text-graphite">{children}</div>}
      {action}
    </div>
  );
}
