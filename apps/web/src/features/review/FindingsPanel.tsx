/**
 * Feedback on a session: one finding for each part of explaining a solution, with the words,
 * code or test run it rests on, what those were matched with, and what the rules cannot tell.
 * There is no score, because fixed rules cannot judge reasoning (docs/FEEDBACK.md). What was
 * found says beside it that nobody checked it, and one question asks the learner to. Each piece
 * of evidence leads to its moment in the replay, and a learner who thinks a finding is wrong can
 * say so.
 */
import { useState } from 'react';
import { Badge, type BadgeTone } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { Textarea } from '../../components/ui/FormField.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { formatClock } from '../../lib/format.ts';
import { toast } from '../../stores/toasts.ts';
import { type FindingLevel, levelWord } from '../dashboard/labels.ts';
import { drillPath, drillRef } from '../drills/drillPath.ts';
import { type Finding, type Review, useAskForFeedback, useDispute, useReview } from './api.ts';
import { oneQuestion } from './oneQuestion.ts';

const MAX_REASON = 1000;

const TONES: Readonly<Record<FindingLevel, BadgeTone>> = {
  found: 'info',
  partly: 'info',
  conflict: 'warning',
  not_observed: 'neutral',
};

/** What the rules cannot tell about each part. */
const LIMITS: Readonly<Record<string, string>> = {
  assumptions:
    'The rules see that you asked or assumed something. They cannot tell whether it was the question that mattered most.',
  approach:
    'The rules know the usual approaches to this problem and compare words with them. They cannot tell whether your description is right, and they may not know your approach.',
  correctness:
    'The rules see words of reasoning and the results of your tests. They cannot tell whether the argument holds. Passing tests do not prove it either.',
  complexity:
    'The rules read the cost you gave and compare it with the usual ones. They do not measure your code.',
  testing:
    'The rules see the cases you named and the tests you ran. They cannot tell whether those are the cases that would break your code.',
  communication:
    'The rules see sentences with a reason in them. They cannot tell whether a listener would understand, and they never look at accent, speed or pauses.',
};

const DISPUTE_WORDS = {
  open: 'You said this is wrong. Nobody has looked at it yet.',
  accepted: 'You said this is wrong, and we agree. It no longer counts on your dashboard.',
  rejected: 'You said this is wrong. We looked at it and kept it as it is.',
} as const;

function Evidence({
  item,
  onJump,
}: {
  readonly item: Finding['evidence'][number];
  readonly onJump: (tMs: number) => void;
}) {
  const at = formatClock(item.t_ms);
  const words = {
    note: 'In your notes',
    transcript: 'In what you said',
    code: `In your code, version ${String(item.revision ?? '')}`,
    run: 'In a test run',
  }[item.kind];
  return (
    <li className="flex flex-col items-start gap-1">
      {item.quote !== null && (
        <blockquote className="border-l-2 border-rule pl-3 [overflow-wrap:anywhere]">
          {item.quote}
        </blockquote>
      )}
      {item.concept !== null && (
        <p className="text-sm">
          Shares words with: <span className="font-semibold">{item.concept}</span>
        </p>
      )}
      <p className="flex flex-wrap items-center gap-x-3 text-sm text-graphite">
        {words}
        <Button
          variant="ghost"
          size="sm"
          onClick={() => {
            onJump(item.t_ms);
          }}
        >
          Show {at} in the replay
        </Button>
      </p>
    </li>
  );
}

function FindingCard({
  finding,
  sessionId,
  onJump,
}: {
  readonly finding: Finding;
  readonly sessionId: string;
  readonly onJump: (tMs: number) => void;
}) {
  const dispute = useDispute(sessionId);
  const [asking, setAsking] = useState(false);
  const [reason, setReason] = useState('');
  const [missing, setMissing] = useState(false);
  const { criterion_name: name, dispute_status: status, suggested_drill: drill, example } = finding;

  // A test run needs no such line: what is in doubt is the learner's words.
  const quotedAsFound =
    (finding.level === 'found' || finding.level === 'partly') &&
    finding.evidence.some(({ quote }) => quote !== null);

  function send() {
    const words = reason.trim();
    setMissing(words === '');
    if (words === '') return;
    dispute.mutate(
      { id: finding.id, reason: words },
      {
        onSuccess: () => {
          setAsking(false);
          toast.success('Thank you. We will look at it.');
        },
      },
    );
  }

  return (
    <li>
      <Card
        as="article"
        title={name}
        aside={<Badge tone={TONES[finding.level]}>{levelWord(finding.level)}</Badge>}
      >
        <p>{finding.explanation}</p>
        {finding.evidence.length > 0 && (
          <ul aria-label={`Where we saw it: ${name}`} className="flex flex-col gap-3">
            {finding.evidence.map((item, at) => (
              // Evidence is a fixed list, so its place is its key.
              <Evidence key={at} item={item} onJump={onJump} />
            ))}
          </ul>
        )}
        {quotedAsFound && (
          <p className="font-semibold">
            Nobody has checked whether this is right. Wrong ideas can have the same words.
          </p>
        )}
        {LIMITS[finding.criterion_id] !== undefined && (
          <details>
            <summary className="cursor-pointer font-semibold text-pen">
              What this can’t tell you<span className="sr-only">: {name}</span>
            </summary>
            <p className="mt-2">{LIMITS[finding.criterion_id]}</p>
          </details>
        )}
        {example !== null && (
          <details>
            <summary className="cursor-pointer font-semibold text-pen">
              An example from another session
            </summary>
            <div className="mt-2 flex flex-col gap-2">
              {example.quote !== null && (
                <blockquote className="border-l-2 border-rule pl-3">{example.quote}</blockquote>
              )}
              <p>{example.line}</p>
            </div>
          </details>
        )}
        {drill !== null && (
          <p>
            To practise this:{' '}
            <TextLink
              to={drillPath(
                drill.module_id,
                drillRef(drill.module_id, { id: drill.item_id, position: drill.position }),
              )}
            >
              {drill.title}
            </TextLink>
          </p>
        )}
        {status !== 'none' && (
          <p className="text-sm text-graphite">
            {DISPUTE_WORDS[status]}
            {finding.dispute_reason !== null && ` Your reason: ${finding.dispute_reason}`}
          </p>
        )}
        {(status === 'none' || status === 'open') && (
          <Button
            variant="ghost"
            size="sm"
            className="self-start"
            onClick={() => {
              dispute.reset();
              setReason(finding.dispute_reason ?? '');
              setMissing(false);
              setAsking(true);
            }}
          >
            {status === 'open' ? 'Change your reason' : 'This is wrong'}
            <span className="sr-only">: {name}</span>
          </Button>
        )}
        <Dialog
          open={asking}
          onClose={() => {
            setAsking(false);
          }}
          title="What is wrong with this feedback?"
          description={`About ${name.toLowerCase()}. An admin reads your reason, but cannot see your answers.`}
          footer={
            <>
              <Button
                variant="secondary"
                onClick={() => {
                  setAsking(false);
                }}
              >
                Cancel
              </Button>
              <Button loading={dispute.isPending} onClick={send}>
                Send
              </Button>
            </>
          }
        >
          <Textarea
            label="Your reason"
            rows={4}
            maxLength={MAX_REASON}
            value={reason}
            error={missing ? 'Say what is wrong.' : undefined}
            onChange={(event) => {
              setReason(event.target.value);
            }}
          />
          {dispute.isError && (
            <p role="alert" className="flex items-start gap-2 font-semibold text-bad">
              <Icon name="alert" className="mt-0.5 shrink-0" />
              {messageFor(dispute.error)}
            </p>
          )}
        </Dialog>
      </Card>
    </li>
  );
}

const count = (number: number, one: string) => `${String(number)} ${one}${number === 1 ? '' : 's'}`;

/** What the rules had to go on, so that nobody takes silence about their voice for a verdict. */
function madeFrom({ written, spoken, code, runs }: NonNullable<Review['basis']>): string {
  const read = [
    ...(spoken > 0 ? [`${count(spoken, 'sentence')} you said`] : []),
    ...(written > 0 ? [`${count(written, 'sentence')} in your notes`] : []),
    ...(code ? ['your code'] : []),
    ...(runs > 0 ? [count(runs, 'test run')] : []),
  ];
  const words =
    spoken + written === 0 ? ' There were no words of yours to read, so it says little.' : '';
  return `Made from ${read.length === 0 ? 'nothing: this session was empty' : new Intl.ListFormat('en').format(read)}.${words}`;
}

function OneQuestion({
  findings,
  session,
  onJump,
}: {
  readonly findings: readonly Finding[];
  readonly session: Parameters<typeof oneQuestion>[1];
  readonly onJump: (tMs: number) => void;
}) {
  const { text, about } = oneQuestion(findings, session);
  return (
    <Card title="One question to think about">
      {about.length > 0 && (
        <ul aria-label="What the question is about" className="flex flex-col gap-3">
          {/* Without the point it was matched with, which would read as a yes. */}
          {about.map((item, at) => (
            <Evidence key={at} item={{ ...item, concept: null }} onJump={onJump} />
          ))}
        </ul>
      )}
      <p className="text-lg">{text}</p>
    </Card>
  );
}

interface FindingsPanelProps {
  readonly sessionId: string;
  readonly problemId: string;
  /** When a test run last failed, or null. */
  readonly failedAtMs: number | null;
  readonly onJump: (tMs: number) => void;
}

export function FindingsPanel({ sessionId, problemId, failedAtMs, onJump }: FindingsPanelProps) {
  const review = useReview(sessionId);
  const ask = useAskForFeedback(sessionId);
  const status = review.data?.status;
  const findings = review.data?.findings ?? [];
  const askButton = (
    <Button
      variant={findings.length > 0 ? 'secondary' : 'primary'}
      className="self-start"
      loading={ask.isPending}
      onClick={() => {
        ask.mutate();
      }}
    >
      {status === 'none' || status === 'outdated' ? 'Get feedback' : 'Try again'}
    </Button>
  );
  return (
    <section aria-labelledby="findings-heading" className="flex flex-col gap-5">
      <div className="flex max-w-prose flex-col gap-2">
        <h2 id="findings-heading" className="text-2xl">
          Feedback
        </h2>
        <p>
          Fixed rules look for certain words, code and test runs, and show you where. This is not a
          grade. “Signs found” means that the words were there, not that they were right. “Not
          observed” means only that the rules did not find it: you may have said it in your own way.
        </p>
      </div>
      {findings.length > 0 && review.data?.basis != null && (
        <p className="max-w-prose">{madeFrom(review.data.basis)}</p>
      )}
      <div role="status">
        {review.isPending && 'Loading the feedback…'}
        {status === 'working' && 'Your feedback is being prepared. It appears here by itself.'}
      </div>
      {review.isError && (
        <p role="alert">The feedback could not be loaded. {messageFor(review.error)}</p>
      )}
      {status === 'none' && (
        <>
          <p>This session has no feedback yet.</p>
          {askButton}
        </>
      )}
      {status === 'outdated' && (
        <>
          <p>
            This session’s feedback came from earlier rules, which gave scores they could not
            support. Get it again to see what the new rules find.
          </p>
          {askButton}
        </>
      )}
      {status === 'failed' && (
        <>
          <p>The feedback could not be prepared. Your session is safe.</p>
          {askButton}
        </>
      )}
      {ask.isError && (
        <p role="alert" className="font-semibold text-bad">
          {messageFor(ask.error)}
        </p>
      )}
      {findings.length > 0 && (
        <>
          <OneQuestion findings={findings} session={{ problemId, failedAtMs }} onJump={onJump} />
          <ul aria-label="Feedback on each part" className="grid gap-4 lg:grid-cols-2">
            {findings.map((finding) => (
              <FindingCard
                key={finding.id}
                finding={finding}
                sessionId={sessionId}
                onJump={onJump}
              />
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
