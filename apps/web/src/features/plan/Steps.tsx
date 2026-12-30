/** The steps of one week: each opens the thing itself, and is ticked by doing it. */
import { Icon } from '../../components/ui/Icon.tsx';
import { RowLink } from '../../components/ui/Link.tsx';
import { cx } from '../../lib/cx.ts';
import type { PlanStep } from './api.ts';
import { isDone, stepAbout, stepPath, stepTitle } from './labels.ts';

export function Tick({ done }: { readonly done: boolean }) {
  return (
    <span
      aria-hidden="true"
      className={cx(
        'inline-flex size-5.5 shrink-0 items-center justify-center rounded-full border-2 transition-colors',
        done ? 'border-ok bg-ok-soft text-ok' : 'border-edge',
      )}
    >
      {done && <Icon name="check" size={13} strokeWidth={3.2} className="tt-tick" />}
    </span>
  );
}

export function Steps({ steps }: { readonly steps: readonly PlanStep[] }) {
  return (
    <ul className="divide-y divide-rule border-y border-rule">
      {steps.map((step) => {
        const done = isDone(step);
        return (
          <li
            key={`${step.kind}/${step.module_id ?? ''}/${step.items[0]?.id ?? ''}/${String(step.items[0]?.position ?? 0)}`}
            className="relative flex items-center gap-3.5 px-1 py-2.5 transition-colors hover:bg-rail sm:px-2"
          >
            <Tick done={done} />
            <div className="flex min-w-0 flex-1 flex-col sm:flex-row sm:items-baseline sm:justify-between sm:gap-6">
              <RowLink to={stepPath(step)} className={cx(done && 'font-normal! text-graphite!')}>
                {stepTitle(step)}
                {done && (
                  <>
                    {' '}
                    <span className="sr-only">(done)</span>
                  </>
                )}
              </RowLink>
              <span className="text-sm text-graphite sm:text-right">{stepAbout(step)}</span>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
