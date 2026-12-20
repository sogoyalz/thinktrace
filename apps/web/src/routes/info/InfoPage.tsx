/** The frame for the information pages: About, Privacy, Terms and Accessibility. */
import type { ReactNode } from 'react';
import { Icon } from '../../components/ui/Icon.tsx';
import { LEGAL_DATE, SITE, isComplete } from '../../lib/siteFacts.ts';

interface InfoPageProps {
  readonly title: string;
  /** Legal text: shows its date, and says so while the site is not open yet. */
  readonly legal?: boolean;
  readonly children: ReactNode;
}

export function InfoPage({ title, legal = false, children }: InfoPageProps) {
  return (
    <article className="flex max-w-prose flex-col gap-6 [&_h2]:mt-4 [&_h2]:text-2xl [&_li]:ml-6 [&_li]:list-disc [&_ul]:flex [&_ul]:flex-col [&_ul]:gap-2">
      <h1 className="text-3xl">{title}</h1>
      {legal && <p className="text-graphite">Last changed on {LEGAL_DATE}.</p>}
      {legal && !isComplete(SITE) && (
        <p className="flex items-start gap-2 rounded-panel border border-warn bg-warn-soft p-4">
          <Icon name="info" className="mt-0.5 shrink-0 text-warn" />
          <span>
            <strong>ThinkTrace is not open to the public yet.</strong> Before it opens, this page
            will also name who runs it, how to reach them, the companies it uses, and the law that
            applies.
          </span>
        </p>
      )}
      {children}
    </article>
  );
}

/** How to reach whoever runs the site. */
export function Contact({ about }: { readonly about: string }) {
  if (SITE.contactEmail === null) {
    return <p>A contact address for {about} will be here before ThinkTrace opens to the public.</p>;
  }
  return (
    <p>
      For {about}, write to <a href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a>.
    </p>
  );
}
