/** The frame for pages to read: About, Privacy, Terms, Accessibility, the guide and the questions. */
import {
  Children,
  type ComponentPropsWithoutRef,
  type ReactNode,
  cloneElement,
  isValidElement,
} from 'react';
import { Band } from '../../components/ui/Band.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { ExternalLink, TextLink } from '../../components/ui/Link.tsx';
import { LEGAL_DATE, SITE, missingFacts } from '../../lib/siteFacts.ts';

interface InfoPageProps {
  readonly title: string;
  /** Legal text: shows its date, and says so while the site is not open yet. */
  readonly legal?: boolean;
  /** The page above this one. */
  readonly parent?: { readonly to: string; readonly label: string };
  /** What the page is for, under the title. */
  readonly intro?: string;
  readonly children: ReactNode;
}

/** With fewer headings than this, a reader sees the whole page without a list of them. */
const WORTH_A_LIST = 5;

/** Gives every heading an address of its own, and lists them. */
function withAddresses(children: ReactNode) {
  const headings: { readonly id: string; readonly title: string }[] = [];
  const content = Children.map(children, (child) => {
    if (!isValidElement<ComponentPropsWithoutRef<'h2'>>(child) || child.type !== 'h2') return child;
    const title = child.props.children;
    if (typeof title !== 'string') return child;
    const id = title
      .toLowerCase()
      .replaceAll(/[^a-z]+/g, '-')
      .replaceAll(/^-|-$/g, '');
    headings.push({ id, title });
    return cloneElement(child, { id });
  });
  return { headings, content };
}

export function InfoPage({ title, legal = false, parent, intro, children }: InfoPageProps) {
  const missing = missingFacts(SITE);
  const { headings, content } = withAddresses(children);
  return (
    <div className="flex flex-col gap-8">
      <Band>
        {parent && (
          <p className="text-sm font-semibold">
            <TextLink to={parent.to}>{parent.label}</TextLink>
          </p>
        )}
        <h1 className="text-4xl">{title}</h1>
        {intro !== undefined && <p className="text-lg text-graphite">{intro}</p>}
        {legal && <p className="text-graphite">Last changed on {LEGAL_DATE}.</p>}
      </Band>
      <div className="flex flex-col gap-x-16 gap-y-8 lg:flex-row-reverse lg:justify-end">
        {headings.length >= WORTH_A_LIST && (
          <nav aria-labelledby="contents-heading" className="lg:w-56 lg:shrink-0">
            <div className="flex flex-col gap-2 lg:sticky lg:top-10">
              <h2 id="contents-heading" className="text-sm">
                On this page
              </h2>
              <ul className="text-sm">
                {headings.map((heading) => (
                  <li key={heading.id}>
                    <a
                      href={`#${heading.id}`}
                      className="inline-flex min-h-8 items-center text-graphite no-underline hover:text-ink hover:underline"
                    >
                      {heading.title}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          </nav>
        )}
        <article className="flex max-w-prose min-w-0 flex-col gap-5 [&_h2]:mt-4 [&_h2]:text-2xl [&_li]:ml-6 [&_ol]:flex [&_ol]:flex-col [&_ol]:gap-2 [&_ol>li]:list-decimal [&_ul]:flex [&_ul]:flex-col [&_ul]:gap-2 [&_ul>li]:list-disc">
          {legal && missing.length > 0 && (
            <p className="flex items-start gap-2 rounded-panel border border-warn bg-warn-soft p-4">
              <Icon name="info" className="mt-0.5 shrink-0 text-warn" />
              <span>
                <strong>ThinkTrace is not open to the public yet.</strong> When it goes online, this
                page will also name {new Intl.ListFormat('en-GB').format(missing)}.
              </span>
            </p>
          )}
          {content}
        </article>
      </div>
    </div>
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
