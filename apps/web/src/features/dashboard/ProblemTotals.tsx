/** Problems solved, tried and not tried, by difficulty, and by topic in a list that opens. */
import { TextLink } from '../../components/ui/Link.tsx';
import { difficultyLabel } from '../practice/labels.ts';
import type { Summary } from './api.ts';

type Total = Summary['problems']['by_topic'][number];

function words({ solved, attempted, total }: Total): string {
  const parts = [`${String(solved)} solved`];
  if (attempted > 0) parts.push(`${String(attempted)} tried`);
  parts.push(`${String(total - solved - attempted)} not tried`);
  return parts.join(', ');
}

function Bar({ total }: { readonly total: Total }) {
  return (
    <span aria-hidden="true" className="flex h-3 w-full gap-0.5 overflow-hidden rounded-[4px]">
      {total.solved > 0 && (
        <span className="bg-pen forced-color-adjust-none" style={{ flexGrow: total.solved }} />
      )}
      {total.attempted > 0 && (
        <span
          className="bg-pen/45 forced-color-adjust-none"
          style={{ flexGrow: total.attempted }}
        />
      )}
      <span
        className="bg-rule"
        style={{ flexGrow: total.total - total.solved - total.attempted }}
      />
    </span>
  );
}

export function ProblemTotals({ problems }: { readonly problems: Summary['problems'] }) {
  const untouched = problems.by_topic.filter((topic) => topic.solved + topic.attempted === 0);
  const name = (topic: Total) => topic.name.charAt(0).toUpperCase() + topic.name.slice(1);
  return (
    <div className="flex flex-col gap-4">
      <ul className="flex flex-col gap-3">
        {problems.by_difficulty.map((level) => (
          <li key={level.name} className="flex flex-col gap-1">
            <span className="flex flex-wrap justify-between gap-x-4">
              <span className="font-semibold">{difficultyLabel(level.name).name}</span>
              <span className="text-graphite">{words(level)}</span>
            </span>
            <Bar total={level} />
          </li>
        ))}
      </ul>
      <p>
        {untouched.length === 0
          ? 'You have tried a problem on every topic.'
          : `${String(untouched.length)} of ${String(problems.by_topic.length)} topics not tried yet.`}
      </p>
      <details>
        <summary className="cursor-pointer text-pen">Show every topic</summary>
        <ul className="mt-2 grid gap-x-8 gap-y-1 sm:grid-cols-2">
          {problems.by_topic.map((topic) => (
            <li key={topic.name} className="flex flex-wrap justify-between gap-x-3">
              <span>{name(topic)}</span>
              <span className="text-graphite">{words(topic)}</span>
            </li>
          ))}
        </ul>
      </details>
      <p>
        <TextLink to="/practice">All problems</TextLink>
      </p>
    </div>
  );
}
