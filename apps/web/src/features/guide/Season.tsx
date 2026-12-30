/**
 * When employers look for summer interns, as bars over the months. The months are from the career
 * office of Yale University. Every bar has its months in words, so nothing rests on the drawing.
 */
import { cx } from '../../lib/cx.ts';
import { MONTHS, seasonMonth } from './months.ts';

const SEASONS = [
  { who: 'Large technology companies', when: 'August to November', from: 0, to: 3 },
  { who: 'Other large and mid-sized companies', when: 'September to November', from: 1, to: 3 },
  { who: 'Research internships', when: 'January to April', from: 5, to: 8 },
  { who: 'Start-ups', when: 'February to May', from: 6, to: 9 },
] as const;

const COLUMNS = { gridTemplateColumns: `repeat(${String(MONTHS.length)}, minmax(0, 1fr))` };

/** Also stands inside a text, whose lists are indented: these bars must start under the first month. */
export function Season({ today = new Date() }: { readonly today?: Date }) {
  const now = seasonMonth(today);
  return (
    <figure className="flex flex-col gap-3">
      <div
        aria-hidden="true"
        className="grid border-b border-rule pb-1.5 text-center text-xs text-graphite sm:text-sm"
        style={COLUMNS}
      >
        {MONTHS.map((month, at) => (
          <span
            key={month}
            className={cx(at === now && 'rounded-sm bg-mark font-semibold text-on-mark')}
          >
            {month}
          </span>
        ))}
      </div>
      <ul className="flex flex-col gap-3.5">
        {SEASONS.map(({ who, when, from, to }, at) => (
          <li key={who} className="ml-0! flex flex-col gap-1.5">
            <p className="flex flex-wrap justify-between gap-x-4">
              <span className="font-semibold">{who}</span>
              <span className="text-graphite">{when}</span>
            </p>
            <div aria-hidden="true" className="grid" style={COLUMNS}>
              <span
                className="tt-along h-2.5 rounded-full bg-pen forced-color-adjust-none"
                style={{
                  gridColumn: `${String(from + 1)} / ${String(to + 2)}`,
                  animationDelay: `${String(at * 120)}ms`,
                }}
              />
            </div>
          </li>
        ))}
      </ul>
      <figcaption className="text-sm text-graphite">
        When to apply for the next summer in the United States.
        {now >= 0 && ' The marked month is this one.'}
      </figcaption>
    </figure>
  );
}
