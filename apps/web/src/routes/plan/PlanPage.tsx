/**
 * /plan: the weeks up to an interview, made from the learner's own answers. Doing something anywhere
 * on the site ticks it here. What belongs outside the site is a list to tick by hand.
 */
import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { PageHeader } from '../../components/ui/PageHeader.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { plural } from '../../features/dashboard/labels.ts';
import { type Plan, usePlan, useRemovePlan, useSavePlan } from '../../features/plan/api.ts';
import { Checklist } from '../../features/plan/Checklist.tsx';
import {
  AIM_NAMES,
  PHASES,
  countdown,
  daysBetween,
  doneOf,
  leftBehind,
  weekDates,
} from '../../features/plan/labels.ts';
import { PlanForm } from '../../features/plan/PlanForm.tsx';
import { Steps } from '../../features/plan/Steps.tsx';
import { ToCalendar } from '../../features/plan/ToCalendar.tsx';
import { WeekStrip } from '../../features/plan/WeekStrip.tsx';
import { type Settings, useSettings } from '../../features/settings/settings.ts';
import { messageFor } from '../../lib/api/errors.ts';
import { focusHeading } from '../../lib/focusHeading.ts';
import { formatDay } from '../../lib/format.ts';
import { toast } from '../../stores/toasts.ts';

export function PlanPage() {
  const plan = usePlan();
  const settings = useSettings();
  if (plan.data !== undefined && settings.data !== undefined) {
    return plan.data === null ? (
      <NoPlan settings={settings.data} />
    ) : (
      // Begun again, it opens at its first week and not at the one that was open.
      <OwnPlan key={plan.data.starts_on} plan={plan.data} settings={settings.data} />
    );
  }
  const failed = plan.isError ? plan : settings.isError ? settings : null;
  return (
    <div className="flex flex-col gap-8">
      <PageHeader title="Your plan" />
      {failed === null ? (
        <Skeleton label="Loading your plan" lines={8} />
      ) : (
        <ErrorState
          title="Your plan did not load"
          error={failed.error}
          onRetry={() => void failed.refetch()}
        />
      )}
    </div>
  );
}

function NoPlan({ settings }: { readonly settings: Settings }) {
  return (
    <div className="flex flex-col gap-8">
      <PageHeader title="Your plan">
        <p>
          Say what you are preparing for and how much time you have. You get a list for every week:
          what to listen to, solve and answer, and when to try a mock interview. Doing it ticks it
          off.
        </p>
      </PageHeader>
      <PlanForm
        settings={settings}
        plan={null}
        onSaved={() => {
          toast.success('Your plan is ready. This is your first week.');
          focusHeading();
        }}
      />
      <p className="max-w-prose text-sm text-graphite">
        New to applying? The <TextLink to="/guide">internship and interview guide</TextLink>{' '}
        explains when to apply and what to expect.
      </p>
    </div>
  );
}

function About({ plan }: { readonly plan: Plan }) {
  return (
    <>
      <p>
        For {AIM_NAMES[plan.aim]}: {plural(plan.days_a_week, 'day')} a week, {plan.minutes_a_day}{' '}
        minutes each.
      </p>
      {plan.interview_on !== null && (
        <p>
          <strong className="text-ink">{countdown(plan)}</strong>{' '}
          {daysBetween(plan.today, plan.interview_on) > 0 &&
            `That is ${formatDay(plan.interview_on, 'UTC')}.`}
        </p>
      )}
    </>
  );
}

function OwnPlan({ plan, settings }: { readonly plan: Plan; readonly settings: Settings }) {
  const last = plan.weeks.length;
  const over = plan.current === null;
  const [open, setOpen] = useState(plan.current ?? last);
  const [changing, setChanging] = useState(false);
  const week = plan.weeks.find(({ number }) => number === open) ?? plan.weeks[0];
  const whole = doneOf(plan.weeks);

  if (changing) {
    return (
      <div className="flex flex-col gap-8">
        <PageHeader title={over ? 'Make a new plan' : 'Change your plan'}>
          <p>
            {over
              ? 'It starts today, and leaves out what you have already done.'
              : 'Your weeks are worked out again. What you have done stays done.'}
          </p>
        </PageHeader>
        <PlanForm
          settings={settings}
          plan={plan}
          onSaved={() => {
            setChanging(false);
            focusHeading();
            toast.success('Your plan is saved.');
          }}
          onCancel={() => {
            setChanging(false);
            focusHeading();
          }}
        />
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-10">
      <PageHeader
        title="Your plan"
        actions={
          <div className="flex flex-wrap gap-3">
            {!over && <ToCalendar plan={plan} />}
            <Button
              variant="secondary"
              onClick={() => {
                setChanging(true);
                focusHeading();
              }}
            >
              {over ? 'Make a new plan' : 'Change my plan'}
            </Button>
          </div>
        }
      >
        <About plan={plan} />
        {settings.onboarded_at === null && (
          <p>
            Next, <TextLink to="/onboarding">say whether you will speak or type</TextLink>.
          </p>
        )}
      </PageHeader>

      <div className="flex max-w-4xl flex-col gap-6">
        {over && (
          <p className="max-w-prose">
            These weeks are over. You finished {whole.done} of {whole.all} steps.
          </p>
        )}
        <WeekStrip weeks={plan.weeks} current={plan.current} open={open} onOpen={setOpen} />
        {week && (
          <section aria-labelledby="week-heading" className="flex flex-col gap-4">
            <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
              <h2 id="week-heading" className="text-2xl">
                Week {week.number}: {PHASES[week.phase]}
              </h2>
              <p className="text-graphite">
                {weekDates(week)}
                {week.number === plan.current && ', this week'}
              </p>
            </div>
            {week.steps.length === 0 ? (
              <p className="max-w-prose">
                There is nothing new left for this week. Go over the answers on your{' '}
                <TextLink to="/dashboard">dashboard</TextLink> that are due, or repeat a problem and
                explain it better.
              </p>
            ) : (
              <Steps steps={week.steps} />
            )}
            {week.number === plan.current && <Behind plan={plan} />}
          </section>
        )}
        <p className="max-w-prose text-sm text-graphite">
          The plan leaves some time free for answers that come back for review. Those are on your{' '}
          <TextLink to="/dashboard">dashboard</TextLink>.
          {plan.interview_on !== null &&
            daysBetween(plan.ends_on, plan.interview_on) > 1 &&
            ' It covers twelve weeks at most, so make a new one after that.'}
        </p>
      </div>

      {plan.aim !== 'course' && <Checklist plan={plan} />}
      <Remove />
    </div>
  );
}

/** What earlier weeks left open, and a way to plan it again. */
function Behind({ plan }: { readonly plan: Plan }) {
  const save = useSavePlan();
  const open = leftBehind(plan);
  if (open === 0) return null;
  return (
    <div className="flex flex-col items-start gap-3 border-l-4 border-mark pl-4">
      <p className="max-w-prose">
        {open === 1
          ? 'One step from an earlier week is'
          : `${String(open)} steps from earlier weeks are`}{' '}
        still open. Do {open === 1 ? 'it' : 'them'} when you have time, or plan again from today.
        What you have done is then left out.
      </p>
      <Button
        variant="secondary"
        size="sm"
        loading={save.isPending}
        onClick={() => {
          const { aim, days_a_week, minutes_a_day, focus, interview_on } = plan;
          save.mutate(
            { aim, days_a_week, minutes_a_day, focus, interview_on, start_again: true },
            {
              onSuccess: () => {
                toast.success('Your plan starts again today.');
                focusHeading();
              },
              onError: (error) => {
                toast.error(`Your plan was not changed. ${messageFor(error)}`);
              },
            },
          );
        }}
      >
        Plan again from today
      </Button>
    </div>
  );
}

function Remove() {
  const remove = useRemovePlan();
  const [asking, setAsking] = useState(false);
  const close = () => {
    setAsking(false);
  };
  return (
    <div>
      <Button
        variant="ghost"
        size="sm"
        className="-ml-3"
        onClick={() => {
          setAsking(true);
        }}
      >
        Remove my plan
      </Button>
      <Dialog
        open={asking}
        onClose={close}
        title="Remove your plan?"
        description="The weeks and the ticks on your list go. Everything you practised stays, and you can make a new plan at any time."
        footer={
          <>
            <Button variant="secondary" onClick={close}>
              Keep it
            </Button>
            <Button
              variant="danger"
              loading={remove.isPending}
              onClick={() => {
                remove.mutate(undefined, {
                  onSuccess: () => {
                    toast.success('Your plan is removed.');
                    focusHeading();
                  },
                });
              }}
            >
              Remove my plan
            </Button>
          </>
        }
      >
        {remove.isError && (
          <p role="alert" className="font-semibold text-bad">
            {messageFor(remove.error)}
          </p>
        )}
      </Dialog>
    </div>
  );
}
