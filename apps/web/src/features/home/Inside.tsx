/**
 * What is on the site: how much of each, and sheets that open the real thing (the first problems,
 * the question sets, the drills and the course). The numbers are counted from the content, never
 * written in.
 */
import type { ReactNode } from 'react';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { ButtonLink } from '../../components/ui/Link.tsx';
import { ProgressBar } from '../../components/ui/ProgressBar.tsx';
import { Sheet, SheetRow } from '../../components/ui/Sheet.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { Tabs } from '../../components/ui/Tabs.tsx';
import { formatMinutes } from '../../lib/format.ts';
import { isDrillModule } from '../drills/api.ts';
import { ALL_PROBLEMS, count } from './counts.ts';
import { Numbers } from './Numbers.tsx';
import { useLessons } from '../learn/api.ts';
import { lessonPath, shortTitle } from '../learn/labels.ts';
import { useProblems } from '../practice/api.ts';
import { difficultyLabel } from '../practice/labels.ts';
import {
  type ModuleSummary,
  isQuestionModule,
  useModuleProgress,
  useModules,
} from '../questions/api.ts';

const ROWS = 7;

function More({ to, children }: { readonly to: string; readonly children: ReactNode }) {
  return (
    <ButtonLink to={to} variant="secondary" size="sm" className="mt-4">
      {children}
    </ButtonLink>
  );
}

/** One tab: the rows, or what is shown while they load and when they cannot be. */
function Loaded<T>({
  query,
  children,
}: {
  readonly query: {
    readonly data: T | undefined;
    readonly isError: boolean;
    readonly error: Error | null;
    readonly refetch: () => unknown;
  };
  readonly children: (data: T) => ReactNode;
}) {
  if (query.data !== undefined) return children(query.data);
  if (query.isError) {
    return (
      <ErrorState
        title="This list could not be loaded"
        error={query.error}
        headingLevel={3}
        onRetry={() => {
          void query.refetch();
        }}
      />
    );
  }
  return <Skeleton label="Loading the list" lines={ROWS} />;
}

function Modules({
  root,
  many,
  belongs,
}: {
  readonly root: string;
  readonly many: string;
  readonly belongs: (module: ModuleSummary) => boolean;
}) {
  const modules = useModules(belongs);
  const progress = useModuleProgress();
  const answered = new Map(progress.data?.map((item) => [item.module_id, item.answered]));
  return (
    <Loaded query={modules}>
      {(found) => (
        <>
          <Sheet>
            {found.slice(0, ROWS).map(({ id, title, item_count }) => {
              const done = answered.get(id) ?? 0;
              return (
                <SheetRow
                  key={id}
                  to={`${root}/${id}`}
                  title={title}
                  end={
                    done > 0 ? (
                      <>
                        <div className="w-28">
                          <ProgressBar value={done} max={item_count} label={`${title} answered`} />
                        </div>
                        {done} of {item_count}
                      </>
                    ) : (
                      `${String(item_count)} ${many}`
                    )
                  }
                />
              );
            })}
          </Sheet>
          <More to={root}>
            All {count(found)} {many}
          </More>
        </>
      )}
    </Loaded>
  );
}

function Problems() {
  const problems = useProblems(ALL_PROBLEMS);
  return (
    <Loaded query={problems}>
      {({ items, total }) => (
        <>
          <Sheet>
            {items.slice(0, ROWS).map((problem) => (
              <SheetRow
                key={problem.id}
                to={`/practice/${problem.id}/setup`}
                title={problem.title}
                end={
                  <>
                    <span className="first-letter:uppercase">{problem.topic}</span>
                    <span>{difficultyLabel(problem.difficulty).name}</span>
                  </>
                }
              />
            ))}
          </Sheet>
          <More to="/practice">All {total} problems</More>
        </>
      )}
    </Loaded>
  );
}

function Course() {
  const lessons = useLessons();
  return (
    <Loaded query={lessons}>
      {(found) => (
        <>
          <Sheet ordered>
            {found
              .filter((lesson) => lesson.module_kind === 'course')
              .slice(0, ROWS)
              .map((lesson, at) => (
                <SheetRow
                  key={lesson.id}
                  to={lessonPath(lesson)}
                  title={shortTitle(lesson)}
                  start={
                    <span aria-hidden="true" className="w-5 text-graphite tabular-nums">
                      {at + 1}
                    </span>
                  }
                  end={formatMinutes(lesson.duration_ms)}
                />
              ))}
          </Sheet>
          <More to="/learn">All {found.length} lessons</More>
        </>
      )}
    </Loaded>
  );
}

export function Inside() {
  return (
    <div className="flex flex-col gap-8">
      <Numbers />
      <Tabs
        label="What you can practise"
        items={[
          { id: 'problems', label: 'Problems', content: <Problems /> },
          {
            id: 'questions',
            label: 'Questions',
            content: <Modules root="/questions" many="questions" belongs={isQuestionModule} />,
          },
          {
            id: 'drills',
            label: 'Drills',
            content: <Modules root="/drills" many="drills" belongs={isDrillModule} />,
          },
          { id: 'course', label: 'The course', content: <Course /> },
        ]}
      />
    </div>
  );
}
