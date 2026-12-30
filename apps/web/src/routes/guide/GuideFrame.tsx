/** One part of the guide: the text, where its facts come from, and the way to the next part. */
import type { ReactNode } from 'react';
import { ExternalLink, TextLink } from '../../components/ui/Link.tsx';
import { GUIDE_PARTS, type GuidePartId } from '../../features/guide/parts.ts';
import { PlanLink } from '../../features/plan/PlanLink.tsx';
import { InfoPage } from '../info/InfoPage.tsx';
import { SOURCES, type SourceId } from './sources.ts';

interface GuideFrameProps {
  readonly part: GuidePartId;
  readonly sources: readonly SourceId[];
  readonly children: ReactNode;
}

export function GuideFrame({ part, sources, children }: GuideFrameProps) {
  const at = GUIDE_PARTS.findIndex(({ id }) => id === part);
  const [here, next] = [GUIDE_PARTS[at], GUIDE_PARTS[at + 1]];
  return (
    <InfoPage
      title={here?.title ?? ''}
      intro={here?.about ?? ''}
      parent={{ to: '/guide', label: 'Internship and interview guide' }}
    >
      {children}
      <h2>Sources</h2>
      <ul className="text-sm">
        {sources.map((id) => (
          <li key={id}>
            {SOURCES[id].by}:{' '}
            <ExternalLink href={SOURCES[id].href} newTab>
              {SOURCES[id].title}
            </ExternalLink>
          </li>
        ))}
      </ul>
      <p className="border-t border-rule pt-5">
        {next ? (
          <>
            Next: <TextLink to={`/guide/${next.id}`}>{next.title}</TextLink>
          </>
        ) : (
          <>
            That was the last part. <PlanLink>Make your own plan</PlanLink>, or go back to{' '}
            <TextLink to="/guide">the whole guide</TextLink>.
          </>
        )}
      </p>
    </InfoPage>
  );
}

/** Something to copy or compare with, set apart from the text around it. */
export function Example({
  title,
  children,
}: {
  readonly title: string;
  readonly children: ReactNode;
}) {
  return (
    <div className="flex flex-col gap-2 rounded-panel border border-rule bg-rail p-4">
      <h3 className="text-base">{title}</h3>
      {children}
    </div>
  );
}
