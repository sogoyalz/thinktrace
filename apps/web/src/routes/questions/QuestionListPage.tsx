/** One module's questions (/questions/:moduleId). */
import { QUESTIONS } from '../../features/questions/area.ts';
import { ModuleItems } from '../../features/questions/ModuleItems.tsx';

export function QuestionListPage() {
  return <ModuleItems area={QUESTIONS} />;
}
