/**
 * One part of explaining, over the last sessions with feedback: a box for each session, full
 * where the rules found what they look for and half full where they found some of it. It shows
 * what there was to see, not how good it was. With nothing to go on it is a dashed outline, and with something
 * said that nobody could check a whole one.
 */
import type { Skill } from './api.ts';
import { cx } from '../../lib/cx.ts';
import { type FindingLevel, levelWord, plural } from './labels.ts';

const HALF = 'h-3 rounded-t-[3px] bg-pen';
const BOXES: Readonly<Record<FindingLevel, string>> = {
  found: 'h-7 rounded-t-[3px] bg-pen',
  partly: HALF,
  conflict: HALF,
  unchecked: 'h-7 rounded-[3px] border-2 border-pen',
  not_observed: 'h-7 rounded-[3px] border border-dashed border-edge',
};

export function SkillTrend({ skill }: { readonly skill: Skill }) {
  const seen = skill.points.filter((point) => point.level !== 'not_observed');
  const latest = seen.at(-1);
  return (
    <li className="grid gap-2 border-t border-rule py-3 first:border-t-0 first:pt-0 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center sm:gap-6">
      <div className="flex flex-col gap-0.5">
        <h3 className="text-base">{skill.name}</h3>
        <p className="text-sm text-graphite">
          {latest
            ? `Last time: ${levelWord(latest.level).toLowerCase()}.`
            : 'Nothing to go on yet.'}
          {skill.not_observed > 0 &&
            ` Not observed in ${plural(skill.not_observed, 'session')} of ${String(skill.points.length)}.`}
        </p>
      </div>
      <ol aria-label={`${skill.name}, oldest session first`} className="flex h-7 items-end gap-1">
        {skill.points.map((point) => (
          <li
            key={point.session_id}
            title={`${point.problem_title}: ${levelWord(point.level).toLowerCase()}`}
            className="flex h-7 items-end"
          >
            <span
              aria-hidden="true"
              className={cx('w-4 forced-color-adjust-none', BOXES[point.level])}
            />
            <span className="sr-only">
              {point.problem_title}: {levelWord(point.level)}
            </span>
          </li>
        ))}
      </ol>
    </li>
  );
}
