/**
 * The frame for the information pages (About, Privacy, Terms, Accessibility). Their wording is
 * a draft until the owner reviews it (decision D8, Step 21), so each says so at the top, and
 * every fact only the owner can supply is marked with a visible "To do for the owner" note.
 */
import type { ReactNode } from 'react';
import { Icon } from '../../components/ui/Icon.tsx';

interface InfoPageProps {
  readonly title: string;
  /** Whether the page is legal text, which adds "not legal advice" to the draft notice. */
  readonly legal?: boolean;
  readonly children: ReactNode;
}

export function InfoPage({ title, legal = false, children }: InfoPageProps) {
  return (
    <article className="flex max-w-prose flex-col gap-6 [&_h2]:mt-4 [&_h2]:text-2xl [&_li]:ml-6 [&_li]:list-disc [&_ul]:flex [&_ul]:flex-col [&_ul]:gap-2">
      <h1 className="text-3xl">{title}</h1>
      <p className="flex items-start gap-2 rounded-panel border border-warn bg-warn-soft p-4">
        <Icon name="info" className="mt-0.5 shrink-0 text-warn" />
        <span>
          <strong>Draft.</strong> The owner of ThinkTrace has not reviewed this page yet
          {legal ? ', and it is not legal advice' : ''}. It will change before ThinkTrace opens to
          everyone.
        </span>
      </p>
      {children}
    </article>
  );
}

/** Something only the owner can write: shown on the page until it is replaced. */
export function OwnerTodo({ children }: { readonly children: ReactNode }) {
  return (
    <p className="rounded-control border-2 border-dashed border-edge p-3 text-graphite">
      <strong className="text-ink">To do for the owner:</strong> {children}
    </p>
  );
}
