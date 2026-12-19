/** Every module in an area, in sections, with the learner's progress in each. */
import { Badge } from '../../components/ui/Badge.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { RowLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { LIST, ROW } from '../../components/ui/styles.ts';
import { cx } from '../../lib/cx.ts';
import { type ModuleProgress, type ModuleSummary, useModuleProgress, useModules } from './api.ts';
import type { StudyArea } from './area.ts';

function ModuleRow({
  area,
  module,
  progress,
}: {
  readonly area: StudyArea;
  readonly module: ModuleSummary;
  readonly progress: ModuleProgress | undefined;
}) {
  return (
    <li
      className={cx(ROW, 'grid gap-2 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center sm:gap-6')}
    >
      <div className="flex min-w-0 flex-col gap-0.5">
        <h3 className="text-base">
          <RowLink to={`${area.root}/${module.id}`}>{module.title}</RowLink>
        </h3>
        <p className="text-sm text-graphite">{area.about(module)}</p>
      </div>
      <p className="flex flex-wrap items-center gap-2 text-sm text-graphite tabular-nums sm:justify-end">
        {progress && progress.due > 0 && <Badge tone="mark">{progress.due} due for review</Badge>}
        <span>
          {progress && progress.answered > 0
            ? `${String(progress.answered)} of ${String(module.item_count)} answered`
            : `${String(module.item_count)} ${area.many}`}
        </span>
      </p>
    </li>
  );
}

export function ModuleHub({ area }: { readonly area: StudyArea }) {
  const modules = useModules(area.belongs);
  const progress = useModuleProgress();
  const mine = new Map((progress.data ?? []).map((item) => [item.module_id, item]));

  return (
    <>
      {modules.isPending ? (
        <Skeleton label={`Loading the ${area.many}`} lines={8} />
      ) : modules.isError ? (
        <ErrorState
          title={`The ${area.many} could not be loaded`}
          error={modules.error}
          onRetry={() => {
            void modules.refetch();
          }}
        />
      ) : (
        area.sections.map(({ title, about, kinds }) => (
          <section key={title} aria-label={title} className="flex flex-col gap-3">
            <h2 className="text-xl">{title}</h2>
            <p className="-mt-2 mb-1 max-w-prose text-graphite">{about}</p>
            <ul className={LIST}>
              {modules.data
                .filter((module) => kinds.includes(module.kind))
                .map((module) => (
                  <ModuleRow
                    key={module.id}
                    area={area}
                    module={module}
                    progress={mine.get(module.id)}
                  />
                ))}
            </ul>
          </section>
        ))
      )}
      {progress.isError && (
        <p role="status" className="text-graphite">
          Your progress could not be loaded, so it is not shown here.
        </p>
      )}
    </>
  );
}
