/** What the learner does outside the site, ticked by hand. */
import { TextLink } from '../../components/ui/Link.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { cx } from '../../lib/cx.ts';
import { type Plan, useTick } from './api.ts';
import { TASKS } from './labels.ts';

export function Checklist({ plan }: { readonly plan: Plan }) {
  const { tick, isTicked, error } = useTick(plan.ticked);
  const left = TASKS.filter(({ id }) => !isTicked(id)).length;
  return (
    <section aria-labelledby="checklist-heading" className="flex flex-col gap-4">
      <div className="flex flex-col gap-1.5">
        <h2 id="checklist-heading" className="text-2xl">
          Outside ThinkTrace
        </h2>
        <p className="max-w-prose text-graphite">
          {left === 0
            ? 'All ticked. You are ready for this part.'
            : 'An interview starts with an application. Tick these off yourself.'}
        </p>
      </div>
      <ul className="grid gap-x-10 border-t border-rule lg:grid-cols-2">
        {TASKS.map(({ id, label, guide }) => {
          const done = isTicked(id);
          return (
            <li key={id} className="flex items-center gap-3 border-b border-rule py-1">
              <label className="flex min-h-11 min-w-0 flex-1 items-center gap-3">
                <input
                  type="checkbox"
                  checked={done}
                  onChange={(event) => {
                    tick(id, event.target.checked);
                  }}
                  className="size-5 shrink-0 accent-pen"
                />
                <span className={cx('transition-colors', done && 'text-graphite')}>{label}</span>
              </label>
              <TextLink to={`/guide/${guide}`} className="shrink-0 text-sm">
                How<span className="sr-only">: {label}</span>
              </TextLink>
            </li>
          );
        })}
      </ul>
      <p role="status" className="text-sm">
        {error && (
          <span className="font-semibold text-bad">That was not saved: {messageFor(error)}</span>
        )}
      </p>
    </section>
  );
}
