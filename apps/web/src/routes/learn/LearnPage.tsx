/**
 * The Learn hub (/learn): the course's chapters in order, the AlgoHear lessons, and the example
 * interviews, where every problem is told three ways. The open section is in the address.
 */
import { useState } from 'react';
import { useSearchParams } from 'react-router';
import { Button } from '../../components/ui/Button.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { RowLink, TextLink } from '../../components/ui/Link.tsx';
import { PageHeader } from '../../components/ui/PageHeader.tsx';
import { SearchBox } from '../../components/ui/SearchBox.tsx';
import { Sheet, SheetRow } from '../../components/ui/Sheet.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { LIST } from '../../components/ui/styles.ts';
import { Tabs } from '../../components/ui/Tabs.tsx';
import { type LessonKind, type LessonSummary, useLessons } from '../../features/learn/api.ts';
import {
  INTERVIEW_VERSIONS,
  type InterviewVersion,
  SECTION_NAMES,
  interviewVersion,
  lessonPath,
  placeLabel,
  shortTitle,
} from '../../features/learn/labels.ts';
import { formatMinutes } from '../../lib/format.ts';

const KINDS: readonly LessonKind[] = ['course', 'algohear', 'interviews'];
const VERSIONS: readonly InterviewVersion[] = ['strong', 'recovery', 'weak'];
const MAX_STARTED = 3;

/** How long it takes and, once started, how far the learner got. */
function LessonMeta({ lesson }: { readonly lesson: LessonSummary }) {
  const place = placeLabel(lesson);
  return (
    <span className="flex flex-wrap items-center gap-x-3 text-sm text-graphite">
      {formatMinutes(lesson.duration_ms)}
      {place && (
        <span className={place.done ? 'inline-flex items-center gap-1 text-ok' : 'text-pen'}>
          {place.done && <Icon name="check" size={16} />}
          {place.text}
        </span>
      )}
    </span>
  );
}

function CompleteCount({ lessons }: { readonly lessons: readonly LessonSummary[] }) {
  if (!lessons.some((lesson) => lesson.progress)) return null;
  const done = lessons.filter((lesson) => lesson.progress?.completed_at != null).length;
  return (
    <p className="text-graphite">
      {done} of {lessons.length} complete
    </p>
  );
}

function CourseSection({ lessons }: { readonly lessons: readonly LessonSummary[] }) {
  return (
    <div className="flex flex-col gap-5">
      <p className="max-w-prose">
        Sixteen short chapters on explaining your thinking, from the first question to the closing
        summary. Each one shows a weak and a strong example, then gives you an exercise.
      </p>
      <CompleteCount lessons={lessons} />
      <Sheet ordered>
        {lessons.map((lesson, at) => (
          <SheetRow
            key={lesson.id}
            to={lessonPath(lesson)}
            title={shortTitle(lesson)}
            start={
              <span
                aria-hidden="true"
                className="inline-flex size-9 shrink-0 items-center justify-center rounded-full bg-pen-soft font-semibold text-pen tabular-nums"
              >
                {at + 1}
              </span>
            }
            end={<LessonMeta lesson={lesson} />}
          />
        ))}
      </Sheet>
    </div>
  );
}

function AlgoHearSection({ lessons }: { readonly lessons: readonly LessonSummary[] }) {
  const sorted = lessons.toSorted((a, b) => shortTitle(a).localeCompare(shortTitle(b)));
  return (
    <div className="flex flex-col gap-5">
      <p className="max-w-prose">
        One idea at a time, explained the way you would say it in an interview: what it is, when to
        use it, what it costs and the mistake to avoid.
      </p>
      <CompleteCount lessons={lessons} />
      <ul className="grid gap-x-10 rounded-panel border border-rule bg-surface px-6 py-3 sm:grid-cols-2 lg:grid-cols-3">
        {sorted.map((lesson) => (
          <li
            key={lesson.id}
            className="relative -mx-3 flex flex-col gap-0.5 rounded-control px-3 py-2.5 hover:bg-pen-soft/60"
          >
            <RowLink to={lessonPath(lesson)}>{shortTitle(lesson)}</RowLink>
            <LessonMeta lesson={lesson} />
          </li>
        ))}
      </ul>
    </div>
  );
}

interface ProblemRow {
  readonly id: string;
  readonly title: string;
  readonly versions: Partial<Record<InterviewVersion, LessonSummary>>;
}

/** The interviews as one row for each problem, with its three versions. */
function byProblem(lessons: readonly LessonSummary[]): ProblemRow[] {
  const rows = new Map<string, ProblemRow>();
  for (const lesson of lessons) {
    const version = interviewVersion(lesson.category);
    if (version === null) continue;
    const id = lesson.problem_id ?? lesson.id;
    const row = rows.get(id) ?? { id, title: lesson.problem_title ?? lesson.title, versions: {} };
    rows.set(id, { ...row, versions: { ...row.versions, [version]: lesson } });
  }
  return [...rows.values()].sort((a, b) => a.title.localeCompare(b.title));
}

function InterviewsSection({ lessons }: { readonly lessons: readonly LessonSummary[] }) {
  const [search, setSearch] = useState('');
  const rows = byProblem(lessons);
  const words = search.trim().toLowerCase();
  const shown = rows.filter((row) => row.title.toLowerCase().includes(words));
  return (
    <div className="flex flex-col gap-5">
      <p className="max-w-prose">
        Each problem is told three ways: a strong answer, one that goes wrong and recovers, and one
        where the explanation lets the code down. Open two and compare them.
      </p>
      <p>
        Some can also be <TextLink to="/demos">replayed with their code and tests</TextLink>.
      </p>
      <CompleteCount lessons={lessons} />
      <SearchBox
        label="Search interviews by problem"
        placeholder="Search by problem, such as “pair”"
        value={search}
        onChange={setSearch}
        onSearch={setSearch}
        className="max-w-xl"
      />
      <p role="status" className="sr-only">
        {words === '' ? '' : `${String(shown.length)} of ${String(rows.length)} problems match`}
      </p>
      {shown.length === 0 ? (
        <EmptyState
          title="No problems match"
          headingLevel={3}
          action={
            <Button
              variant="secondary"
              onClick={() => {
                setSearch('');
              }}
            >
              Clear the search
            </Button>
          }
        >
          <p>Search for a word in the problem’s name.</p>
        </EmptyState>
      ) : (
        <ul aria-label="Problems" className={LIST}>
          {shown.map((row) => (
            <li
              key={row.id}
              className="grid gap-x-6 gap-y-3 px-4 py-4 sm:grid-cols-3 sm:px-5 lg:grid-cols-4"
            >
              <h2 className="text-base sm:col-span-3 lg:col-span-1">{row.title}</h2>
              {VERSIONS.map((version) => {
                const lesson = row.versions[version];
                return (
                  lesson && (
                    <div key={version} className="flex flex-col gap-0.5">
                      <TextLink to={lessonPath(lesson)}>
                        {INTERVIEW_VERSIONS[version]}{' '}
                        <span className="sr-only">for {row.title}</span>
                      </TextLink>
                      <LessonMeta lesson={lesson} />
                    </div>
                  )
                );
              })}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** Lessons begun and not finished, most recent first. */
function Started({ lessons }: { readonly lessons: readonly LessonSummary[] }) {
  const started = lessons
    .flatMap((lesson) =>
      lesson.progress?.completed_at === null ? [{ lesson, at: lesson.progress.updated_at }] : [],
    )
    .sort((a, b) => Date.parse(b.at) - Date.parse(a.at))
    .slice(0, MAX_STARTED);
  if (started.length === 0) return null;
  return (
    <section
      aria-labelledby="started-heading"
      className="flex flex-col gap-3 rounded-panel bg-pen-soft p-5"
    >
      <h2 id="started-heading" className="text-xl">
        Carry on where you left off
      </h2>
      <ul className="flex flex-col gap-2">
        {started.map(({ lesson }) => (
          <li key={lesson.id} className="flex flex-wrap items-baseline gap-x-3">
            <TextLink to={lessonPath(lesson)} className="font-semibold">
              {shortTitle(lesson)}
            </TextLink>
            <span className="text-sm">{placeLabel(lesson)?.text}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function LearnPage() {
  const [params, setParams] = useSearchParams();
  const lessons = useLessons();
  const show = KINDS.find((kind) => kind === params.get('show')) ?? 'course';
  const of = (kind: LessonKind) => (lessons.data ?? []).filter((item) => item.module_kind === kind);

  return (
    <div className="flex flex-col gap-8">
      <PageHeader title="Learn" art="voice">
        <p>
          Hear and read how a clear explanation sounds before you give your own. Every lesson has
          its full words on the page.
        </p>
      </PageHeader>
      {lessons.isPending ? (
        <Skeleton label="Loading the lessons" lines={8} />
      ) : lessons.isError ? (
        <ErrorState
          title="The lessons could not be loaded"
          error={lessons.error}
          onRetry={() => {
            void lessons.refetch();
          }}
        />
      ) : (
        <>
          <Started lessons={lessons.data} />
          <Tabs
            label="Kinds of lesson"
            selectedId={show}
            onSelect={(id) => {
              setParams(id === 'course' ? {} : { show: id }, {
                replace: true,
                preventScrollReset: true,
              });
            }}
            items={[
              {
                id: 'course',
                label: SECTION_NAMES.course,
                content: <CourseSection lessons={of('course')} />,
              },
              {
                id: 'algohear',
                label: SECTION_NAMES.algohear,
                content: <AlgoHearSection lessons={of('algohear')} />,
              },
              {
                id: 'interviews',
                label: SECTION_NAMES.interviews,
                content: <InterviewsSection lessons={of('interviews')} />,
              },
            ]}
          />
        </>
      )}
    </div>
  );
}
