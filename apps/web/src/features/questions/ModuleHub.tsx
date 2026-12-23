/** Every module in an area, in sections, with the learner's progress in each. */
import { Badge } from '../../components/ui/Badge.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { GlyphTile } from '../../components/ui/Glyph.tsx';
import { ProgressBar } from '../../components/ui/ProgressBar.tsx';
import { Sheet, SheetRow } from '../../components/ui/Sheet.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { type ModuleProgress, type ModuleSummary, useModuleProgress, useModules } from './api.ts';
import type { StudyArea } from './area.ts';
import { moduleGlyph } from './glyph.ts';

function ModuleRow({
  area,
  module,
  progress,
}: {
  readonly area: StudyArea;
  readonly module: ModuleSummary;
  readonly progress: ModuleProgress | undefined;
}) {
  const answered = progress?.answered ?? 0;
  return (
    <SheetRow
      to={`${area.root}/${module.id}`}
      title={module.title}
      level={3}
      start={<GlyphTile name={moduleGlyph(module.id)} />}
      about={<p className="text-sm text-graphite">{area.about(module)}</p>}
      end={
        <>
          {progress && progress.due > 0 && <Badge tone="mark">{progress.due} due for review</Badge>}
          {answered > 0 && (
            <div className="w-28">
              <ProgressBar
                value={answered}
                max={module.item_count}
                label={`${module.title} answered`}
              />
            </div>
          )}
          <span className="sm:min-w-24 sm:text-right">
            {answered > 0
              ? `${String(answered)} of ${String(module.item_count)} answered`
              : `${String(module.item_count)} ${area.many}`}
          </span>
        </>
      }
    />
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
            <h2 className="text-2xl">{title}</h2>
            <p className="-mt-2 mb-1 max-w-prose text-graphite">{about}</p>
            <Sheet>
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
            </Sheet>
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
