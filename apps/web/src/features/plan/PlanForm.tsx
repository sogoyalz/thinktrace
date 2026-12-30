/** The questions a plan is made from. The same form makes the first plan and changes it later. */
import { type SubmitEvent, useId, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { ErrorSummary } from '../../components/ui/ErrorSummary.tsx';
import { Input, Select } from '../../components/ui/FormField.tsx';
import { RadioGroup } from '../../components/ui/RadioGroup.tsx';
import { HINT } from '../../components/ui/styles.ts';
import {
  type FieldErrors,
  problemsIn,
  serverProblems,
  useFormValidation,
} from '../../lib/forms.ts';
import type { Settings } from '../settings/settings.ts';
import { type Aim, type Focus, type Plan, useSavePlan } from './api.ts';
import { AIMS, DAYS, FOCUSES, minuteChoices, todayIn } from './labels.ts';

type Field = 'aim' | 'interview_on';
const FIELDS: readonly Field[] = ['aim', 'interview_on'];
const IDS: Readonly<Record<Field, string>> = {
  aim: 'plan-aim-internship',
  interview_on: 'plan-date',
};

interface PlanFormProps {
  readonly settings: Settings;
  readonly plan: Plan | null;
  readonly onSaved: () => void;
  readonly onCancel?: () => void;
}

export function PlanForm({ settings, plan, onSaved, onCancel }: PlanFormProps) {
  const save = useSavePlan();
  const focusHint = useId();
  const today = plan?.today ?? todayIn(settings.timezone);
  // A plan whose weeks are over begins again; one that runs keeps its start and its ticks.
  const over = plan?.current === null;
  const [aim, setAim] = useState<Aim | null>(
    // Whoever said there is no interview has answered this already.
    plan?.aim ?? (settings.goal === 'curiosity' ? 'course' : null),
  );
  const [date, setDate] = useState(over ? '' : (plan?.interview_on ?? ''));
  // A date field that is half filled in says "" and keeps the rest to itself.
  const [unreadable, setUnreadable] = useState(false);
  const goal = plan?.minutes_a_day ?? settings.daily_goal_minutes;
  const [minutes, setMinutes] = useState(String(goal >= 5 ? goal : 30));
  const [days, setDays] = useState(String(plan?.days_a_week ?? 5));
  const [focus, setFocus] = useState<readonly Focus[]>(plan?.focus ?? []);

  const errors: FieldErrors<Field> = {
    aim: aim === null ? 'Choose what you are preparing for.' : undefined,
    interview_on: unreadable
      ? 'Finish the date, or clear it.'
      : date !== '' && date < today
        ? 'This date is in the past. Choose a later one, or clear it.'
        : undefined,
  };
  const form = useFormValidation(errors);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!form.submit() || save.isPending || aim === null) return;
    save.mutate(
      {
        aim,
        interview_on: date === '' ? null : date,
        days_a_week: Number(days),
        minutes_a_day: Number(minutes),
        focus: [...focus],
        start_again: over,
      },
      {
        onSuccess: onSaved,
        onError: () => {
          form.focusSummary();
        },
      },
    );
  }

  const refused = save.isError ? serverProblems(save.error, FIELDS, (field) => IDS[field]) : null;
  return (
    <form noValidate onSubmit={submit} className="flex max-w-2xl flex-col gap-7">
      {form.showProblems && (
        <ErrorSummary
          problems={problemsIn(errors, FIELDS, (field) => IDS[field])}
          focusKey={form.focusKey}
        />
      )}
      {!form.showProblems && refused !== null && (
        <ErrorSummary
          title="Your plan was not saved"
          message={refused.message}
          problems={refused.problems}
          focusKey={form.focusKey}
        />
      )}
      <RadioGroup
        name="plan-aim"
        legend="What are you preparing for?"
        options={AIMS}
        value={aim}
        onChange={setAim}
        error={form.shown('aim')}
      />
      <Input
        id={IDS.interview_on}
        type="date"
        label="Interview date"
        optional
        hint="Leave it empty if you do not have one. The plan is then eight weeks long."
        min={today}
        value={date}
        error={form.shown('interview_on')}
        className="max-w-56"
        onChange={(event) => {
          setDate(event.target.value);
          setUnreadable(event.target.validity.badInput);
        }}
      />
      <div className="grid gap-5 sm:grid-cols-2">
        <Select
          label="Days a week"
          hint="Leave room for days off."
          options={DAYS}
          value={days}
          onChange={(event) => {
            setDays(event.target.value);
          }}
        />
        <Select
          label="Time on each of them"
          hint="This is also your daily goal."
          options={minuteChoices(goal)}
          value={minutes}
          onChange={(event) => {
            setMinutes(event.target.value);
          }}
        />
      </div>
      <fieldset aria-describedby={focusHint} className="flex flex-col gap-2">
        <legend className="mb-1 font-semibold">
          What do you want more of? <span className="font-normal text-graphite">(optional)</span>
        </legend>
        <p id={focusHint} className={HINT}>
          What you pick gets about twice as much of your time.
        </p>
        <div className="grid gap-x-6 sm:grid-cols-2">
          {FOCUSES.map(({ value, label }) => (
            <label key={value} className="flex min-h-10 items-center gap-3">
              <input
                type="checkbox"
                checked={focus.includes(value)}
                onChange={(event) => {
                  setFocus((now) =>
                    event.target.checked ? [...now, value] : now.filter((one) => one !== value),
                  );
                }}
                className="size-5 shrink-0 accent-pen"
              />
              {label}
            </label>
          ))}
        </div>
      </fieldset>
      <div className="flex flex-wrap gap-3">
        <Button type="submit" loading={save.isPending}>
          {plan === null ? 'Make my plan' : over ? 'Make a new plan' : 'Save my plan'}
        </Button>
        {onCancel && (
          <Button variant="secondary" onClick={onCancel}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  );
}
