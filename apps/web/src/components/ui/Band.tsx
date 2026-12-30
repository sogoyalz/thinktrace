/** The top of a page: its title and what goes with it, over a line. */
import type { ReactNode } from 'react';

export function Band({ children }: { readonly children: ReactNode }) {
  return (
    <div className="border-b border-rule pb-6">
      <div className="flex max-w-prose min-w-0 flex-col items-start gap-2.5">{children}</div>
    </div>
  );
}
