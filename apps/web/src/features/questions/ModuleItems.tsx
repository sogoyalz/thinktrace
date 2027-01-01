/**
 * One module's questions or drills: search and filter them, see where you are with
 * each, and start a short set. Filters live in the address.
 */
import { useState } from 'react';
import { useParams, useSearchParams } from 'react-router';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { ButtonLink, RowLink } from '../../components/ui/Link.tsx';
import { PageHeader } from '../../components/ui/PageHeader.tsx';
import { LIST, ROW, ROW_EXTRA } from '../../components/ui/styles.ts';
import { cx } from '../../lib/cx.ts';
import { Pagination } from '../../components/ui/Pagination.tsx';
import { SearchBox } from '../../components/ui/SearchBox.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { useSession } from '../auth/session.ts';
import {
  type ModuleDetail,
  QUESTION_PAGE_SIZE,
  type QuestionFilters,
  type ItemSummary,
  SHOW,
  useModuleProgress,
  useQuestionList,
  useQuestionModule,
} from './api.ts';
import { BookmarkButton } from './BookmarkButton.tsx';
import { SHOW_LABELS, isDue, levelLabel, progressLabel } from './labels.ts';
import type { StudyArea } from './area.ts';
import { StartSet } from './StartSet.tsx';
import { useSettings } from '../settings/settings.ts';
import { isApiError } from '../../lib/api/errors.ts';
import { formatDay } from '../../lib/format.ts';
import { useLastPage } from '../../lib/useLastPage.ts';
import { usePageTitle } from '../../stores/pageTitle.ts';
import { useSearchText } from '../../lib/useSearchText.ts';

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

function ItemRow({
  area,
  item,
  signedIn,
  timeZone,
}: {
  readonly area: StudyArea;
  readonly item: ItemSummary;
  readonly signedIn: boolean;
  readonly timeZone: string | undefined;
}) {
  const [now] = useState(() => Date.now());
  const { progress } = item;
  const status = progress && progressLabel(progress, now);
  const level = item.level === null ? null : levelLabel(item.level);
  return (
    <li
      className={cx(
        ROW,
        'grid gap-2 py-3 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center sm:gap-6',
      )}
    >
      <div className="flex min-w-0 flex-col gap-1">
        <h2 className="text-base">
          <RowLink to={area.path(item)}>{item.title}</RowLink>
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
        {signedIn && (
          <span className={ROW_EXTRA}>
            <BookmarkButton item={item} named />
          </span>
        )}
      </div>
    </li>
  );
}

function ItemList({ area, module }: { readonly area: StudyArea; readonly module: ModuleDetail }) {
  const { user } = useSession();
  const settings = useSettings().data;
  const [params, setParams] = useSearchParams();
  const filters = readFilters(params);
  const [search, setSearch] = useSearchText(filters.q);
  const items = useQuestionList(module.id, filters);
  const progress = useModuleProgress();
  const due = progress.data?.find((item) => item.module_id === module.id)?.due ?? 0;
  const filtered = filters.level !== null || filters.show !== null || filters.q !== '';
  usePageTitle(module.title);

  function update(changes: Partial<Record<FilterKey, string>>, replace = false) {
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        for (const [key, value] of Object.entries(changes)) {
          if (value === '' || (key === 'page' && value === '1')) next.delete(key);
          else next.set(key, value);
        }
        if (!('page' in changes)) next.delete('page');
        return next;
      },
      { replace },
    );
  }
  useLastPage(items.data, (page) => {
    update({ page: String(page) }, true);
  });
  const clear = () => {
    setSearch('');
    setParams(new URLSearchParams());
  };

  const data = items.data;
  const first = data ? (data.page - 1) * data.page_size + 1 : 0;
  const last = data ? Math.min(data.total, first + data.items.length - 1) : 0;
  const levels = module.levels.map(({ level, count }) => ({
    value: level,
    label: `${levelLabel(level).name} (${String(count)})`,
  }));

  return (
    <div className="flex flex-col gap-8">
      <PageHeader
        title={module.title}
        parent={{ to: area.root, label: area.name }}
        actions={<StartSet area={area} module={module.id} level={filters.level} due={due} />}
      >
        <p>{area.about(module)}</p>
      </PageHeader>

      <section aria-labelledby="filters-heading" className="flex flex-col gap-4">
        <h2 id="filters-heading" className="sr-only">
          Find a {area.one}
        </h2>
        <div className="grid grid-cols-2 items-end gap-3 lg:grid-cols-[minmax(0,2fr)_1fr_1fr]">
          <div className="col-span-2 lg:col-span-1">
            <SearchBox
              label={`Search ${area.many}`}
              value={search}
              onChange={setSearch}
              onSearch={(value) => {
                update({ q: value });
              }}
            />
          </div>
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
                { value: '', label: `All ${area.many}` },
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
          <p role="status" className="text-sm text-graphite">
            {data === undefined
              ? ''
              : data.total === 0
                ? `No ${area.many} match.`
                : `Showing ${String(first)} to ${String(last)} of ${String(data.total)} ${area.many}`}
          </p>
          {filtered && (
            <Button variant="ghost" size="sm" onClick={clear}>
              Clear search and filters
            </Button>
          )}
        </div>
      </section>

      {items.isPending ? (
        <Skeleton label={`Loading ${area.many}`} lines={6} />
      ) : items.isError ? (
        <ErrorState
          title={`The ${area.many} could not be loaded`}
          error={items.error}
          onRetry={() => {
            void items.refetch();
          }}
        />
      ) : items.data.items.length === 0 ? (
        <EmptyState
          title={filters.show === 'due' ? 'Nothing is due for review' : `No ${area.many} match`}
        >
          <p>
            {filters.show === 'due'
              ? `${area.name} you have answered come back here when it is time to try them again.`
              : filters.show === 'bookmarked'
                ? `Use the Bookmark button on a ${area.one} to keep it here.`
                : 'Try other words, or fewer filters.'}
          </p>
        </EmptyState>
      ) : (
        <>
          <ul aria-label={area.name} className={LIST}>
            {items.data.items.map((item) => (
              <ItemRow
                key={item.id}
                area={area}
                item={item}
                signedIn={user !== null}
                timeZone={settings?.timezone}
              />
            ))}
          </ul>
          <Pagination
            label={`${area.name} pages`}
            page={items.data.page}
            pageSize={QUESTION_PAGE_SIZE}
            total={items.data.total}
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

export function ModuleItems({ area }: { readonly area: StudyArea }) {
  const { moduleId = '' } = useParams();
  const module = useQuestionModule(moduleId);

  if (module.isPending) return <Skeleton label={`Loading the ${area.many}`} lines={8} />;
  const missing =
    module.isError && isApiError(module.error) && [404, 422].includes(module.error.status);
  if (missing || (module.isSuccess && !area.belongs(module.data))) {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-3xl">{area.name} not found</h1>
        <EmptyState
          title={`There are no ${area.many} at this address`}
          action={<ButtonLink to={area.root}>See all {area.many}</ButtonLink>}
        >
          <p>The link may be cut short.</p>
        </EmptyState>
      </div>
    );
  }
  if (module.isError) {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-3xl">{area.name}</h1>
        <ErrorState
          title={`The ${area.many} could not be loaded`}
          error={module.error}
          onRetry={() => {
            void module.refetch();
          }}
        />
      </div>
    );
  }
  return <ItemList key={module.data.id} area={area} module={module.data} />;
}
