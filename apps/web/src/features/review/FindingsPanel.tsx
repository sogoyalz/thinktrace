/**
 * Feedback on a session: one finding for each part of explaining a solution, with the words,
 * code or test run it rests on, what those were matched with, and what the rules cannot tell.
 * There is no score, because fixed rules cannot judge reasoning (docs/FEEDBACK.md). It says once
 * that nobody checked what was found, and "Do this next" asks the learner to. Each piece of
 * evidence leads to its moment in the replay, and a learner who thinks a finding is wrong can
 * say so.
 */
import { Fragment } from 'react';
import { Badge, type BadgeTone } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { type FindingLevel, levelWord } from '../dashboard/labels.ts';
import type { Jump } from '../replay/useReplay.ts';
import { type Finding, type Review, useAskForFeedback, useReview } from './api.ts';
import { Dispute } from './Dispute.tsx';
import { Evidence } from './Evidence.tsx';
import { InputToTry } from './InputToTry.tsx';
import { NextStep } from './NextStep.tsx';
import { oneQuestion } from './oneQuestion.ts';

const TONES: Readonly<Record<FindingLevel, BadgeTone>> = {
  found: 'info',
  partly: 'info',
  unchecked: 'neutral',
  conflict: 'warning',
  not_observed: 'neutral',
};

const LABELS = [
  ['found', 'The rules recognised what they look for. It does not mean that it is right.'],
  ['partly', 'They recognised a part of it.'],
  ['unchecked', 'They saw what you said and cannot tell whether it is right.'],
  ['conflict', 'Something did not fit the problem, your code or a test run. Look at it again.'],
  ['not_observed', 'They did not find it. You may have said it in your own way.'],
] as const satisfies readonly (readonly [FindingLevel, string])[];

/** What the rules cannot tell about each part. */
const LIMITS: Readonly<Record<string, string>> = {
  assumptions:
    'The rules see that you asked or assumed something. They cannot tell whether it was the question that mattered most.',
  approach:
    'The rules know the usual approaches to this problem and compare words with them. They cannot tell whether your description is right, and they may not know your approach.',
  correctness:
    'The rules know why the usual ways work and the common mistakes, in many wordings and not in all. They cannot follow an argument step by step. Passing tests do not prove it either.',
  complexity:
    'The rules compare the cost you gave with the usual ones and with the work you described. They do not measure your code.',
  testing:
    'The rules see the cases you named and the tests you ran. They cannot tell whether those are the cases that would break your code.',
  communication:
    'The rules see sentences with a reason in them. They cannot tell whether a listener would understand, and they never look at accent, speed or pauses.',
};

function Example({ example }: { readonly example: NonNullable<Finding['example']> }) {
  return (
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
  );
}

/** Words that were taken as a sign. A test run is not in doubt; the learner's words are. */
const isUnchecked = ({ level, evidence }: Finding) =>
  ['found', 'partly', 'unchecked'].includes(level) && evidence.some(({ quote }) => quote !== null);

/** What was not found, together and short: there is nothing to show for each. */
function NotObserved({
  findings,
  sessionId,
}: {
  readonly findings: readonly Finding[];
  readonly sessionId: string;
}) {
  return (
    <li className="lg:col-span-2">
      <Card
        as="article"
        title="What we did not find"
        aside={<Badge tone={TONES.not_observed}>{levelWord('not_observed')}</Badge>}
      >
        <ul aria-label="Not observed" className="flex flex-col divide-y divide-rule">
          {findings.map((finding) => (
            <li
              key={finding.id}
              className="flex flex-col items-start gap-2 py-3 first:pt-0 last:pb-0"
            >
              <p>
                <span className="font-semibold">{finding.criterion_name}.</span>{' '}
                {finding.explanation}
              </p>
              {finding.example !== null && <Example example={finding.example} />}
              <Dispute finding={finding} sessionId={sessionId} />
            </li>
          ))}
        </ul>
      </Card>
    </li>
  );
}

function FindingCard({
  finding,
  sessionId,
  compare,
  onJump,
}: {
  readonly finding: Finding;
  readonly sessionId: string;
  /** Null when "Do this next" shows it, or when this part has none. */
  readonly compare: Review['compare'];
  readonly onJump: Jump;
}) {
  const { criterion_name: name, example } = finding;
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
        {compare !== null && <InputToTry compare={compare} />}
        {LIMITS[finding.criterion_id] !== undefined && (
          <details>
            <summary className="cursor-pointer font-semibold text-pen">
              What this can’t tell you<span className="sr-only">: {name}</span>
            </summary>
            <p className="mt-2">{LIMITS[finding.criterion_id]}</p>
          </details>
        )}
        {example !== null && <Example example={example} />}
        <Dispute finding={finding} sessionId={sessionId} />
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

interface FindingsPanelProps {
  readonly sessionId: string;
  readonly problemId: string;
  /** When a test run last failed, or null. */
  readonly failedAtMs: number | null;
  /** Where to practise the same problem again. */
  readonly againTo: string;
  /** Leads to where the recording can become text. Null when there is nothing left to read. */
  readonly onReadVoice: (() => void) | null;
  readonly onJump: Jump;
}

export function FindingsPanel({
  sessionId,
  problemId,
  failedAtMs,
  againTo,
  onReadVoice,
  onJump,
}: FindingsPanelProps) {
  const review = useReview(sessionId);
  const ask = useAskForFeedback(sessionId);
  const status = review.data?.status;
  const findings = review.data?.findings ?? [];
  const compare = review.data?.compare ?? null;
  const question = oneQuestion(findings, { problemId, failedAtMs });
  const seen = findings.filter(({ level }) => level !== 'not_observed');
  const unseen = findings.filter(({ level }) => level === 'not_observed');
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
          Fixed rules compare what you said, wrote and ran with what is known about this problem.
          This is not a grade, and they can be mistaken, so read your words again yourself.
        </p>
        {findings.length > 0 && (
          <>
            {review.data?.basis != null && (
              <p className="text-graphite">{madeFrom(review.data.basis)}</p>
            )}
            <details>
              <summary className="cursor-pointer text-pen">What the labels mean</summary>
              <dl className="mt-3 grid gap-x-6 gap-y-2 sm:grid-cols-[auto_minmax(0,1fr)]">
                {LABELS.map(([level, meaning]) => (
                  <Fragment key={level}>
                    <dt>
                      <Badge tone={TONES[level]}>{levelWord(level)}</Badge>
                    </dt>
                    <dd>{meaning}</dd>
                  </Fragment>
                ))}
              </dl>
            </details>
          </>
        )}
      </div>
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
            This session’s feedback came from earlier rules. Get it again to see what the new rules
            find.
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
          <NextStep
            findings={findings}
            question={question}
            compare={question.wantsInput ? compare : null}
            againTo={againTo}
            onReadVoice={onReadVoice}
            onJump={onJump}
          />
          {findings.some(isUnchecked) && (
            <p className="max-w-prose">
              <span className="font-semibold">Only fixed rules have read this, and no person.</span>{' '}
              “Signs found” means that they recognised what you said. It does not mean that it is
              right.
            </p>
          )}
          <ul aria-label="Feedback on each part" className="grid gap-4 lg:grid-cols-2">
            {seen.map((finding) => (
              <FindingCard
                key={finding.id}
                finding={finding}
                sessionId={sessionId}
                compare={
                  finding.criterion_id === 'correctness' && !question.wantsInput ? compare : null
                }
                onJump={onJump}
              />
            ))}
            {unseen.length > 0 && <NotObserved findings={unseen} sessionId={sessionId} />}
          </ul>
        </>
      )}
    </section>
  );
}
