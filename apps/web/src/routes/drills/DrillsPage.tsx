/** The drill hub (/drills): every kind of drill, with the learner's progress in each. */
import { DRILLS } from '../../features/drills/area.ts';
import { ModuleHub } from '../../features/questions/ModuleHub.tsx';

export function DrillsPage() {
  return (
    <div className="flex flex-col gap-10">
      <div className="flex max-w-prose flex-col gap-4">
        <h1 className="text-3xl">Drills</h1>
        <p>
          Short exercises for one skill at a time. Answer first, then see one good way to do it.
          Drills come back for review after a few days, sooner if they were hard.
        </p>
      </div>
      <ModuleHub area={DRILLS} />
    </div>
  );
}
