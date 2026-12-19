/**
 * Where the practice room sends the learner when a session ends
 * (/practice/session/:sessionId/processing). It waits for the recordings and the feedback, then
 * opens the review. Nothing is lost by leaving: the review is in the history too.
 */
import { useEffect } from 'react';
import { useNavigate, useParams } from 'react-router';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { PendingNotice } from '../../features/recordings/PendingNotice.tsx';
import { useSessionRecordings } from '../../features/recordings/api.ts';
import { useReview } from '../../features/review/api.ts';
import { useTranscripts } from '../../features/transcripts/api.ts';
import { messageFor } from '../../lib/api/errors.ts';

function Step({ done, children }: { readonly done: boolean; readonly children: string }) {
  return (
    <li className="flex items-start gap-3">
      <Icon name={done ? 'check' : 'clock'} className={done ? 'mt-0.5 text-ok' : 'mt-0.5'} />
      <span>
        {children}
        <span className="text-graphite">{done ? ': done' : ': working on it'}</span>
      </span>
    </li>
  );
}

export function ProcessingPage() {
  const { sessionId = '' } = useParams();
  const navigate = useNavigate();
  const review = useReview(sessionId);
  const recordings = useSessionRecordings(sessionId);
  const status = review.data?.status;
  const made = recordings.data ?? [];
  const recordingsDone =
    recordings.isError ||
    (recordings.isSuccess && !made.some((recording) => recording.status === 'processing'));
  const transcripts = useTranscripts(
    made.filter(({ status: is }) => is === 'final').map(({ id }) => id),
  );
  const writing = transcripts.found.some(({ status: is }) => is === 'working');
  const textDone = !writing && (!transcripts.isPending || transcripts.error !== null);
  const feedbackDone = status !== undefined && status !== 'working';
  const path = `/review/${sessionId}`;
  const ready = feedbackDone && recordingsDone && textDone;
  useEffect(() => {
    // Replaced, so that Back does not lead here again.
    if (ready) void navigate(path, { replace: true });
  }, [ready, navigate, path]);

  return (
    <div className="flex max-w-prose flex-col gap-6">
      <div className="flex flex-col gap-2">
        <h1 className="text-3xl">Preparing your review</h1>
        <p>
          {writing
            ? 'Turning speech into text can take a few minutes. You can open the review without it: the text is added when it is ready.'
            : 'This usually takes a few seconds. The review opens by itself.'}
        </p>
      </div>
      <ul className="flex flex-col gap-3" aria-label="Progress">
        <Step done>Saving your session</Step>
        {made.length > 0 && <Step done={recordingsDone}>Preparing your recordings</Step>}
        {writing && <Step done={false}>Turning what you said into text</Step>}
        <Step done={feedbackDone}>Preparing your feedback</Step>
      </ul>
      {review.isError && (
        <p role="alert">We could not check how far it is. {messageFor(review.error)}</p>
      )}
      <PendingNotice />
      <div className="flex flex-wrap items-center gap-4">
        <ButtonLink to={path} variant="secondary">
          Open the review now
        </ButtonLink>
        <TextLink to={`/history?finished=${sessionId}`}>Go to your history</TextLink>
      </div>
    </div>
  );
}
