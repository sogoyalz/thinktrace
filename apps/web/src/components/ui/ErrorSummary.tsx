/**
 * The list of problems at the top of a form. When a submit fails it takes keyboard focus, so
 * screen-reader users hear what went wrong, and each problem links to its field.
 */
import { type ReactNode, useEffect, useId, useRef } from 'react';
import type { Problem } from '../../lib/forms.ts';
import { Icon } from './Icon.tsx';

interface ErrorSummaryProps {
  readonly title?: string;
  /** A message about the whole form, e.g. the API's answer. */
  readonly message?: string | undefined;
  readonly problems?: readonly Problem[];
  /** Change this number to move focus to the summary again. 0 leaves focus alone. */
  readonly focusKey: number;
  readonly children?: ReactNode;
}

export function ErrorSummary({
  title = 'There is a problem',
  message,
  problems = [],
  focusKey,
  children,
}: ErrorSummaryProps) {
  const ref = useRef<HTMLDivElement>(null);
  const headingId = useId();

  useEffect(() => {
    if (focusKey > 0) ref.current?.focus();
  }, [focusKey]);

  return (
    <div
      ref={ref}
      tabIndex={-1}
      aria-labelledby={headingId}
      className="flex flex-col gap-2 rounded-panel border-2 border-bad bg-bad-soft p-4 text-ink"
    >
      <h2 id={headingId} className="flex items-center gap-2 text-lg">
        <Icon name="alert" className="shrink-0 text-bad" />
        {title}
      </h2>
      {message !== undefined && <p>{message}</p>}
      {problems.length > 0 && (
        <ul className="flex list-disc flex-col gap-1 pl-6">
          {problems.map((problem) => (
            <li key={problem.fieldId}>
              <a
                href={`#${problem.fieldId}`}
                className="font-semibold text-bad underline underline-offset-2"
                onClick={(event) => {
                  event.preventDefault();
                  document.getElementById(problem.fieldId)?.focus();
                }}
              >
                {problem.message}
              </a>
            </li>
          ))}
        </ul>
      )}
      {children}
    </div>
  );
}
