/** One kind of drill (/drills/:moduleId). */
import { DRILLS } from '../../features/drills/area.ts';
import { ModuleItems } from '../../features/questions/ModuleItems.tsx';

export function DrillListPage() {
  return <ModuleItems area={DRILLS} />;
}
