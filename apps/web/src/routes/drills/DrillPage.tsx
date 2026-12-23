/**
 * One drill (/drills/:moduleId/:itemId). Every kind goes the same way: read it, answer out loud
 * or in writing (and choose, list or fix something, if the drill asks for that), check the
 * answer, rate it and save it. What differs is in features/drills.
 */
import { useEffect, useId, useRef, useState } from 'react';
import { useParams, useSearchParams } from 'react-router';
import { Band } from '../../components/ui/Band.tsx';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Textarea } from '../../components/ui/FormField.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { RadioGroup } from '../../components/ui/RadioGroup.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { useSession } from '../../features/auth/session.ts';
import { type Drill, type DrillResponse, useDrill } from '../../features/drills/api.ts';
import { checkedLists, type DrillContent, readDrill } from '../../features/drills/content.ts';
import { DebugWork, type TestedCode } from '../../features/drills/DebugWork.tsx';
import { type Draft, EMPTY_DRAFT, readDraft, writeDraft } from '../../features/drills/draft.ts';
import { drillPath, drillRef } from '../../features/drills/drillPath.ts';
import { DrillReveal } from '../../features/drills/DrillReveal.tsx';
import { DrillSetup, Hints } from '../../features/drills/DrillWork.tsx';
import {
  type EntryErrors,
  type FindingEntry,
  isBlank,
  readEntry,
} from '../../features/drills/findings.ts';
import { FindingsEditor } from '../../features/drills/FindingsEditor.tsx';
import { RateAndSave, Saved } from '../../features/questions/AnswerParts.tsx';
import { AnswerCheck } from '../../features/questions/AnswerCheck.tsx';
import { AnswerTimer } from '../../features/questions/AnswerTimer.tsx';
import { useSaveAttempt } from '../../features/questions/api.ts';
import { BookmarkButton } from '../../features/questions/BookmarkButton.tsx';
import { CodeBlock } from '../../features/questions/CodeBlock.tsx';
import { type Covered, coveredInput } from '../../features/questions/content.ts';
import { EarlierAnswers } from '../../features/questions/EarlierAnswers.tsx';
import { HearClip } from '../../features/questions/HearClip.tsx';
import { findingText, levelLabel, progressLabel } from '../../features/questions/labels.ts';
import { type SetPlace, placeInSet } from '../../features/questions/questionSet.ts';
import { useTimeOnPage } from '../../features/questions/useTimeOnPage.ts';
import { RecordedAnswer, SpokenAnswer } from '../../features/recordings/SpokenAnswer.tsx';
import { useSpokenAnswer } from '../../features/recordings/useSpokenAnswer.ts';
import { isApiError } from '../../lib/api/errors.ts';
import { cx } from '../../lib/cx.ts';
import type { RunnerOptions } from '../../lib/runner/runner.ts';
import { usePageTitle } from '../../stores/pageTitle.ts';

const MAX_ANSWER = 20_000;

/** What the written answer is for, in each kind. A code review has its list instead. */
const ANSWER_LABELS: Readonly<Record<DrillContent['kind'], string | null>> = {
  exercises: 'Your answer',
  gym: 'Your answer',
  interruptions: 'Your reply',
  pressure: 'Your reasoning',
  debugging: 'What is wrong, and why?',
  code_review: null,
  consistency: 'How can you tell?',
  studio: 'Why that one?',
};

interface Choice {
  readonly legend: string;
  readonly options: readonly { readonly value: string; readonly label: string }[];
}

function choiceOf(content: DrillContent): Choice | null {
  if (content.kind === 'consistency') {
    return {
      legend: 'Do the words and the code agree?',
      options: [
        { value: 'consistent', label: 'Yes, the code does what they say' },
        { value: 'inconsistent', label: 'No, the code does something else' },
      ],
    };
  }
  if (content.kind === 'studio') {
    return {
      legend: 'Which approach would you choose?',
      options: content.approaches.map(({ id, name }) => ({ value: id, label: name })),
    };
  }
  return null;
}

/** The part of the answer that is not words, as the API takes it. */
function responseOf(
  content: DrillContent,
  draft: Draft,
  tested: TestedCode | null,
): DrillResponse | null {
  if (content.kind === 'consistency' || content.kind === 'studio') return { choice: draft.choice };
  if (content.kind === 'code_review') {
    return draft.findings.length === 0 ? null : { findings: [...draft.findings] };
  }
  if (content.kind === 'debugging' && draft.code !== null) {
    return {
      code: draft.code,
      ...(tested?.code === draft.code
        ? { tests: { passed: tested.passed, total: tested.total } }
        : {}),
    };
  }
  return null;
}

/** The answer as it was given, once it is being checked. */
function GivenAnswer({
  content,
  draft,
  tested,
}: {
  readonly content: DrillContent;
  readonly draft: Draft;
  readonly tested: TestedCode | null;
}) {
  const choice = choiceOf(content)?.options.find(({ value }) => value === draft.choice)?.label;
  const words = draft.text.trim() !== '';
  return (
    <div className="flex flex-col gap-2">
      <h2 className="text-xl">Your answer</h2>
      {choice !== undefined && <p className="font-semibold">{choice}</p>}
      {draft.findings.length > 0 && (
        <ol className="flex max-w-prose list-decimal flex-col gap-1 pl-6">
          {draft.findings.map((finding, at) => (
            <li key={at} className="[overflow-wrap:anywhere]">
              {findingText(finding)}
            </li>
          ))}
        </ol>
      )}
      {words && (
        <p className="max-w-prose [overflow-wrap:anywhere] whitespace-pre-wrap">{draft.text}</p>
      )}
      {content.kind === 'debugging' && draft.code !== null && (
        <>
          <CodeBlock label="Your code" code={draft.code} numbered />
          <p>
            {tested?.code === draft.code
              ? `It passed ${String(tested.passed)} of ${String(tested.total)} cases.`
              : 'You did not run this version.'}
          </p>
        </>
      )}
      {!words && choice === undefined && draft.findings.length === 0 && draft.code === null && (
        <p className="text-graphite">You answered out loud.</p>
      )}
    </div>
  );
}

interface AnswerProps {
  readonly drill: Drill;
  readonly content: DrillContent;
  readonly place: SetPlace | null;
  readonly owner: string;
  readonly onAgain: () => void;
  readonly createWorker?: RunnerOptions['createWorker'];
}

function Answer({ drill, content, place, owner, onAgain, createWorker }: AnswerProps) {
  const [attemptId] = useState(() => crypto.randomUUID());
  const [draft, setDraft] = useState(() => readDraft(owner, drill));
  const [kept, setKept] = useState(true);
  const [entry, setEntry] = useState<FindingEntry>({
    kind: drill.finding_kinds[0] ?? '',
    line: '',
    comment: '',
  });
  const [entryErrors, setEntryErrors] = useState<EntryErrors>({});
  const [needsChoice, setNeedsChoice] = useState(false);
  const [tested, setTested] = useState<TestedCode | null>(null);
  // How long the answer took; null until it is checked.
  const [tookMs, setTookMs] = useState<number | null>(null);
  const [covered, setCovered] = useState<Covered>({});
  const timeSoFar = useTimeOnPage();
  const save = useSaveAttempt(drill);
  const spoken = useSpokenAnswer(owner, `drill.${drill.module_id}.${drill.id}`);
  const choiceName = useId();
  const heading = useRef<HTMLHeadingElement>(null);
  const revealed = tookMs !== null;
  const choice = choiceOf(content);
  const answerLabel = ANSWER_LABELS[content.kind];

  useEffect(() => {
    if (revealed) heading.current?.focus();
  }, [revealed]);

  const change = (changes: Partial<Draft>) => {
    const next = { ...draft, ...changes };
    setDraft(next);
    setKept(writeDraft(owner, drill, next));
  };

  const check = () => {
    if (choice && !choice.options.some(({ value }) => value === draft.choice)) {
      setNeedsChoice(true);
      document.getElementById(`${choiceName}-${choice.options[0]?.value ?? ''}`)?.focus();
      return;
    }
    // A finding that was written but not added still counts.
    if (content.kind === 'code_review' && !isBlank(entry)) {
      const read = readEntry(entry, content.submission.trimEnd().split('\n').length);
      if ('errors' in read) {
        setEntryErrors(read.errors);
        return;
      }
      change({ findings: [...draft.findings, read.finding] });
      // Keeping a recording takes a moment, and a second press must not add it again.
      setEntry({ ...entry, line: '', comment: '' });
    }
    const took = timeSoFar();
    void spoken.finish().then(() => {
      setTookMs(took);
    });
  };

  const submit = (rating: number) => {
    const response = responseOf(content, draft, tested);
    save
      .mutateAsync({
        id: attemptId,
        rating,
        covered: coveredInput(covered),
        ...(draft.text.trim() === '' ? {} : { answer_text: draft.text }),
        ...(tookMs === null ? {} : { duration_ms: tookMs }),
        ...(response === null ? {} : { response }),
      })
      // Also when the learner has left the page meanwhile.
      .then(() => {
        writeDraft(owner, drill, EMPTY_DRAFT);
        return spoken.attach(attemptId);
      })
      .catch(() => undefined);
  };

  const points =
    'checklist' in content
      ? content.checklist.points.length
      : content.kind === 'code_review'
        ? content.findings.length
        : 0;
  const ticked = Object.values(covered).flat().length;
  const list = `/drills/${drill.module_id}`;
  const next =
    place?.next != null
      ? { to: drillPath(drill.module_id, place.next, place.ids), label: 'Next drill' }
      : place === null && drill.next
        ? {
            to: drillPath(drill.module_id, drillRef(drill.module_id, drill.next)),
            label: 'Next drill',
          }
        : { to: list, label: `All ${drill.module_title} drills` };

  return (
    <div className="flex flex-col gap-8">
      <section aria-label="Your answer" className="flex flex-col gap-5">
        {revealed ? (
          <>
            <GivenAnswer content={content} draft={draft} tested={tested} />
            <RecordedAnswer answer={spoken} />
          </>
        ) : (
          <>
            {content.kind === 'debugging' && (
              <DebugWork
                challenge={content}
                checkMode={drill.check_mode}
                code={draft.code ?? content.buggyCode}
                onCode={(code) => {
                  change({ code: code === content.buggyCode ? null : code });
                }}
                onTested={setTested}
                {...(createWorker === undefined ? {} : { createWorker })}
              />
            )}
            {content.kind === 'code_review' && (
              <>
                <p className="max-w-prose">List what you would raise, or say it out loud.</p>
                <FindingsEditor
                  kinds={drill.finding_kinds}
                  lines={content.submission.trimEnd().split('\n').length}
                  findings={draft.findings}
                  onChange={(findings) => {
                    change({ findings });
                  }}
                  entry={entry}
                  onEntry={setEntry}
                  errors={entryErrors}
                  onErrors={setEntryErrors}
                />
              </>
            )}
            {choice && (
              <RadioGroup
                legend={choice.legend}
                name={choiceName}
                options={choice.options}
                value={draft.choice}
                onChange={(value) => {
                  change({ choice: value });
                  setNeedsChoice(false);
                }}
                error={needsChoice ? 'Choose one, then check your answer.' : undefined}
              />
            )}
            {answerLabel !== null && (
              <div className="max-w-prose">
                <Textarea
                  label={answerLabel}
                  optional
                  rows={6}
                  maxLength={MAX_ANSWER}
                  hint="Say it out loud, write it down, or both."
                  value={draft.text}
                  onChange={(event) => {
                    change({ text: event.target.value });
                  }}
                />
              </div>
            )}
            <SpokenAnswer answer={spoken} />
            {!kept && (
              <p role="alert" className="font-semibold text-bad">
                This browser would not keep a draft. Save before you leave.
              </p>
            )}
            {content.kind === 'gym' && <AnswerTimer seconds={content.seconds} />}
            <Button className="self-start" onClick={check}>
              Check my answer
            </Button>
          </>
        )}
      </section>

      {revealed && (
        <>
          <section aria-labelledby="check-heading" className="flex flex-col gap-5">
            <div className="flex max-w-prose flex-col gap-1">
              <h2 id="check-heading" ref={heading} tabIndex={-1} className="text-2xl">
                Check your answer
              </h2>
              {points > 0 && (
                <p>
                  Tick what you covered, in any words.{' '}
                  <span className="text-graphite">
                    {ticked} of {points} ticked.
                  </span>
                </p>
              )}
            </div>
            <DrillReveal
              drill={drill}
              content={content}
              choice={draft.choice}
              covered={covered}
              disabled={save.isPending || save.isSuccess}
              onCovered={(id, ticks) => {
                setCovered((now) => ({ ...now, [id]: ticks }));
              }}
            />
          </section>
          <div className="max-w-prose">
            {save.isSuccess ? (
              <div className="flex flex-col gap-8">
                <Saved one="drill" saved={save.data} place={place} next={next} onAgain={onAgain} />
                <AnswerCheck check={save.data.attempt.auto_check} lists={checkedLists(content)} />
              </div>
            ) : (
              <RateAndSave one="drill" save={save} onSave={submit} />
            )}
          </div>
        </>
      )}
    </div>
  );
}

interface DrillPageProps {
  /** Tests stand in a worker that runs no Python. */
  readonly createWorker?: RunnerOptions['createWorker'];
}

function DrillView({
  drill,
  currentRef,
  createWorker,
}: DrillPageProps & { readonly drill: Drill; readonly currentRef: string }) {
  const { user } = useSession();
  const [params] = useSearchParams();
  const [round, setRound] = useState(0);
  const [openedAt] = useState(() => Date.now());
  const place = placeInSet(currentRef, params.get('set'));
  const content = readDrill(drill);
  const level = drill.level === null ? null : levelLabel(drill.level);
  const status = drill.progress && progressLabel(drill.progress, openedAt);
  // Someone is speaking in these.
  const quoted = ['interruptions', 'pressure', 'consistency'].includes(content.kind);
  const hints =
    content.kind === 'debugging'
      ? content.hint === null
        ? []
        : [content.hint]
      : 'hints' in content
        ? content.hints
        : [];
  usePageTitle(drill.title);
  if (user === null) return null;

  return (
    <div className="flex max-w-4xl flex-col gap-8">
      <Band>
        <p className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
          <TextLink to={`/drills/${drill.module_id}`}>{drill.module_title}</TextLink>
          <span className="font-semibold">
            {place === null
              ? `Drill ${String(drill.position + 1)} of ${String(drill.module_count)}`
              : `Drill ${String(place.number)} of ${String(place.ids.length)} in this set`}
          </span>
        </p>
        <h1 className="text-3xl">{quoted ? `“${drill.title}”` : drill.title}</h1>
        {/* With no badge before it, the bookmark's own padding would set it in from the edge. */}
        <div className={cx('flex flex-wrap items-center gap-2', !level && !status && '-ml-2')}>
          {level && <Badge tone={level.tone}>{level.name}</Badge>}
          {status && <Badge tone={status.tone}>{status.name}</Badge>}
          <BookmarkButton item={drill} />
        </div>
        <HearClip clipId={drill.prompt_clip} label="Hear it" />
      </Band>
      <div className="flex flex-col gap-4">
        <DrillSetup drill={drill} content={content} />
        <Hints hints={hints} clipId={drill.hint_clip} />
      </div>
      <Answer
        key={round}
        drill={drill}
        content={content}
        place={place}
        owner={user.id}
        onAgain={() => {
          setRound((now) => now + 1);
          window.scrollTo({ top: 0 });
        }}
        {...(createWorker === undefined ? {} : { createWorker })}
      />
      <EarlierAnswers
        item={drill}
        choiceName={(id) =>
          choiceOf(content)?.options.find(({ value }) => value === id)?.label ?? id
        }
      />
    </div>
  );
}

export function DrillPage({ createWorker }: DrillPageProps) {
  const { moduleId = '', itemId = '' } = useParams();
  const drill = useDrill(moduleId, itemId);

  if (drill.isPending) return <Skeleton label="Loading the drill" lines={8} />;
  if (drill.isError) {
    if (isApiError(drill.error) && [404, 422].includes(drill.error.status)) {
      return (
        <div className="flex flex-col gap-6">
          <h1 className="text-3xl">Drill not found</h1>
          <EmptyState
            title="There is no drill at this address"
            action={<ButtonLink to="/drills">See all drills</ButtonLink>}
          >
            <p>It may have been renamed, or the link may be cut short.</p>
          </EmptyState>
        </div>
      );
    }
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-3xl">Drill</h1>
        <ErrorState
          title="The drill could not be loaded"
          error={drill.error}
          onRetry={() => {
            void drill.refetch();
          }}
        />
      </div>
    );
  }
  return (
    <DrillView
      key={drill.data.id}
      drill={drill.data}
      currentRef={itemId}
      {...(createWorker === undefined ? {} : { createWorker })}
    />
  );
}
