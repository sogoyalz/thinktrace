/**
 * The problem catalog (/practice): search and filter the problems, see how long each one
 * usually takes and, when signed in, how far you got with it. Filters live in the address, so
 * a filtered list can be bookmarked and the Back button works.
 */
import { useState } from 'react';
import { useSearchParams } from 'react-router';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { Pagination } from '../../components/ui/Pagination.tsx';
import { SearchBox } from '../../components/ui/SearchBox.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import {
  type Difficulty,
  PROBLEM_PAGE_SIZE,
  type PracticeMode,
  type ProblemFilters,
  type ProblemSummary,
  useProblems,
} from '../../features/practice/api.ts';
import { MODE_LABELS, PROGRESS_LABELS, difficultyLabel } from '../../features/practice/labels.ts';

const DIFFICULTIES: readonly Difficulty[] = ['easy', 'medium', 'hard'];
const MODES: readonly PracticeMode[] = ['practice', 'explain_only', 'debug'];

type FilterKey = 'topic' | 'difficulty' | 'mode' | 'q' | 'page';

function oneOf<T extends string>(value: string | null, allowed: readonly T[]): T | null {
  return allowed.find((item) => item === value) ?? null;
}

function readFilters(params: URLSearchParams): ProblemFilters {
  const page = Number.parseInt(params.get('page') ?? '1', 10);
  return {
    topic: params.get('topic')?.trim() ? params.get('topic') : null,
    difficulty: oneOf(params.get('difficulty'), DIFFICULTIES),
    mode: oneOf(params.get('mode'), MODES),
    q: params.get('q') ?? '',
    page: Number.isFinite(page) && page >= 1 ? page : 1,
  };
}

function ProblemRow({ problem }: { readonly problem: ProblemSummary }) {
  const difficulty = difficultyLabel(problem.difficulty);
  const progress = problem.progress;
  const others = problem.topics.filter((topic) => topic !== problem.topic);
  return (
    <li className="grid gap-3 py-5 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-start sm:gap-6">
      <div className="flex min-w-0 flex-col gap-1.5">
        <h2 className="text-xl">
          <TextLink to={`/practice/${problem.id}/setup`}>{problem.title}</TextLink>
        </h2>
        <p className="text-graphite">
          {problem.topic}
          {others.length > 0 && <span>. Also: {others.join(', ')}</span>}
        </p>
        {problem.modes.includes('debug') && (
          <p className="text-sm text-graphite">Has a debugging version.</p>
        )}
        {progress?.active_session_id && (
          <p className="text-sm">
            <TextLink to={`/practice/session/${progress.active_session_id}`}>
              Continue your session
            </TextLink>
          </p>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2 sm:justify-end">
        {progress && (
          <Badge tone={PROGRESS_LABELS[progress.status].tone}>
            {PROGRESS_LABELS[progress.status].name}
          </Badge>
        )}
        <Badge tone={difficulty.tone}>{difficulty.name}</Badge>
        <span className="text-sm whitespace-nowrap text-graphite">
          About {problem.estimated_minutes} min
        </span>
      </div>
    </li>
  );
}

export function PracticeCatalogPage() {
  const [params, setParams] = useSearchParams();
  const filters = readFilters(params);
  const [search, setSearch] = useState(filters.q);
  const problems = useProblems(filters);
  const filtered =
    filters.topic !== null || filters.difficulty !== null || filters.mode !== null || filters.q;

  function update(changes: Partial<Record<FilterKey, string | null>>) {
    setParams((current) => {
      const next = new URLSearchParams(current);
      for (const [key, value] of Object.entries(changes)) {
        if (value === null || value === '' || (key === 'page' && value === '1')) next.delete(key);
        else next.set(key, value);
      }
      if (!('page' in changes)) next.delete('page');
      return next;
    });
  }

  const data = problems.data;
  const topicOptions = [
    { value: '', label: 'All topics' },
    ...(data?.topics ?? []).map((topic) => ({ value: topic, label: topic })),
  ];
  if (filters.topic !== null && !data?.topics.includes(filters.topic)) {
    topicOptions.push({ value: filters.topic, label: filters.topic });
  }
  const first = data ? (data.page - 1) * data.page_size + 1 : 0;
  const last = data ? Math.min(data.total, first + data.items.length - 1) : 0;

  return (
    <div className="flex flex-col gap-8">
      <div className="flex max-w-prose flex-col gap-2">
        <h1 className="text-3xl">Practice problems</h1>
        <p>
          Solve a coding problem while you explain your thinking. Your code runs here in your
          browser, and the session is saved as you go.
        </p>
        <p>
          For a full mock interview, with an interviewer who responds to what you do, use the{' '}
          <TextLink to="/simulator">interview simulator</TextLink>.
        </p>
      </div>

      <section aria-labelledby="filters-heading" className="flex flex-col gap-4">
        <h2 id="filters-heading" className="sr-only">
          Find a problem
        </h2>
        <SearchBox
          label="Search problems"
          placeholder="Search by name or idea, such as “pairs” or “graph”"
          value={search}
          onChange={setSearch}
          onSearch={(value) => {
            update({ q: value });
          }}
        />
        <div className="grid gap-4 sm:grid-cols-3">
          <Select
            label="Topic"
            required={false}
            options={topicOptions}
            value={filters.topic ?? ''}
            onChange={(event) => {
              update({ topic: event.target.value });
            }}
          />
          <Select
            label="Difficulty"
            required={false}
            options={[
              { value: '', label: 'Any difficulty' },
              ...DIFFICULTIES.map((value) => ({ value, label: difficultyLabel(value).name })),
            ]}
            value={filters.difficulty ?? ''}
            onChange={(event) => {
              update({ difficulty: event.target.value });
            }}
          />
          <Select
            label="Way to practise"
            required={false}
            options={[
              { value: '', label: 'Any way' },
              ...MODES.map((value) => ({ value, label: MODE_LABELS[value].name })),
            ]}
            value={filters.mode ?? ''}
            onChange={(event) => {
              update({ mode: event.target.value });
            }}
          />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p role="status" className="font-semibold">
            {data === undefined
              ? ''
              : data.total === 0
                ? 'No problems match.'
                : `Showing ${String(first)} to ${String(last)} of ${String(data.total)} problems`}
          </p>
          {filtered && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setSearch('');
                setParams(new URLSearchParams());
              }}
            >
              Clear search and filters
            </Button>
          )}
        </div>
      </section>

      {problems.isPending ? (
        <Skeleton label="Loading problems" lines={6} />
      ) : problems.isError ? (
        <ErrorState
          title="The problems could not be loaded"
          error={problems.error}
          onRetry={() => {
            void problems.refetch();
          }}
        />
      ) : data === undefined || data.items.length === 0 ? (
        <EmptyState
          title="No problems match"
          action={
            filtered ? (
              <Button
                variant="secondary"
                onClick={() => {
                  setSearch('');
                  setParams(new URLSearchParams());
                }}
              >
                Clear search and filters
              </Button>
            ) : undefined
          }
        >
          <p>
            {filtered
              ? 'Try other words, or fewer filters.'
              : 'There are no problems to practise yet.'}
          </p>
        </EmptyState>
      ) : (
        <>
          <ul
            aria-label="Problems"
            className="flex flex-col divide-y divide-rule border-y border-rule"
          >
            {data.items.map((problem) => (
              <ProblemRow key={problem.id} problem={problem} />
            ))}
          </ul>
          <Pagination
            label="Problem pages"
            page={data.page}
            pageSize={PROBLEM_PAGE_SIZE}
            total={data.total}
            onPageChange={(page) => {
              update({ page: String(page) });
              window.scrollTo({ top: 0 });
            }}
          />
        </>
      )}
    </div>
  );
}
