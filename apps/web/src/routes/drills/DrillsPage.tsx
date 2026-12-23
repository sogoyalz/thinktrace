/** The drill hub (/drills): every kind of drill, with the learner's progress in each. */
import { PageHeader } from '../../components/ui/PageHeader.tsx';
import { DRILLS } from '../../features/drills/area.ts';
import { ModuleHub } from '../../features/questions/ModuleHub.tsx';

export function DrillsPage() {
  return (
    <div className="flex flex-col gap-10">
      <PageHeader title="Drills" art="drill">
        <p>
          Short exercises for one skill at a time. Answer first, then see one good way to do it.
          Drills come back for review after a few days, sooner if they were hard.
        </p>
      </PageHeader>
      <ModuleHub area={DRILLS} />
    </div>
  );
}
