/** Questions that open to show their answer. Built on <details>, so the browser's search finds both. */
import type { ReactNode } from 'react';
import { Icon } from '../../components/ui/Icon.tsx';

export function Questions({ children }: { readonly children: ReactNode }) {
  return <div className="divide-y divide-rule border-y border-rule">{children}</div>;
}

interface QuestionProps {
  readonly ask: string;
  readonly children: ReactNode;
}

export function Question({ ask, children }: QuestionProps) {
  return (
    <details className="tt-unfold group">
      <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-4 py-3 font-semibold hover:text-pen [&::-webkit-details-marker]:hidden">
        {ask}
        <Icon
          name="chevron-down"
          size={18}
          className="shrink-0 text-graphite transition-transform duration-200 ease-pen group-open:rotate-180"
        />
      </summary>
      <div className="flex max-w-prose flex-col gap-3 pb-5 text-graphite">{children}</div>
    </details>
  );
}
