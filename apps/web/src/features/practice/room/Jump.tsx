/**
 * From the interviewer to the notes and back, for the keyboard. Between the two is the code editor,
 * where Tab indents, so walking there means leaving the editor first, for every answer. Seen only
 * while it has the focus, like the link to the main content.
 */
import type { ReactNode, RefObject } from 'react';

export function Jump({
  to,
  children,
}: {
  /** Goes to the first field in it, or to the part itself. */
  readonly to: RefObject<HTMLElement | null>;
  readonly children: ReactNode;
}) {
  return (
    <button
      type="button"
      className="sr-only self-start rounded-control bg-pen px-3 py-2 text-sm font-semibold text-on-pen focus:not-sr-only"
      onClick={() => {
        (to.current?.querySelector('textarea') ?? to.current)?.focus();
      }}
    >
      {children}
    </button>
  );
}
