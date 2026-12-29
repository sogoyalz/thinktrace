/**
 * The review of one of the learner's sessions (/review/:sessionId): what was said, the feedback
 * with the next thing to do, and the session replayed. Every piece of evidence leads to its moment in the replay.
 */
import { useMemo } from 'react';
import { useParams } from 'react-router';
import { Band } from '../../components/ui/Band.tsx';
import { usePageTitle } from '../../stores/pageTitle.ts';
import { Card } from '../../components/ui/Card.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { useSiteFlags } from '../../features/auth/siteFlags.ts';
import { type SessionDetail, useProblem, useSessionDetail } from '../../features/practice/api.ts';
import { againPath, MODE_LABELS } from '../../features/practice/labels.ts';
import { type Recording, useSessionRecordings } from '../../features/recordings/api.ts';
import { ReplayView } from '../../features/replay/ReplayView.tsx';
import { sessionReplay } from '../../features/replay/sessionReplay.ts';
import { useReplay } from '../../features/replay/useReplay.ts';
import { useDemos, useReview, useSessionEvents } from '../../features/review/api.ts';
import { FindingsPanel } from '../../features/review/FindingsPanel.tsx';
import { useTranscripts, wordsOf } from '../../features/transcripts/api.ts';
import { TRANSCRIPT_HEADING } from '../../features/transcripts/heading.ts';
import { TranscriptPanel } from '../../features/transcripts/TranscriptPanel.tsx';
import type { SessionEvent } from '../../lib/contracts/sessionEvents.ts';
import { messageFor } from '../../lib/api/errors.ts';
import { formatMinutes, formatWhen } from '../../lib/format.ts';
import { useFirstAnswers } from '../../lib/useFirstAnswers.ts';

const SPEAKERS = { interviewer: 'Interviewer', candidate: 'You' } as const;

function Comparisons({ problemId }: { readonly problemId: string }) {
  const demos = useDemos(problemId).data?.items ?? [];
  if (demos.length === 0) return null;
  return (
    <section aria-labelledby="compare-heading" className="flex flex-col gap-3">
      <h2 id="compare-heading" className="text-2xl">
        Compare with an example
      </h2>
      <ul className="flex flex-col gap-1">
        {demos.map((demo) => (
          <li key={demo.id}>
            <TextLink to={`/demos/${demo.id}`}>{demo.title}</TextLink>
          </li>
        ))}
      </ul>
    </section>
  );
}

function TryAgain({ detail }: { readonly detail: SessionDetail }) {
  return (
    <Card title="Try it again">
      <p className="max-w-prose">
        A new session starts empty, and this one stays as it is. Afterwards, open both from your{' '}
        <TextLink to="/history">history</TextLink> and ask yourself: what changed in my explanation?
      </p>
      <ButtonLink to={againPath(detail)} variant="secondary" className="self-start">
        Practise this problem again
      </ButtonLink>
    </Card>
  );
}

interface ReviewedProps {
  readonly detail: SessionDetail;
  readonly events: readonly SessionEvent[];
  readonly recordings: readonly Recording[];
}

function toTranscript() {
  const heading = document.getElementById(TRANSCRIPT_HEADING);
  heading?.scrollIntoView({ block: 'start' });
  heading?.focus({ preventScroll: true });
}

function Reviewed({ detail, events, recordings }: ReviewedProps) {
  const canListen = useSiteFlags().data?.transcription_ready === true;
  const examples = useProblem(detail.problem_id).data?.examples;
  const playable = useMemo(
    () => recordings.filter(({ status }) => status === 'final'),
    [recordings],
  );
  const { found: transcripts, error: noText } = useTranscripts(playable.map(({ id }) => id));
  const replay = useMemo(
    () =>
      sessionReplay({
        events,
        recordings: playable,
        spoken: new Map(
          transcripts.map(({ recording_id: id, segments }) => [
            id,
            segments.map((segment) => ({ ...segment, text: wordsOf(segment) })),
          ]),
        ),
        exampleIds: (examples ?? []).map(({ case_id }) => case_id),
        startingCode: detail.mode === 'explain_only' ? null : detail.starting_code,
        durationMs: detail.duration_ms,
      }),
    [events, playable, transcripts, examples, detail],
  );
  const { view, jump } = useReplay(replay);
  const startsAt = useMemo(
    () =>
      new Map(
        events.flatMap((event) =>
          event.type === 'mic.segment.started'
            ? [[event.payload.recording_id, event.t_ms] as const]
            : [],
        ),
      ),
    [events],
  );
  // The recording could still count: the server can read it, and it has not been read.
  const unread =
    canListen &&
    transcripts.some(({ status }) => status === 'none' || status === 'failed') &&
    !transcripts.some(({ status }) => status === 'working');
  const lost = events.some((event) => event.type === 'session.events_lost');
  return (
    <>
      {lost && (
        <p className="flex max-w-3xl items-start gap-2 rounded-control border border-warn bg-warn-soft p-3">
          <Icon name="alert" className="mt-0.5 shrink-0 text-warn" />
          Part of this session could not be saved, so the replay and the feedback do not have all of
          it.
        </p>
      )}
      {noText !== null && (
        <p role="alert">The text of your recording could not be loaded. {messageFor(noText)}</p>
      )}
      <TranscriptPanel transcripts={transcripts} startsAt={startsAt} onJump={jump} />
      <FindingsPanel
        sessionId={detail.id}
        problemId={detail.problem_id}
        failedAtMs={replay.runs.findLast(({ passed, total }) => passed < total)?.atMs ?? null}
        againTo={againPath(detail)}
        onReadVoice={unread ? toTranscript : null}
        onJump={jump}
      />
      <ReplayView
        {...view}
        speakers={SPEAKERS}
        noWords={
          replay.lines.length > 0
            ? 'Nothing has been said yet.'
            : replay.notes.length > 0
              ? 'There are no spoken words to show here. Your notes are below.'
              : 'There are no spoken words to show here.'
        }
      />
      <TryAgain detail={detail} />
      <Comparisons problemId={detail.problem_id} />
    </>
  );
}

/** The replay and the feedback of a session that has ended. */
function Ended({ detail }: { readonly detail: SessionDetail }) {
  const events = useSessionEvents(detail.id);
  const recordings = useSessionRecordings(detail.id);
  // The feedback is above the replay, which would move down when it arrives.
  const { waiting } = useFirstAnswers(useReview(detail.id));
  if (events.isPending || recordings.isPending || waiting) {
    return <Skeleton label="Loading your session" lines={8} />;
  }
  if (events.isError) {
    return (
      <ErrorState
        title="Your session could not be loaded"
        error={events.error}
        onRetry={() => {
          void events.refetch();
        }}
      />
    );
  }
  return (
    <>
      {recordings.isError && (
        <p role="alert">Your recordings could not be loaded, so the replay has no sound.</p>
      )}
      <Reviewed detail={detail} events={events.data} recordings={recordings.data ?? []} />
    </>
  );
}

function ReviewOf({ detail }: { readonly detail: SessionDetail }) {
  usePageTitle(`Review: ${detail.problem_title}`);
  const open = detail.status === 'active' || detail.status === 'draft';
  const started = detail.started_at ?? detail.created_at;
  return (
    <div className="flex flex-col gap-10">
      <Band>
        <TextLink to="/history" className="text-sm">
          History
        </TextLink>
        <h1 className="text-4xl">{detail.problem_title}</h1>
        <p className="text-graphite">
          {MODE_LABELS[detail.mode].name}. Started {formatWhen(started)}
          {detail.duration_ms !== null && <>. Took {formatMinutes(detail.duration_ms)}</>}.
        </p>
        {!open && <TextLink to={againPath(detail)}>Practise this problem again</TextLink>}
      </Band>
      {open ? (
        <Card title="This session is still open">
          <p>You can replay it and see its feedback when you have ended it.</p>
          <ButtonLink to={`/practice/session/${detail.id}`} className="self-start">
            Continue the session
          </ButtonLink>
        </Card>
      ) : (
        <Ended detail={detail} />
      )}
    </div>
  );
}

export function ReviewPage() {
  const { sessionId } = useParams();
  const detail = useSessionDetail(sessionId);
  if (detail.isPending) return <Skeleton label="Loading your session" lines={8} />;
  if (detail.isError) {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-3xl">Session review</h1>
        <ErrorState
          title="This session could not be loaded"
          error={detail.error}
          onRetry={() => {
            void detail.refetch();
          }}
        />
      </div>
    );
  }
  return <ReviewOf key={detail.data.id} detail={detail.data} />;
}
