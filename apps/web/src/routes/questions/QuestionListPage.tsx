/**
 * One module's questions (/questions/:moduleId): search and filter them, see where you are with
 * each, and start a short set. Filters live in the address.
 */
import { useState } from 'react';
import { useParams, useSearchParams } from 'react-router';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { Pagination } from '../../components/ui/Pagination.tsx';
import { SearchBox } from '../../components/ui/SearchBox.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { useSession } from '../../features/auth/session.ts';
import {
  type ModuleDetail,
  QUESTION_PAGE_SIZE,
  type QuestionFilters,
  type QuestionSummary,
  SHOW,
  isQuestionModule,
  useModuleProgress,
  useQuestionList,
  useQuestionModule,
} from '../../features/questions/api.ts';
import { BookmarkButton } from '../../features/questions/BookmarkButton.tsx';
import {
  SHOW_LABELS,
  aboutModule,
  isDue,
  levelLabel,
  progressLabel,
} from '../../features/questions/labels.ts';
import { questionPath } from '../../features/questions/questionSet.ts';
import { StartSet } from '../../features/questions/StartSet.tsx';
import { useSettings } from '../../features/settings/settings.ts';
import { isApiError } from '../../lib/api/errors.ts';
import { formatDay } from '../../lib/format.ts';
import { usePageTitle } from '../../stores/pageTitle.ts';

type FilterKey = 'level' | 'show' | 'q' | 'page';

function readFilters(params: URLSearchParams): QuestionFilters {
  const page = Number.parseInt(params.get('page') ?? '1', 10);
  return {
    level: params.get('level')?.trim() ? params.get('level') : null,
    show: SHOW.find((item) => item === params.get('show')) ?? null,
    q: params.get('q') ?? '',
    page: Number.isFinite(page) && page >= 1 ? page : 1,
  };
}

function QuestionRow({
  question,
  signedIn,
  timeZone,
}: {
  readonly question: QuestionSummary;
  readonly signedIn: boolean;
  readonly timeZone: string | undefined;
}) {
  const [now] = useState(() => Date.now());
  const { progress } = question;
  const status = progress && progressLabel(progress, now);
  const level = question.level === null ? null : levelLabel(question.level);
  return (
    <li className="grid gap-2 py-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-start sm:gap-6">
      <div className="flex min-w-0 flex-col gap-1">
        <h2 className="text-lg">
          <TextLink to={questionPath(question.id)}>{question.title}</TextLink>
        </h2>
        {progress?.next_review_at != null && !isDue(progress, now) && (
          <p className="text-sm text-graphite">
            Next review: {formatDay(progress.next_review_at, timeZone)}
          </p>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2 sm:justify-end">
        {status && <Badge tone={status.tone}>{status.name}</Badge>}
        {level && <Badge tone={level.tone}>{level.name}</Badge>}
        {signedIn && <BookmarkButton item={question} named />}
      </div>
    </li>
  );
}

function QuestionList({ module }: { readonly module: ModuleDetail }) {
  const { user } = useSession();
  const settings = useSettings().data;
  const [params, setParams] = useSearchParams();
  const filters = readFilters(params);
  const [search, setSearch] = useState(filters.q);
  const questions = useQuestionList(module.id, filters);
  const progress = useModuleProgress();
  const due = progress.data?.find((item) => item.module_id === module.id)?.due ?? 0;
  const filtered = filters.level !== null || filters.show !== null || filters.q !== '';
  usePageTitle(module.title);

  function update(changes: Partial<Record<FilterKey, string>>) {
    setParams((current) => {
      const next = new URLSearchParams(current);
      for (const [key, value] of Object.entries(changes)) {
        if (value === '' || (key === 'page' && value === '1')) next.delete(key);
        else next.set(key, value);
      }
      if (!('page' in changes)) next.delete('page');
      return next;
    });
  }
  const clear = () => {
    setSearch('');
    setParams(new URLSearchParams());
  };

  const data = questions.data;
  const first = data ? (data.page - 1) * data.page_size + 1 : 0;
  const last = data ? Math.min(data.total, first + data.items.length - 1) : 0;
  const levels = module.levels.map(({ level, count }) => ({
    value: level,
    label: `${levelLabel(level).name} (${String(count)})`,
  }));

  return (
    <div className="flex flex-col gap-8">
      <div className="flex max-w-prose flex-col items-start gap-3">
        <TextLink to="/questions" className="text-sm">
          Questions
        </TextLink>
        <h1 className="text-3xl">{module.title}</h1>
        <p>{aboutModule(module)}</p>
        <StartSet module={module.id} level={filters.level} due={due} />
      </div>

      <section aria-labelledby="filters-heading" className="flex flex-col gap-4">
        <h2 id="filters-heading" className="sr-only">
          Find a question
        </h2>
        <SearchBox
          label="Search questions"
          placeholder="Search for a word or idea"
          value={search}
          onChange={setSearch}
          onSearch={(value) => {
            update({ q: value });
          }}
        />
        <div className="grid gap-4 sm:grid-cols-2">
          {levels.length > 0 && (
            <Select
              label="Level"
              required={false}
              options={[{ value: '', label: 'Any level' }, ...levels]}
              value={filters.level ?? ''}
              onChange={(event) => {
                update({ level: event.target.value });
              }}
            />
          )}
          {user !== null && (
            <Select
              label="Show"
              required={false}
              options={[
                { value: '', label: 'All questions' },
                ...SHOW.map((value) => ({ value, label: SHOW_LABELS[value] })),
              ]}
              value={filters.show ?? ''}
              onChange={(event) => {
                update({ show: event.target.value });
              }}
            />
          )}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p role="status" className="font-semibold">
            {data === undefined
              ? ''
              : data.total === 0
                ? 'No questions match.'
                : `Showing ${String(first)} to ${String(last)} of ${String(data.total)} questions`}
          </p>
          {filtered && (
            <Button variant="ghost" size="sm" onClick={clear}>
              Clear search and filters
            </Button>
          )}
        </div>
      </section>

      {questions.isPending ? (
        <Skeleton label="Loading questions" lines={6} />
      ) : questions.isError ? (
        <ErrorState
          title="The questions could not be loaded"
          error={questions.error}
          onRetry={() => {
            void questions.refetch();
          }}
        />
      ) : questions.data.items.length === 0 ? (
        <EmptyState
          title={filters.show === 'due' ? 'Nothing is due for review' : 'No questions match'}
        >
          <p>
            {filters.show === 'due'
              ? 'Questions you have answered come back here when it is time to try them again.'
              : filters.show === 'bookmarked'
                ? 'Use the Bookmark button on a question to keep it here.'
                : 'Try other words, or fewer filters.'}
          </p>
        </EmptyState>
      ) : (
        <>
          <ul
            aria-label="Questions"
            className="flex flex-col divide-y divide-rule border-y border-rule"
          >
            {questions.data.items.map((question) => (
              <QuestionRow
                key={question.id}
                question={question}
                signedIn={user !== null}
                timeZone={settings?.timezone}
              />
            ))}
          </ul>
          <Pagination
            label="Question pages"
            page={questions.data.page}
            pageSize={QUESTION_PAGE_SIZE}
            total={questions.data.total}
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

export function QuestionListPage() {
  const { moduleId = '' } = useParams();
  const module = useQuestionModule(moduleId);

  if (module.isPending) return <Skeleton label="Loading the questions" lines={8} />;
  const missing =
    module.isError && isApiError(module.error) && [404, 422].includes(module.error.status);
  if (missing || (module.isSuccess && !isQuestionModule(module.data))) {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-3xl">Questions not found</h1>
        <EmptyState
          title="There are no questions at this address"
          action={<ButtonLink to="/questions">See all questions</ButtonLink>}
        >
          <p>The link may be cut short.</p>
        </EmptyState>
      </div>
    );
  }
  if (module.isError) {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-3xl">Questions</h1>
        <ErrorState
          title="The questions could not be loaded"
          error={module.error}
          onRetry={() => {
            void module.refetch();
          }}
        />
      </div>
    );
  }
  return <QuestionList key={module.data.id} module={module.data} />;
}
