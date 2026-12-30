/** The dashboard's look at the plan: what is next this week, or an invitation to make one. */
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { ProgressBar } from '../../components/ui/ProgressBar.tsx';
import type { Plan } from './api.ts';
import { countdown, doneOf, isDone } from './labels.ts';
import { Steps } from './Steps.tsx';

const NEXT = 3;

export function ThisWeek({ plan }: { readonly plan: Plan }) {
  const week = plan.weeks.find(({ number }) => number === plan.current);
  if (week === undefined) {
    return (
      <div className="flex flex-col items-start gap-4">
        <p>{countdown(plan) ?? 'The weeks of your plan are over.'} How did it go?</p>
        <ButtonLink to="/plan" variant="secondary">
          Look back or make a new plan
        </ButtonLink>
      </div>
    );
  }
  const { done, all } = doneOf([week]);
  const next = week.steps.filter((step) => !isDone(step)).slice(0, NEXT);
  return (
    <>
      <div className="flex flex-col gap-2">
        <p className="flex flex-wrap justify-between gap-x-6">
          <span>
            <span className="font-semibold">
              Week {week.number} of {plan.weeks.length}.
            </span>{' '}
            {countdown(plan)}
          </span>
          <span className="text-graphite tabular-nums">
            {done} of {all} steps done
          </span>
        </p>
        <ProgressBar value={done} max={all} label="Steps done this week" />
      </div>
      {next.length > 0 ? (
        <Steps steps={next} />
      ) : (
        <p>That is everything for this week. Rest, or go over what is due for review.</p>
      )}
      <p>
        <TextLink to="/plan">See the whole plan</TextLink>
      </p>
    </>
  );
}
