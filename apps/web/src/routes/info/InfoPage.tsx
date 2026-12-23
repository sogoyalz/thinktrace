/** The frame for the information pages: About, Privacy, Terms and Accessibility. */
import type { ReactNode } from 'react';
import { Band } from '../../components/ui/Band.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { ExternalLink } from '../../components/ui/Link.tsx';
import { LEGAL_DATE, SITE, missingFacts } from '../../lib/siteFacts.ts';

interface InfoPageProps {
  readonly title: string;
  /** Legal text: shows its date, and says so while the site is not open yet. */
  readonly legal?: boolean;
  readonly children: ReactNode;
}

export function InfoPage({ title, legal = false, children }: InfoPageProps) {
  const missing = missingFacts(SITE);
  return (
    <article className="flex max-w-prose flex-col gap-6 [&_h2]:mt-4 [&_h2]:text-2xl [&_li]:ml-6 [&_li]:list-disc [&_ul]:flex [&_ul]:flex-col [&_ul]:gap-2">
      <Band>
        <h1 className="text-4xl">{title}</h1>
        {legal && <p className="text-graphite">Last changed on {LEGAL_DATE}.</p>}
      </Band>
      {legal && missing.length > 0 && (
        <p className="flex items-start gap-2 rounded-panel border border-warn bg-warn-soft p-4">
          <Icon name="info" className="mt-0.5 shrink-0 text-warn" />
          <span>
            <strong>ThinkTrace is not open to the public yet.</strong> Before it opens, this page
            will also name {new Intl.ListFormat('en-GB').format(missing)}.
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
      For {about}, write to{' '}
      <ExternalLink href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</ExternalLink>.
    </p>
  );
}
