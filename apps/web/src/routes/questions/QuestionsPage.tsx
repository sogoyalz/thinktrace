/** The question hub (/questions): every question module, with the learner's progress in each. */
import { Badge } from '../../components/ui/Badge.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import {
  type ModuleProgress,
  type ModuleSummary,
  type QuestionKind,
  useModuleProgress,
  useQuestionModules,
} from '../../features/questions/api.ts';
import { SECTIONS, aboutModule } from '../../features/questions/labels.ts';
import { StartSet } from '../../features/questions/StartSet.tsx';

function ModuleRow({
  module,
  progress,
}: {
  readonly module: ModuleSummary;
  readonly progress: ModuleProgress | undefined;
}) {
  return (
    <li className="grid gap-2 border-t border-rule py-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-start sm:gap-6">
      <div className="flex min-w-0 flex-col gap-1">
        <h3 className="text-lg">
          <TextLink to={`/questions/${module.id}`}>{module.title}</TextLink>
        </h3>
        <p className="text-graphite">{aboutModule(module)}</p>
      </div>
      <p className="flex flex-wrap items-center gap-2 text-sm text-graphite sm:justify-end">
        {progress && progress.due > 0 && <Badge tone="mark">{progress.due} due for review</Badge>}
        <span>
          {progress && progress.answered > 0
            ? `${String(progress.answered)} of ${String(module.item_count)} answered`
            : `${String(module.item_count)} questions`}
        </span>
      </p>
    </li>
  );
}

export function QuestionsPage() {
  const modules = useQuestionModules();
  const progress = useModuleProgress();
  const mine = new Map((progress.data ?? []).map((item) => [item.module_id, item]));
  const due = (modules.data ?? []).reduce(
    (total, module) => total + (mine.get(module.id)?.due ?? 0),
    0,
  );

  return (
    <div className="flex flex-col gap-10">
      <div className="flex max-w-prose flex-col gap-4">
        <h1 className="text-3xl">Questions</h1>
        <p>
          Answer an interview question out loud or in writing, then check it against the key points.
          Questions come back for review after a few days, sooner if they were hard.
        </p>
        <StartSet due={due} />
      </div>
      {modules.isPending ? (
        <Skeleton label="Loading the questions" lines={8} />
      ) : modules.isError ? (
        <ErrorState
          title="The questions could not be loaded"
          error={modules.error}
          onRetry={() => {
            void modules.refetch();
          }}
        />
      ) : (
        SECTIONS.map(({ title, about, kinds }) => (
          <section key={title} aria-label={title} className="flex flex-col gap-3">
            <h2 className="text-2xl">{title}</h2>
            <p className="max-w-prose">{about}</p>
            <ul>
              {modules.data
                .filter((module) => kinds.includes(module.kind as QuestionKind))
                .map((module) => (
                  <ModuleRow key={module.id} module={module} progress={mine.get(module.id)} />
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
    </div>
  );
}
