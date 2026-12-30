/**
 * /onboarding: the first questions after sign-up. Why the learner is here, how many minutes a
 * day, and whether they will speak or type their answers, with an optional microphone check.
 * Everything is saved in one request (with the recording consent, if given); every answer can
 * be changed later in Settings.
 */
import { type SubmitEvent, useState } from 'react';
import { useNavigate } from 'react-router';
import { Band } from '../components/ui/Band.tsx';
import { Button } from '../components/ui/Button.tsx';
import { Checkbox } from '../components/ui/Checkbox.tsx';
import { ErrorState } from '../components/ui/ErrorState.tsx';
import { ErrorSummary } from '../components/ui/ErrorSummary.tsx';
import { RadioGroup, type RadioOption } from '../components/ui/RadioGroup.tsx';
import { Skeleton } from '../components/ui/Skeleton.tsx';
import { MicCheck } from '../features/onboarding/MicCheck.tsx';
import { GOALS, type Goal } from '../features/settings/choices.ts';
import type { MicSource } from '../lib/recorder/microphone.ts';
import { type Settings, useFinishOnboarding, useSettings } from '../features/settings/settings.ts';
import { type FieldErrors, problemsIn, serverProblems, useFormValidation } from '../lib/forms.ts';
import { RECORDING_NOTICE, RECORDING_NOTICE_VERSION } from '../lib/legal.ts';
import { toast } from '../stores/toasts.ts';

type AnswerMode = 'speak' | 'type';
type Next = '/dashboard' | '/plan';
type Field = 'goal' | 'minutes' | 'mode';
const FIELDS: readonly Field[] = ['goal', 'minutes', 'mode'];

/** The id of the button that goes on to the plan. */
const TO_PLAN = 'onboarding-to-plan';

const MINUTES: readonly RadioOption<string>[] = [5, 10, 15, 30, 60].map((minutes) => ({
  value: String(minutes),
  label: `${String(minutes)} minutes a day`,
}));

const MODES: readonly RadioOption<AnswerMode>[] = [
  {
    value: 'speak',
    label: 'Speak my answers',
    hint: 'Closest to a real interview. You can still type whenever you prefer.',
  },
  {
    value: 'type',
    label: 'Type my answers',
    hint: 'No microphone needed. Every exercise can be answered in writing.',
  },
];

/** The id of a radio group's first radio, for links from the error summary. */
const firstRadio = (name: string, options: readonly RadioOption<string>[]) =>
  `${name}-${options[0]?.value ?? ''}`;

const FIELD_IDS: Record<Field, string> = {
  goal: firstRadio('onboarding-goal', GOALS),
  minutes: firstRadio('onboarding-minutes', MINUTES),
  mode: firstRadio('onboarding-mode', MODES),
};

interface OnboardingPageProps {
  /** Opens the microphone for the check; tests pass a fake. */
  readonly openMicrophone?: () => Promise<MicSource>;
}

export function OnboardingPage({ openMicrophone }: OnboardingPageProps) {
  const settings = useSettings();
  return (
    <div className="flex max-w-2xl flex-col gap-8">
      <Band>
        <h1 className="text-4xl">Getting started</h1>
        <p className="text-graphite">
          Three questions, so ThinkTrace fits the way you want to practise. You can change every
          answer later in Settings.
        </p>
      </Band>
      {settings.isPending ? (
        <Skeleton label="Loading your settings" lines={6} />
      ) : settings.isError ? (
        <ErrorState
          title="Your settings did not load"
          error={settings.error}
          onRetry={() => void settings.refetch()}
        />
      ) : (
        <OnboardingForm initial={settings.data} {...(openMicrophone ? { openMicrophone } : {})} />
      )}
    </div>
  );
}

interface OnboardingFormProps {
  readonly initial: Settings;
  readonly openMicrophone?: () => Promise<MicSource>;
}

function OnboardingForm({ initial, openMicrophone }: OnboardingFormProps) {
  const finish = useFinishOnboarding();
  const navigate = useNavigate();
  const returning = initial.onboarded_at !== null;
  const [goal, setGoal] = useState<Goal | null>(initial.goal);
  const [minutes, setMinutes] = useState<string | null>(
    MINUTES.some((option) => option.value === String(initial.daily_goal_minutes))
      ? String(initial.daily_goal_minutes)
      : null,
  );
  const [mode, setMode] = useState<AnswerMode | null>(
    returning ? (initial.text_only_mode ? 'type' : 'speak') : null,
  );
  const [consent, setConsent] = useState(false);
  const [next, setNext] = useState<Next>('/dashboard');

  const errors: FieldErrors<Field> = {
    goal: goal === null ? 'Choose what brings you to ThinkTrace.' : undefined,
    minutes: minutes === null ? 'Choose how much time a day you want to practise.' : undefined,
    mode: mode === null ? 'Choose whether you will speak or type your answers.' : undefined,
  };
  const form = useFormValidation(errors);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!form.submit() || finish.isPending) return;
    if (goal === null || minutes === null || mode === null) return;
    const to: Next = event.submitter?.id === TO_PLAN ? '/plan' : '/dashboard';
    setNext(to);
    finish.mutate(
      {
        goal,
        daily_goal_minutes: Number(minutes),
        text_only_mode: mode === 'type',
        recording_consent_version: mode === 'speak' && consent ? RECORDING_NOTICE_VERSION : null,
      },
      {
        onSuccess: () => {
          toast.success('You are all set. Your answers are saved.');
          void navigate(to);
        },
        onError: () => {
          form.focusSummary();
        },
      },
    );
  }

  const refused = finish.isError
    ? serverProblems(finish.error, FIELDS, (field) => FIELD_IDS[field])
    : null;

  return (
    <form
      noValidate
      onSubmit={submit}
      className="flex flex-col gap-8 rounded-panel border border-rule bg-surface p-5 sm:p-6"
    >
      {form.showProblems && (
        <ErrorSummary
          problems={problemsIn(errors, FIELDS, (field) => FIELD_IDS[field])}
          focusKey={form.focusKey}
        />
      )}
      {!form.showProblems && refused !== null && (
        <ErrorSummary
          title="Your answers were not saved"
          message={refused.message}
          problems={refused.problems}
          focusKey={form.focusKey}
        />
      )}

      <RadioGroup
        name="onboarding-goal"
        legend="What brings you to ThinkTrace?"
        options={GOALS}
        value={goal}
        onChange={setGoal}
        error={form.shown('goal')}
      />

      <RadioGroup
        name="onboarding-minutes"
        legend="How much time a day do you want to practise?"
        hint="This sets the daily goal on your dashboard. A short, regular habit works better than a long session now and then."
        options={MINUTES}
        value={minutes}
        onChange={setMinutes}
        error={form.shown('minutes')}
      />

      <div className="flex flex-col gap-4">
        <RadioGroup
          name="onboarding-mode"
          legend="How will you answer?"
          hint="Interviews are spoken, so speaking is the closest practice. Typing works everywhere too."
          options={MODES}
          value={mode}
          onChange={setMode}
          error={form.shown('mode')}
        />
        {mode === 'speak' && (
          <div className="flex flex-col gap-4 border-l-4 border-pen-soft pl-4">
            <section aria-labelledby="mic-check-heading" className="flex flex-col gap-2">
              <h2 id="mic-check-heading" className="text-lg">
                Check your microphone{' '}
                <span className="text-base font-normal text-graphite">(optional)</span>
              </h2>
              <MicCheck {...(openMicrophone ? { open: openMicrophone } : {})} />
            </section>
            <Checkbox
              label="Keep my recordings so I can get feedback on them"
              hint={`${RECORDING_NOTICE} If you leave this unticked, ThinkTrace asks before your first recording.`}
              checked={consent}
              onChange={(event) => {
                setConsent(event.target.checked);
              }}
            />
          </div>
        )}
      </div>

      <div className="flex flex-wrap gap-3">
        <Button type="submit" loading={finish.isPending && next === '/dashboard'}>
          {returning ? 'Save my answers' : 'Finish and go to my dashboard'}
        </Button>
        {!returning && (
          <Button
            id={TO_PLAN}
            type="submit"
            variant="secondary"
            loading={finish.isPending && next === '/plan'}
          >
            Finish and plan my weeks
          </Button>
        )}
      </div>
    </form>
  );
}
