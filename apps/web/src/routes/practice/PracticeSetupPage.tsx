/**
 * Set up a practice session (/practice/:problemId/setup): how to practise, a timer, how many
 * hints to allow, and what is saved. Starting creates the session (POST /sessions) and opens
 * the practice room. A session already in progress on the problem can be continued instead.
 */
import { type SubmitEvent, useState } from 'react';
import { useNavigate, useParams } from 'react-router';
import { Band } from '../../components/ui/Band.tsx';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { Checkbox } from '../../components/ui/Checkbox.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { ErrorSummary } from '../../components/ui/ErrorSummary.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { RadioGroup } from '../../components/ui/RadioGroup.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { HINT } from '../../components/ui/styles.ts';
import {
  type PracticeMode,
  type ProblemDetail,
  useCreateSession,
  useProblem,
  useSessions,
} from '../../features/practice/api.ts';
import { MODE_LABELS, difficultyLabel } from '../../features/practice/labels.ts';
import { parseHints } from '../../features/practice/problem.ts';
import { type AnswerMode, AnswerModeChoice } from '../../features/recordings/AnswerModeChoice.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { formatWhen } from '../../lib/format.ts';

const TIMER_CHOICES = [5, 10, 15, 20, 25, 30, 40, 45, 60, 90, 120];

function SetupForm({ problem }: { readonly problem: ProblemDetail }) {
  const navigate = useNavigate();
  const create = useCreateSession();
  const hints = parseHints(problem.hints);
  const hintLevels = [...new Set(hints.map((hint) => hint.level))].sort((a, b) => a - b);
  const [mode, setMode] = useState<PracticeMode>('practice');
  const [challenge, setChallenge] = useState(problem.debug_challenges[0]?.id ?? '');
  const [answerMode, setAnswerMode] = useState<AnswerMode>('text');
  const [timerOn, setTimerOn] = useState(false);
  const [minutes, setMinutes] = useState(
    String(TIMER_CHOICES.includes(problem.estimated_minutes) ? problem.estimated_minutes : 25),
  );
  const [hintLevel, setHintLevel] = useState(String(hintLevels.at(-1) ?? 0));
  const [failures, setFailures] = useState(0);

  function start(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    create.mutate(
      {
        problem_id: problem.id,
        mode,
        settings: {
          answer_mode: answerMode,
          timer_minutes: timerOn ? Number(minutes) : null,
          max_hint_level: Number(hintLevel),
          challenge_id: mode === 'debug' && challenge !== '' ? challenge : null,
        },
      },
      {
        onSuccess: (session) => {
          void navigate(`/practice/session/${session.id}`);
        },
        onError: () => {
          setFailures((count) => count + 1);
        },
      },
    );
  }

  const hintOptions = [
    { value: '0', label: 'No hints' },
    ...hintLevels.map((level) => {
      const count = hints.filter((hint) => hint.level <= level).length;
      return {
        value: String(level),
        label: `Allow ${String(count)} hint${count === 1 ? '' : 's'}`,
      };
    }),
  ];

  return (
    <form
      className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_21rem] lg:items-start"
      noValidate
      onSubmit={start}
    >
      {create.isError && (
        <ErrorSummary
          title="The session could not start"
          message={messageFor(create.error)}
          focusKey={failures}
        />
      )}

      <div className="flex flex-col gap-8 rounded-panel border border-rule bg-surface p-5 sm:p-6 lg:col-start-1">
        <div className="flex flex-col gap-3">
          <RadioGroup
            legend="How do you want to practise?"
            name="mode"
            options={problem.modes.map((value) => ({
              value,
              label: MODE_LABELS[value].name,
              hint: MODE_LABELS[value].about,
            }))}
            value={mode}
            onChange={setMode}
          />
          <p className={HINT}>
            For a full mock interview, stage by stage, use the{' '}
            <TextLink to={`/simulator?problem=${problem.id}`}>interview simulator</TextLink>.
          </p>
        </div>

        {mode === 'debug' && problem.debug_challenges.length > 1 && (
          <Select
            label="Which bug to start from"
            options={problem.debug_challenges.map((item) => ({
              value: item.id,
              label: item.title,
            }))}
            value={challenge}
            onChange={(event) => {
              setChallenge(event.target.value);
            }}
          />
        )}

        <AnswerModeChoice value={answerMode} onChange={setAnswerMode} />

        <div className="flex flex-col gap-3">
          <Checkbox
            label="Use a timer"
            hint="The time left shows while you work. Nothing stops when it runs out."
            checked={timerOn}
            onChange={(event) => {
              setTimerOn(event.target.checked);
            }}
          />
          {timerOn && (
            <div className="max-w-xs">
              <Select
                label="Minutes"
                options={TIMER_CHOICES.map((value) => ({
                  value: String(value),
                  label: `${String(value)} minutes`,
                }))}
                value={minutes}
                onChange={(event) => {
                  setMinutes(event.target.value);
                }}
              />
            </div>
          )}
        </div>

        {hints.length > 0 && (
          <div className="max-w-sm">
            <Select
              label="Hints"
              hint="You open each hint yourself, one at a time. Opening one is noted in the session."
              options={hintOptions}
              value={hintLevel}
              onChange={(event) => {
                setHintLevel(event.target.value);
              }}
            />
          </div>
        )}
      </div>

      <Card title="What is saved" headingLevel={2} className="lg:col-start-2">
        <div className="flex flex-col gap-2 text-sm text-graphite">
          <p>
            While you work, ThinkTrace saves your code, your notes, your test runs and the hints you
            open, each with the time it happened, so you can look back at the session later. If you
            record yourself, the recordings are kept with the session. Nothing is recorded until you
            press Start recording.
          </p>
          <p>
            Your code runs only in this browser. Work is kept on this device until it reaches
            ThinkTrace, so a reload or a lost connection does not lose it. You can delete the
            session from your <TextLink to="/history">history</TextLink> at any time. More in the{' '}
            <TextLink to="/privacy">privacy notice</TextLink>.
          </p>
        </div>
      </Card>

      <div className="lg:col-start-1">
        <Button type="submit" loading={create.isPending}>
          Start the session
        </Button>
      </div>
    </form>
  );
}

export function PracticeSetupPage() {
  const { problemId } = useParams();
  const problem = useProblem(problemId);
  const active = useSessions({
    ...(problemId === undefined ? {} : { problemId }),
    status: 'active',
  });
  const open = active.data?.items[0];

  if (problem.isPending) return <Skeleton label="Loading the problem" lines={8} />;
  if (problem.isError) {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-3xl">Set up a practice session</h1>
        <ErrorState
          title="This problem could not be loaded"
          error={problem.error}
          onRetry={() => {
            void problem.refetch();
          }}
        />
        <p>
          <TextLink to="/practice">Back to the problems</TextLink>
        </p>
      </div>
    );
  }

  const detail = problem.data;
  const difficulty = difficultyLabel(detail.difficulty);
  const intro = detail.statement.split(/\n\s*\n/)[0] ?? '';
  return (
    <div className="flex flex-col gap-8">
      <Band art="code">
        <p className="text-sm font-semibold">
          <TextLink to="/practice">Problems</TextLink>
        </p>
        <h1 className="text-4xl">{detail.title}</h1>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <Badge tone={difficulty.tone}>{difficulty.name}</Badge>
          <span className="inline-block text-graphite first-letter:uppercase">{detail.topic}</span>
          <span className="text-graphite">About {detail.estimated_minutes} minutes</span>
        </div>
        <p className="max-w-prose whitespace-pre-line">{intro}</p>
        <p className={HINT}>
          {detail.examples.length} example test{detail.examples.length === 1 ? '' : 's'} to run as
          you go, and {detail.hidden_test_count} more test
          {detail.hidden_test_count === 1 ? '' : 's'} when you submit.
        </p>
      </Band>

      {open && (
        <Card title="You have a session in progress on this problem" headingLevel={2}>
          <div className="flex flex-col items-start gap-3">
            <p>
              You started it {formatWhen(open.started_at ?? open.created_at)}. Its code and notes
              are saved. Starting a new session leaves it in your history.
            </p>
            <ButtonLink to={`/practice/session/${open.id}`} variant="secondary">
              Continue that session
            </ButtonLink>
          </div>
        </Card>
      )}

      <SetupForm problem={detail} />
    </div>
  );
}
