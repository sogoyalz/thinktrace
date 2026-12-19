/**
 * One part of explaining, over the last sessions with feedback: a step for each session, higher
 * for a clearer one. A session with nothing to go on is an empty outline, not a low step.
 */
import type { Skill } from './api.ts';
import { plural, ratingWord } from './labels.ts';

const HEIGHTS = ['h-1.5', 'h-3', 'h-5', 'h-7'] as const;

export function SkillTrend({ skill }: { readonly skill: Skill }) {
  const seen = skill.points.filter((point) => point.rating !== null);
  const latest = seen.at(-1);
  return (
    <li className="grid gap-2 border-t border-rule py-3 first:border-t-0 first:pt-0 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center sm:gap-6">
      <div className="flex flex-col gap-0.5">
        <h3 className="text-base">{skill.name}</h3>
        <p className="text-sm text-graphite">
          {latest
            ? `Last time: ${ratingWord(latest.rating).toLowerCase()}.`
            : 'Nothing to go on yet.'}
          {skill.not_observed > 0 &&
            ` Not observed in ${plural(skill.not_observed, 'session')} of ${String(skill.points.length)}.`}
        </p>
      </div>
      <ol aria-label={`${skill.name}, oldest session first`} className="flex h-7 items-end gap-1">
        {skill.points.map((point) => (
          <li
            key={point.session_id}
            title={`${point.problem_title}: ${ratingWord(point.rating).toLowerCase()}`}
            className="flex h-7 items-end"
          >
            <span
              aria-hidden="true"
              className={
                point.rating === null
                  ? 'h-7 w-4 rounded-[3px] border border-dashed border-edge'
                  : `w-4 rounded-t-[3px] bg-pen forced-color-adjust-none ${HEIGHTS[point.rating] ?? 'h-1.5'}`
              }
            />
            <span className="sr-only">
              {point.problem_title}: {ratingWord(point.rating)}
            </span>
          </li>
        ))}
      </ol>
    </li>
  );
}
