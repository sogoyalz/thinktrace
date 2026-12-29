/** One example session, replayed (/demos/:demoId). */
import { useMemo } from 'react';
import { useParams } from 'react-router';
import { Band } from '../../components/ui/Band.tsx';
import { usePageTitle } from '../../stores/pageTitle.ts';
import { Button } from '../../components/ui/Button.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { demoReplay } from '../../features/replay/replay.ts';
import { ReplayView } from '../../features/replay/ReplayView.tsx';
import { useReplay } from '../../features/replay/useReplay.ts';
import { type Demo, useDemo } from '../../features/review/api.ts';
import { demoFindings } from '../../features/review/demoLabels.ts';
import { formatClock } from '../../lib/format.ts';

const SPEAKERS = { interviewer: 'Interviewer', candidate: 'Candidate' } as const;

function DemoReplay({ demo }: { readonly demo: Demo }) {
  usePageTitle(demo.title);
  const replay = useMemo(() => demoReplay(demo.events, demo.duration_ms), [demo]);
  const { view, jump } = useReplay(replay);
  const findings = demoFindings(demo.feedback, replay.moments);
  return (
    <div className="flex flex-col gap-10">
      <Band>
        <TextLink to="/demos" className="self-start text-sm">
          Replay library
        </TextLink>
        <h1 className="text-4xl">{demo.title}</h1>
        <p className="max-w-prose">
          A made-up interview, written to show a way of explaining. The test results are real.
        </p>
        <div className="flex flex-wrap items-center gap-4">
          {demo.problem_id !== null && (
            <ButtonLink to={`/practice/${demo.problem_id}/setup`}>Try this problem</ButtonLink>
          )}
          {demo.group_id !== null && (
            <TextLink to={`/learn/interviews/${demo.group_id}`}>Listen to it as a lesson</TextLink>
          )}
        </div>
      </Band>
      <ReplayView
        {...view}
        speakers={SPEAKERS}
        noWords="Nothing has been said yet."
        codeNote={
          <p className="text-sm text-graphite">
            This is the finished code, not what was typed along the way.
          </p>
        }
      />
      <section aria-labelledby="shows-heading" className="flex flex-col gap-4">
        <div className="flex max-w-prose flex-col gap-2">
          <h2 id="shows-heading" className="text-2xl">
            What this example shows
          </h2>
          <p>Where you can see each part of explaining a solution.</p>
        </div>
        <dl className="flex flex-col divide-y divide-rule border-y border-rule">
          {findings.map(({ criterion, observed, atMs }) => (
            <div
              key={criterion}
              className="grid gap-x-4 gap-y-1 py-3 sm:grid-cols-[10rem_minmax(0,1fr)] sm:items-center"
            >
              <dt className="font-semibold">{criterion}</dt>
              <dd className="flex flex-wrap gap-2">
                {observed ? (
                  atMs.map((at) => (
                    <Button
                      key={at}
                      variant="secondary"
                      size="sm"
                      onClick={(event) => {
                        jump(at, event.currentTarget);
                      }}
                    >
                      <span className="sr-only">Show {criterion.toLowerCase()} at</span>{' '}
                      {formatClock(at)}
                    </Button>
                  ))
                ) : (
                  <span className="text-graphite">Not shown in this example.</span>
                )}
              </dd>
            </div>
          ))}
        </dl>
      </section>
    </div>
  );
}

export function DemoPage() {
  const { demoId = '' } = useParams();
  const demo = useDemo(demoId);
  if (demo.isPending) return <Skeleton label="Loading the example" lines={8} />;
  if (demo.isError) {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-3xl">Example session</h1>
        <ErrorState
          title="This example could not be loaded"
          error={demo.error}
          onRetry={() => {
            void demo.refetch();
          }}
        />
      </div>
    );
  }
  return <DemoReplay key={demo.data.id} demo={demo.data} />;
}
