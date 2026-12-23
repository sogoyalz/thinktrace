/** The question hub (/questions): every question module, with the learner's progress in each. */
import { PageHeader } from '../../components/ui/PageHeader.tsx';
import { useModuleProgress, useModules } from '../../features/questions/api.ts';
import { QUESTIONS } from '../../features/questions/area.ts';
import { ModuleHub } from '../../features/questions/ModuleHub.tsx';
import { StartSet } from '../../features/questions/StartSet.tsx';

export function QuestionsPage() {
  const modules = useModules(QUESTIONS.belongs).data ?? [];
  const progress = useModuleProgress().data ?? [];
  const due = progress
    .filter((item) => modules.some((module) => module.id === item.module_id))
    .reduce((total, item) => total + item.due, 0);

  return (
    <div className="flex flex-col gap-10">
      <PageHeader
        title="Questions"
        art="question"
        actions={<StartSet area={QUESTIONS} due={due} />}
      >
        <p>
          Answer an interview question out loud or in writing, then check it against the key points.
          Questions come back for review after a few days, sooner if they were hard.
        </p>
      </PageHeader>
      <ModuleHub area={QUESTIONS} />
    </div>
  );
}
