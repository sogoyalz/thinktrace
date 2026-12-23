/** How much there is to practise with, counted from the content and never written in. */
import { isDrillModule } from '../drills/api.ts';
import { useLessons } from '../learn/api.ts';
import { useProblems } from '../practice/api.ts';
import { isQuestionModule, useModules } from '../questions/api.ts';
import { ALL_PROBLEMS, count, everyModule } from './counts.ts';

export function Numbers() {
  const problems = useProblems(ALL_PROBLEMS);
  const modules = useModules(everyModule);
  const lessons = useLessons();
  if (problems.isError || modules.isError || lessons.isError) return null;
  const figures = [
    ['coding problems', problems.data?.total],
    ['interview questions', modules.data && count(modules.data.filter(isQuestionModule))],
    ['short drills', modules.data && count(modules.data.filter(isDrillModule))],
    ['lessons to listen to', lessons.data?.length],
  ] as const;
  return (
    <dl className="grid grid-cols-2 gap-y-6 rounded-dialog border border-rule bg-paper px-2 py-6 lg:grid-cols-4">
      {figures.map(([name, value]) => (
        <div
          key={name}
          className="flex flex-col-reverse px-4 lg:border-l lg:border-rule lg:first:border-l-0"
        >
          <dt className="text-sm text-graphite">{name}</dt>
          <dd className="text-3xl font-semibold tracking-[-0.02em] tabular-nums">{value ?? '–'}</dd>
        </div>
      ))}
    </dl>
  );
}
