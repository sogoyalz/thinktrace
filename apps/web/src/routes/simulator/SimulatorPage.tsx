/**
 * Set up a mock interview (/simulator): choose a problem or leave it to chance, and whether to
 * keep to the 40 minutes the interviewer mentions. Starting creates a practice session with
 * mode "simulator" and opens the practice room, where the interviewer waits.
 */
import { useQuery } from '@tanstack/react-query';
import { type SubmitEvent, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { Checkbox } from '../../components/ui/Checkbox.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { ErrorSummary } from '../../components/ui/ErrorSummary.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { PageHeader } from '../../components/ui/PageHeader.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { HINT } from '../../components/ui/styles.ts';
import { useMayPlayAudio } from '../../features/auth/useMayPlayAudio.ts';
import {
  type ProblemSummary,
  type SessionCreate,
  useCreateSession,
  useSessions,
} from '../../features/practice/api.ts';
import { difficultyLabel } from '../../features/practice/labels.ts';
import { AnswerModeChoice } from '../../features/recordings/AnswerModeChoice.tsx';
import { useAnswerMode } from '../../features/recordings/answerMode.ts';
import { api, call } from '../../lib/api/client.ts';
import { messageFor } from '../../lib/api/errors.ts';
import { useFirstAnswers } from '../../lib/useFirstAnswers.ts';
import { formatWhen } from '../../lib/format.ts';

const INTERVIEW_MINUTES = 40;

type Depth = NonNullable<NonNullable<SessionCreate['settings']>['follow_ups']>;
/** How many questions about the learner's own words a stage may have (content/simulator/policy.json). */
const DEPTHS: readonly { value: Depth; label: string }[] = [
  { value: 'light', label: 'Light: at most one in each stage' },
  { value: 'standard', label: 'Standard: at most two' },
  { value: 'deep', label: 'Thorough: at most three' },
];

/** Every problem, for the list to choose from. The API gives at most 50 at a time. */
function useAllProblems() {
  return useQuery({
    queryKey: ['problems', 'all'],
    queryFn: async () => {
      const problems: ProblemSummary[] = [];
      for (let page = 1; ; page += 1) {
        const answer = await call(
          api.GET('/api/v1/problems', { params: { query: { page, page_size: 50 } } }),
        );
        problems.push(...answer.items);
        if (answer.items.length === 0 || problems.length >= answer.total) return problems;
      }
    },
    staleTime: 5 * 60 * 1000,
  });
}

function StartForm({ problems }: { readonly problems: readonly ProblemSummary[] }) {
  const navigate = useNavigate();
  const create = useCreateSession();
  const [params] = useSearchParams();
  const asked = params.get('problem');
  const [chosen, setChosen] = useState(
    problems.some((problem) => problem.id === asked) ? (asked ?? '') : '',
  );
  const [timed, setTimed] = useState(true);
  const [depth, setDepth] = useState<Depth>('standard');
  const [answerMode, setAnswerMode] = useAnswerMode();
  const mayPlay = useMayPlayAudio();
  const [failures, setFailures] = useState(0);

  function start(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const picked = problems[Math.floor(Math.random() * problems.length)];
    const problemId = chosen === '' ? picked?.id : chosen;
    if (problemId === undefined) return;
    create.mutate(
      {
        problem_id: problemId,
        mode: 'simulator',
        settings: {
          answer_mode: answerMode,
          timer_minutes: timed ? INTERVIEW_MINUTES : null,
          max_hint_level: 3,
          follow_ups: depth,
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

  return (
    <form
      className="flex flex-col gap-8 rounded-panel border border-rule bg-surface p-5 sm:p-6"
      noValidate
      onSubmit={start}
    >
      {create.isError && (
        <ErrorSummary
          title="The interview could not start"
          message={messageFor(create.error)}
          focusKey={failures}
        />
      )}
      <div className="max-w-md">
        <Select
          label="Problem"
          hint="In a real interview you do not choose."
          required={false}
          options={[
            { value: '', label: 'Surprise me' },
            ...problems.map((problem) => ({
              value: problem.id,
              label: `${problem.title} (${difficultyLabel(problem.difficulty).name.toLowerCase()})`,
            })),
          ]}
          value={chosen}
          onChange={(event) => {
            setChosen(event.target.value);
          }}
        />
      </div>
      <AnswerModeChoice value={answerMode} onChange={setAnswerMode} speakerOn={mayPlay === true} />
      <div className="max-w-md">
        <Select
          label="Follow-up questions"
          hint="About what you wrote or said, such as a step without a reason."
          required={false}
          options={DEPTHS}
          value={depth}
          onChange={(event) => {
            setDepth(event.target.value as Depth);
          }}
        />
      </div>
      <Checkbox
        label={`Keep to ${String(INTERVIEW_MINUTES)} minutes`}
        hint="The interviewer moves you on near the end and closes when time is up. Your code and notes stay open. Without it, take as long as you like."
        checked={timed}
        onChange={(event) => {
          setTimed(event.target.checked);
        }}
      />
      <div>
        <Button type="submit" loading={create.isPending}>
          Go to the interview
        </Button>
      </div>
    </form>
  );
}

export function SimulatorPage() {
  const problems = useAllProblems();
  const mayPlay = useMayPlayAudio();
  const active = useSessions({ status: 'active' });
  const open = active.data?.items.find((session) => session.mode === 'simulator');

  const header = (
    <PageHeader title="Interview simulator" art="interview">
      <p>
        A full mock interview on one problem. The interviewer opens, asks about your approach,
        watches you code and test, and closes. What they say depends on what you do.
      </p>
    </PageHeader>
  );
  const { waiting } = useFirstAnswers(problems, active);
  if (waiting) {
    return (
      <div className="flex flex-col gap-8">
        {header}
        <Skeleton label="Loading the problems" lines={8} />
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-8">
      {header}

      {open && (
        <Card title="You have an interview in progress">
          <div className="flex flex-col items-start gap-3">
            <p>
              {open.problem_title}, started {formatWhen(open.started_at ?? open.created_at)}. It
              carries on from where you left it.
            </p>
            <ButtonLink to={`/practice/session/${open.id}`} variant="secondary">
              Continue that interview
            </ButtonLink>
          </div>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-2 lg:items-start">
        {problems.isPending ? (
          <Skeleton label="Loading the problems" lines={4} />
        ) : problems.isError ? (
          <ErrorState
            title="The problems could not be loaded"
            error={problems.error}
            onRetry={() => {
              void problems.refetch();
            }}
          />
        ) : (
          <StartForm problems={problems.data} />
        )}
        <Card title="How it works">
          <ul className="flex max-w-prose list-disc flex-col gap-2 pl-5">
            <li>
              Answer in your notes or out loud, then press a button to say what you did, such as “I
              described an efficient approach”.
            </li>
            <li>
              The interviewer then reads your notes, and the text of a recording once there is one.
              They may ask about a step, a reason or a cost. They work by fixed rules, so they can
              miss things, and a question does not mean that you were wrong. Without notes or a
              recording, they go by the buttons.
            </li>
            <li>
              The interviewer also responds when you start to code, when you run your tests and when
              time is short.
            </li>
            <li>
              Ask for a hint whenever you want one. Each one says a little more than the last.
            </li>
            <li>
              If you go quiet for a while, the interviewer checks in. Thinking time is fine, and it
              is never counted against you.
            </li>
          </ul>
          <p className={HINT}>
            {mayPlay === true
              ? 'The interviewer speaks, and every line is also shown as text. You can switch the voice off.'
              : 'The interviewer’s lines are shown as text. Their recorded voice is not available yet.'}
          </p>
          <p className={HINT}>
            Your code, notes, runs, the conversation and any recordings are saved to your{' '}
            <TextLink to="/history">history</TextLink>, where you can delete them.
          </p>
        </Card>
      </div>
    </div>
  );
}
