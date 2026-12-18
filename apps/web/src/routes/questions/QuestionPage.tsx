/**
 * Answer one question (/questions/item/:itemId): answer in writing or out loud, show the key
 * points, tick the ones covered, rate the answer and save it. Questions about the learner's own
 * work show what to include and avoid, never an example answer.
 */
import { type ReactNode, useEffect, useId, useRef, useState } from 'react';
import { useParams, useSearchParams } from 'react-router';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Checkbox } from '../../components/ui/Checkbox.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Textarea } from '../../components/ui/FormField.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { RadioGroup } from '../../components/ui/RadioGroup.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { useSession } from '../../features/auth/session.ts';
import { readNote, writeNote } from '../../features/learn/exerciseNotes.ts';
import { AnswerTimer } from '../../features/questions/AnswerTimer.tsx';
import {
  type AttemptSaved,
  type Question,
  useQuestion,
  useSaveAttempt,
} from '../../features/questions/api.ts';
import { BookmarkButton } from '../../features/questions/BookmarkButton.tsx';
import {
  type Checklist,
  type QuestionContent,
  readContent,
} from '../../features/questions/content.ts';
import { EarlierAnswers } from '../../features/questions/EarlierAnswers.tsx';
import { HearClip } from '../../features/questions/HearClip.tsx';
import {
  RATINGS,
  type Rating,
  levelLabel,
  progressLabel,
} from '../../features/questions/labels.ts';
import { PythonExample } from '../../features/questions/PythonExample.tsx';
import { type SetPlace, placeInSet, questionPath } from '../../features/questions/questionSet.ts';
import { SqlExample } from '../../features/questions/SqlExample.tsx';
import { useTimeOnPage } from '../../features/questions/useTimeOnPage.ts';
import { useSettings } from '../../features/settings/settings.ts';
import { isApiError } from '../../lib/api/errors.ts';
import { cx } from '../../lib/cx.ts';
import { formatDay } from '../../lib/format.ts';
import type { RunnerOptions } from '../../lib/runner/runner.ts';
import { usePageTitle } from '../../stores/pageTitle.ts';

const MAX_ANSWER = 20_000;
type Covered = Readonly<Record<string, readonly number[]>>;

function PlainList({
  title,
  items,
  children,
}: {
  readonly title: string;
  readonly items: readonly string[];
  readonly children?: ReactNode;
}) {
  if (items.length === 0) return null;
  return (
    <section aria-label={title} className="flex flex-col gap-2">
      <h3 className="text-lg">{title}</h3>
      {children}
      <ul className="flex list-disc flex-col gap-1 pl-6">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  );
}

function PointChecklist({
  list,
  covered,
  disabled,
  onChange,
}: {
  readonly list: Checklist;
  readonly covered: readonly number[];
  readonly disabled: boolean;
  readonly onChange: (covered: readonly number[]) => void;
}) {
  return (
    <fieldset className="flex flex-col gap-3" disabled={disabled}>
      <legend className="mb-2 font-casual text-lg font-bold">{list.title}</legend>
      {list.points.map((point, at) => (
        <Checkbox
          key={point}
          label={point}
          checked={covered.includes(at)}
          onChange={(event) => {
            onChange(
              event.target.checked ? [...covered, at] : covered.filter((item) => item !== at),
            );
          }}
        />
      ))}
    </fieldset>
  );
}

/** What to read after answering, besides the points to tick. */
function More({
  question,
  content,
  createWorker,
}: {
  readonly question: Question;
  readonly content: QuestionContent;
  readonly createWorker?: RunnerOptions['createWorker'];
}) {
  return (
    <>
      <PlainList title="What to avoid" items={content.avoid} />
      <PlainList title="Common mistakes" items={content.mistakes} />
      <PlainList title="Worth saying" items={content.worthSaying} />
      <PlainList title="Follow-up questions to expect" items={content.followUps} />
      {content.walkthrough !== null && (
        <section aria-label="One way to answer it" className="flex flex-col gap-3">
          <h3 className="text-lg">One way to answer it</h3>
          <HearClip clipId={question.walkthrough_clip} label="Hear this answer" />
          <p>{content.walkthrough}</p>
        </section>
      )}
      {content.python && (
        <PythonExample
          example={content.python}
          {...(createWorker === undefined ? {} : { createWorker })}
        />
      )}
      {content.sql && <SqlExample example={content.sql} />}
    </>
  );
}

/** After saving: when the question comes back, and where to go next. */
function Saved({
  saved,
  question,
  place,
  onAgain,
}: {
  readonly saved: AttemptSaved;
  readonly question: Question;
  readonly place: SetPlace | null;
  readonly onAgain: () => void;
}) {
  const settings = useSettings().data;
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    heading.current?.focus();
  }, []);
  const review = saved.progress.next_review_at;
  return (
    <section
      aria-labelledby="saved-heading"
      className="flex flex-col items-start gap-3 rounded-panel bg-ok-soft p-5"
    >
      <h2 id="saved-heading" ref={heading} tabIndex={-1} className="text-xl">
        Answer saved
      </h2>
      {review !== null && (
        <p>This question comes back for review on {formatDay(review, settings?.timezone)}.</p>
      )}
      {place?.next === null && (
        <p>
          That was the last of {place.ids.length} question{place.ids.length === 1 ? '' : 's'} in
          this set.
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        {place?.next != null ? (
          <ButtonLink to={questionPath(place.next, place.ids)}>Next question</ButtonLink>
        ) : (
          <ButtonLink to={`/questions/${question.module_id}`}>
            More {question.module_title} questions
          </ButtonLink>
        )}
        <Button variant="secondary" onClick={onAgain}>
          Answer it again
        </Button>
      </div>
    </section>
  );
}

interface AnswerProps {
  readonly question: Question;
  readonly content: QuestionContent;
  readonly place: SetPlace | null;
  readonly owner: string;
  readonly onAgain: () => void;
  readonly createWorker?: RunnerOptions['createWorker'];
}

function Answer({ question, content, place, owner, onAgain, createWorker }: AnswerProps) {
  const draftId = `question.${question.id}`;
  const [attemptId] = useState(() => crypto.randomUUID());
  const [text, setText] = useState(() => readNote(owner, draftId));
  const [kept, setKept] = useState(true);
  // How long the answer took; null until the key points are shown.
  const [tookMs, setTookMs] = useState<number | null>(null);
  const [covered, setCovered] = useState<Covered>({});
  const [rating, setRating] = useState<Rating | null>(null);
  const [needsRating, setNeedsRating] = useState(false);
  const timeSoFar = useTimeOnPage();
  const save = useSaveAttempt(question);
  const ratingName = useId();
  const heading = useRef<HTMLHeadingElement>(null);
  const revealed = tookMs !== null;

  useEffect(() => {
    if (revealed) heading.current?.focus();
  }, [revealed]);

  const submit = () => {
    if (rating === null) {
      setNeedsRating(true);
      document.getElementById(`${ratingName}-0`)?.focus();
      return;
    }
    save.mutate(
      {
        id: attemptId,
        rating: Number(rating),
        covered: Object.fromEntries(
          Object.entries(covered).map(([id, points]) => [id, [...points]]),
        ),
        ...(text.trim() === '' ? {} : { answer_text: text }),
        ...(tookMs === null ? {} : { duration_ms: tookMs }),
      },
      {
        onSuccess: () => {
          writeNote(owner, draftId, '');
        },
      },
    );
  };

  const total = content.checklists.reduce((sum, list) => sum + list.points.length, 0);
  const ticked = Object.values(covered).flat().length;

  return (
    <div className="flex max-w-prose flex-col gap-8">
      <section aria-label="Your answer" className="flex flex-col items-start gap-5">
        {revealed ? (
          <div className="flex flex-col gap-1">
            <h2 className="text-xl">Your answer</h2>
            {text.trim() === '' ? (
              <p className="text-graphite">You answered out loud.</p>
            ) : (
              <p className="[overflow-wrap:anywhere] whitespace-pre-wrap">{text}</p>
            )}
          </div>
        ) : (
          <>
            <div className="w-full">
              <Textarea
                label="Your answer"
                optional
                rows={8}
                maxLength={MAX_ANSWER}
                hint="Say it out loud, write it down, or both. Nothing is recorded."
                error={
                  kept ? undefined : 'This browser would not keep a draft. Save before you leave.'
                }
                value={text}
                onChange={(event) => {
                  setText(event.target.value);
                  setKept(writeNote(owner, draftId, event.target.value));
                }}
              />
            </div>
            <AnswerTimer />
            <Button
              onClick={() => {
                setTookMs(timeSoFar());
              }}
            >
              Check my answer
            </Button>
          </>
        )}
      </section>

      {revealed && (
        <>
          <section aria-labelledby="check-heading" className="flex flex-col gap-5">
            <div className="flex flex-col gap-1">
              <h2 id="check-heading" ref={heading} tabIndex={-1} className="text-2xl">
                Check your answer
              </h2>
              <p>
                Tick what you covered, in any words.{' '}
                <span className="text-graphite">
                  {ticked} of {total} ticked.
                </span>
              </p>
            </div>
            {content.checklists.map((list) => (
              <PointChecklist
                key={list.id}
                list={list}
                covered={covered[list.id] ?? []}
                disabled={save.isPending || save.isSuccess}
                onChange={(points) => {
                  setCovered((now) => ({ ...now, [list.id]: points }));
                }}
              />
            ))}
            <More
              question={question}
              content={content}
              {...(createWorker === undefined ? {} : { createWorker })}
            />
          </section>

          {save.isSuccess ? (
            <Saved saved={save.data} question={question} place={place} onAgain={onAgain} />
          ) : (
            <section
              aria-label="Rate and save"
              className="flex flex-col items-start gap-4 rounded-panel border border-rule bg-surface p-5"
            >
              <RadioGroup
                legend="How did it go?"
                name={ratingName}
                hint="Your choice sets when this question comes back for review."
                options={RATINGS}
                value={rating}
                onChange={(value) => {
                  setRating(value);
                  setNeedsRating(false);
                }}
                error={needsRating ? 'Choose how it went, then save.' : undefined}
              />
              {save.isError && (
                <ErrorState title="Your answer was not saved" error={save.error} onRetry={submit} />
              )}
              {!save.isError && (
                <Button loading={save.isPending} onClick={submit}>
                  Save my answer
                </Button>
              )}
            </section>
          )}
        </>
      )}
    </div>
  );
}

interface QuestionPageProps {
  /** Tests stand in a worker that runs no Python. */
  readonly createWorker?: RunnerOptions['createWorker'];
}

function QuestionView({
  question,
  createWorker,
}: QuestionPageProps & { readonly question: Question }) {
  const { user } = useSession();
  const [params] = useSearchParams();
  const [round, setRound] = useState(0);
  const [openedAt] = useState(() => Date.now());
  const place = placeInSet(question.id, params.get('set'));
  const content = readContent(question);
  const level = question.level === null ? null : levelLabel(question.level);
  const status = question.progress && progressLabel(question.progress, openedAt);
  usePageTitle(question.title);
  if (user === null) return null;

  return (
    <div className="flex flex-col gap-8">
      <header className="flex max-w-prose flex-col items-start gap-3">
        <p className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
          <TextLink to={`/questions/${question.module_id}`}>{question.module_title}</TextLink>
          {place !== null && (
            <span className="font-semibold">
              Question {place.number} of {place.ids.length}
            </span>
          )}
        </p>
        <h1 className="text-3xl">{question.title}</h1>
        {content.intro !== null && <p>{content.intro}</p>}
        {content.assesses !== null && (
          <p className="text-graphite">This question looks for {content.assesses}.</p>
        )}
        {/* With no badge before it, the bookmark's own padding would set it in from the edge. */}
        <div className={cx('flex flex-wrap items-center gap-2', !level && !status && '-ml-2')}>
          {level && <Badge tone={level.tone}>{level.name}</Badge>}
          {status && <Badge tone={status.tone}>{status.name}</Badge>}
          <BookmarkButton item={question} />
        </div>
        <HearClip clipId={question.question_clip} label="Hear the question" />
      </header>

      {(question.framing !== null || question.structure.length > 0) && (
        <details className="max-w-prose">
          <summary className="cursor-pointer font-semibold text-pen">
            {question.framing === null
              ? 'A clear order for your answer'
              : 'How to approach a design question'}
          </summary>
          <div className="mt-3 flex flex-col gap-3">
            {question.framing !== null && <p>{question.framing}</p>}
            {question.structure.length > 0 && (
              <ol className="flex list-decimal flex-col gap-1 pl-6">
                {question.structure.map((part) => (
                  <li key={part}>{part}</li>
                ))}
              </ol>
            )}
          </div>
        </details>
      )}

      <Answer
        key={round}
        question={question}
        content={content}
        place={place}
        owner={user.id}
        onAgain={() => {
          setRound((now) => now + 1);
          window.scrollTo({ top: 0 });
        }}
        {...(createWorker === undefined ? {} : { createWorker })}
      />
      <EarlierAnswers question={question} />
    </div>
  );
}

export function QuestionPage({ createWorker }: QuestionPageProps) {
  const { itemId = '' } = useParams();
  const question = useQuestion(itemId);

  if (question.isPending) return <Skeleton label="Loading the question" lines={8} />;
  if (question.isError) {
    if (isApiError(question.error) && [404, 422].includes(question.error.status)) {
      return (
        <div className="flex flex-col gap-6">
          <h1 className="text-3xl">Question not found</h1>
          <EmptyState
            title="There is no question at this address"
            action={<ButtonLink to="/questions">See all questions</ButtonLink>}
          >
            <p>It may have been renamed, or the link may be cut short.</p>
          </EmptyState>
        </div>
      );
    }
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-3xl">Question</h1>
        <ErrorState
          title="The question could not be loaded"
          error={question.error}
          onRetry={() => {
            void question.refetch();
          }}
        />
      </div>
    );
  }
  return (
    <QuestionView
      key={question.data.id}
      question={question.data}
      {...(createWorker === undefined ? {} : { createWorker })}
    />
  );
}
