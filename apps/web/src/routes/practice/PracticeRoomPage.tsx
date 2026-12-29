/**
 * The practice room (/practice/session/:sessionId): the problem, the editor, the tests and the
 * learner's notes. Everything the learner does is recorded as session events (code snapshots,
 * runs, hints, notes), kept on this device first and sent to the server in the background, so
 * a reload or a lost connection loses nothing. The code runs here in the browser (Step 8's
 * runner), never on the server. Ending the session finishes it on the server and leads to its
 * review.
 *
 * A session with mode "simulator" is a mock interview: the same room with the interviewer in it
 * (features/simulator), who gives the hints and responds to the code and the test runs.
 */
import { useQueryClient } from '@tanstack/react-query';
import { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router';
import { Badge } from '../../components/ui/Badge.tsx';
import { DASHBOARD } from '../../features/dashboard/key.ts';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { CodeEditor } from '../../components/ui/CodeEditor.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Textarea } from '../../components/ui/FormField.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { HINT } from '../../components/ui/styles.ts';
import {
  fetchJudgeBundle,
  finishSession,
  practiceKeys,
  type ProblemDetail,
  type SessionDetail,
  useProblem,
  useSessionDetail,
} from '../../features/practice/api.ts';
import { againPath, MODE_LABELS } from '../../features/practice/labels.ts';
import { type Hint, parseHints } from '../../features/practice/problem.ts';
import {
  CodeTooLargeError,
  MAX_CODE_BYTES,
  MAX_NOTE_CHARS,
  NOTES_ID,
  type Restored,
  type SavedCode,
  type SessionRecorder,
} from '../../features/practice/recorder/recorder.ts';
import type { UploadState } from '../../features/practice/recorder/uploader.ts';
import { asTestResult } from '../../features/practice/results.ts';
import { EndSessionDialog } from '../../features/practice/room/EndSessionDialog.tsx';
import { ProblemPane } from '../../features/practice/room/ProblemPane.tsx';
import { type Outcome, ResultsPane } from '../../features/practice/room/ResultsPane.tsx';
import { RoomPanes, WIDE_QUERY } from '../../features/practice/room/RoomPanes.tsx';
import { LeftBehindNotice } from '../../features/practice/room/LeftBehindNotice.tsx';
import { UNSTORED } from '../../features/practice/room/saveMessages.ts';
import { SaveStatus } from '../../features/practice/room/SaveStatus.tsx';
import { SessionTimer } from '../../features/practice/room/SessionTimer.tsx';
import { forgetRecorder, useSessionRecorder } from '../../features/practice/useSessionRecorder.ts';
import { useInterviewScript } from '../../features/simulator/api.ts';
import type { Interview } from '../../features/simulator/interview.ts';
import { Jump } from '../../features/practice/room/Jump.tsx';
import { InterviewerPane } from '../../features/simulator/InterviewerPane.tsx';
import { InterviewTimer } from '../../features/simulator/InterviewTimer.tsx';
import { useSpokenWords } from '../../features/transcripts/useSpokenWords.ts';
import { useHeardWords } from '../../features/simulator/useHeardWords.ts';
import { useInterview } from '../../features/simulator/useInterview.ts';
import { useSettings } from '../../features/settings/settings.ts';
import { useSession } from '../../features/auth/session.ts';
import { SessionMicBar } from '../../features/recordings/SessionMicBar.tsx';
import { useRecorderPhase } from '../../features/recordings/useRecorderPhase.ts';
import { useSessionMic } from '../../features/recordings/useSessionMic.ts';
import { isApiError, messageFor } from '../../lib/api/errors.ts';
import type { MonacoApi } from '../../lib/monaco/load.ts';
import type { RunKind } from '../../lib/contracts/sessionEvents.ts';
import {
  type RunCase,
  RunnerBusyError,
  type RunnerOptions,
  RunnerStoppedError,
  RunnerUnavailableError,
  type RunResult,
  useRunner,
} from '../../lib/runner/index.ts';
import { storableCode } from '../../lib/storableText.ts';
import { useMediaQuery } from '../../lib/useMediaQuery.ts';
import { toast } from '../../stores/toasts.ts';

const TOO_LARGE =
  'Your code is longer than 64 KB, so it cannot be saved or run. Make it shorter to carry on.';

function codeBytes(code: string): number {
  return new TextEncoder().encode(code).length;
}

/** Why a run could not happen, in words for the learner. */
function runProblem(error: unknown): string {
  if (error instanceof CodeTooLargeError) return TOO_LARGE;
  if (error instanceof RunnerUnavailableError) {
    return `Python could not start in this browser, so your code was not run. ${error.message}`;
  }
  if (error instanceof RunnerStoppedError) return 'You stopped this run, so it has no result.';
  if (error instanceof RunnerBusyError)
    return 'Your code is already running. Wait for it to finish.';
  if (isApiError(error)) return messageFor(error);
  return 'Your code could not be run. Try again.';
}

interface RoomProps {
  readonly detail: SessionDetail;
  readonly problem: ProblemDetail;
  readonly recorder: SessionRecorder;
  readonly restored: Restored;
  readonly persistent: boolean;
  readonly upload: UploadState;
  readonly createWorker: RunnerOptions['createWorker'] | undefined;
  readonly loadEditor: EditorLoader | undefined;
  /** Mock interviews only. */
  readonly interview?: Interview;
}

type EditorLoader = (() => Promise<MonacoApi>) | null;

function Room({
  detail,
  problem,
  recorder,
  restored,
  persistent,
  upload,
  createWorker,
  loadEditor,
  interview,
}: RoomProps) {
  const navigate = useNavigate();
  const client = useQueryClient();
  const settings = useSettings();
  const wide = useMediaQuery(WIDE_QUERY);
  const { run, stop, status: runnerStatus } = useRunner(createWorker);
  const ids = {
    problem: useId(),
    code: useId(),
    tests: useId(),
    notes: useId(),
    interviewer: useId(),
  };

  const [code, setCode] = useState(restored.code);
  const [notes, setNotes] = useState(restored.notes[NOTES_ID] ?? '');
  const [notesOpen, setNotesOpen] = useState<'no' | 'yes' | 'asked'>(notes === '' ? 'no' : 'yes');
  const spoken = useSpokenWords();
  const notesSection = useRef<HTMLElement>(null);
  const interviewerSection = useRef<HTMLElement>(null);
  useEffect(() => {
    // The button that was pressed is gone, so the focus goes to what it opened.
    if (notesOpen === 'asked') notesSection.current?.querySelector('textarea')?.focus();
  }, [notesOpen]);
  const [revealed, setRevealed] = useState<ReadonlySet<string>>(
    () => new Set(restored.hintsRevealed),
  );
  const [outcome, setOutcome] = useState<Outcome | null>(null);
  const [runError, setRunError] = useState<string | null>(null);
  const [busy, setBusy] = useState<RunKind | null>(null);
  const [submitted, setSubmitted] = useState(detail.submitted);
  const [endOpen, setEndOpen] = useState(false);
  const [ending, setEnding] = useState(false);
  const [endError, setEndError] = useState<string | null>(null);
  const endTry = useRef(0);
  const userId = useSession().user?.id ?? '';
  const mic = useSessionMic(recorder, detail.id, userId);
  const recordingNow = useRecorderPhase(mic.control).kind === 'recording';
  useEffect(() => {
    interview?.recordingChanged(recordingNow);
  }, [interview, recordingNow]);
  const welcomed = useRef(false);

  const explainOnly = detail.mode === 'explain_only';
  const tooLarge = useMemo(() => codeBytes(code) > MAX_CODE_BYTES, [code]);
  const time = useCallback(() => recorder.time(), [recorder]);
  const hints = useMemo(
    () => parseHints(problem.hints).filter((hint) => hint.level <= detail.settings.max_hint_level),
    [problem.hints, detail.settings.max_hint_level],
  );
  const challenge =
    detail.mode === 'debug'
      ? (problem.debug_challenges.find((item) => item.id === detail.settings.challenge_id) ?? null)
      : null;

  useEffect(() => {
    if (!restored.resumed || welcomed.current) return;
    welcomed.current = true;
    toast.info('Welcome back. Your code and notes are as you left them.');
  }, [restored.resumed]);

  function changeCode(next: string) {
    setCode(next);
    recorder.codeChanged(next);
    interview?.codeChanged(next);
  }

  function changeNotes(next: string) {
    setNotesOpen((open) => (open === 'no' ? 'yes' : open));
    setNotes(next);
    recorder.noteChanged(NOTES_ID, next);
    interview?.noteChanged(next);
  }

  async function reveal(hint: Hint) {
    try {
      await recorder.revealHint(hint.id, hint.level);
      setRevealed((current) => new Set([...current, hint.id]));
    } catch (error) {
      toast.error(`The hint could not be opened. ${messageFor(error)}`);
      throw error;
    }
  }

  /** Save the code, run it against the cases, and record the run. Null if it could not run. */
  async function runCases(
    kind: RunKind,
    cases: readonly RunCase[],
    target: { functionName: string; checkMode: string },
  ): Promise<{ result: RunResult; runId: string; code: SavedCode } | null> {
    let started: Awaited<ReturnType<SessionRecorder['startRun']>>;
    try {
      started = await recorder.startRun(
        kind,
        cases.map((item) => item.case_id),
      );
    } catch (error) {
      setRunError(
        error instanceof CodeTooLargeError
          ? TOO_LARGE
          : `Your code could not be saved, so it was not run. ${messageFor(error)}`,
      );
      return null;
    }
    let result: RunResult;
    try {
      result = await run({
        code: started.code.source,
        function_name: target.functionName,
        check_mode: target.checkMode,
        cases,
      });
    } catch (error) {
      setRunError(runProblem(error));
      await recorder
        .failRun(started.runId, error instanceof Error ? error.message : 'The run failed.')
        .catch(() => undefined);
      return null;
    }
    recorder.completeRun(started.runId, kind, started.code.revision, result).catch(() => {
      toast.error('This run could not be saved to your session.');
    });
    interview?.ran(
      result.status === 'pass',
      started.code.revision,
      result.status === 'timeout' && result.passed > 0,
    );
    return { result, runId: started.runId, code: started.code };
  }

  async function runExamples() {
    if (busy !== null) return;
    setBusy('run');
    setRunError(null);
    try {
      const cases = problem.examples.map(({ case_id, input, expected }) => ({
        case_id,
        input,
        expected,
      }));
      const done = await runCases('run', cases, {
        functionName: detail.function_name,
        checkMode: detail.check_mode,
      });
      if (done === null) return;
      const position = new Map(cases.map((item, index) => [item.case_id, index + 1]));
      setOutcome({
        kind: 'run',
        source: done.code.source,
        result: done.result,
        rows: done.result.cases.map((item) =>
          asTestResult(item, { name: `Example ${String(position.get(item.case_id) ?? '')}` }),
        ),
      });
    } finally {
      setBusy(null);
    }
  }

  async function submit() {
    if (busy !== null) return;
    setBusy('submit');
    setRunError(null);
    try {
      let bundle: Awaited<ReturnType<typeof fetchJudgeBundle>>;
      try {
        bundle = await fetchJudgeBundle(detail.problem_id, detail.id);
      } catch (error) {
        setRunError(
          `The tests could not be loaded, so nothing was submitted. ${messageFor(error)}`,
        );
        return;
      }
      const tests = [...bundle.tests].sort((a, b) => a.position - b.position);
      const done = await runCases(
        'submit',
        tests.map(({ case_id, input, expected }) => ({ case_id, input, expected })),
        { functionName: bundle.function_name, checkMode: bundle.check_mode },
      );
      if (done === null) return;
      // Examples by number, as in the problem; hidden tests as "Hidden test: 2 of 6".
      const hiddenTotal = tests.filter((test) => !test.visible).length;
      let examples = 0;
      let hidden = 0;
      const names = new Map(
        tests.map((test) => [
          test.case_id,
          test.visible
            ? { name: `Example ${String((examples += 1))}` }
            : { name: `${String((hidden += 1))} of ${String(hiddenTotal)}`, hidden: true },
        ]),
      );
      setOutcome({
        kind: 'submit',
        source: done.code.source,
        result: done.result,
        rows: done.result.cases.map((item) =>
          asTestResult(item, names.get(item.case_id) ?? { name: item.case_id }),
        ),
      });
      setSubmitted(true);
      await recorder.submitted(done.code, done.runId).catch(() => {
        toast.error('Your submission could not be saved to your session.');
      });
    } finally {
      setBusy(null);
    }
  }

  async function endSession(leaveOut = false) {
    endTry.current += 1;
    const attempt = endTry.current;
    setEnding(true);
    setEndError(null);
    interview?.stopSpeaking();
    try {
      await mic.end();
      if (leaveOut) await recorder.leaveOutUnsaved();
      const lastSeq = await recorder.end();
      // The learner went back to work while this waited for the connection.
      if (attempt !== endTry.current) return;
      await finishSession(detail.id, lastSeq);
      await forgetRecorder(detail.id, recorder);
      await Promise.all([
        client.invalidateQueries({ queryKey: practiceKeys.sessions }),
        client.invalidateQueries({ queryKey: ['problems'] }),
        client.invalidateQueries({ queryKey: [DASHBOARD] }),
      ]);
      void navigate(`/practice/session/${detail.id}/processing`);
    } catch (error) {
      if (attempt === endTry.current) {
        setEndError(`The session could not be ended. ${messageFor(error)}`);
        setEnding(false);
      }
    }
  }

  function keepWorking() {
    endTry.current += 1;
    setEndOpen(false);
    setEnding(false);
    setEndError(null);
  }

  const fontSize = settings.data?.editor_font_size;
  // The notes stay out of the way only when the voice is enough for the feedback.
  const spokenOnly =
    detail.settings.answer_mode === 'mic' && spoken === 'counts' && notesOpen === 'no';
  let runnerText = '';
  if (busy !== null && runnerStatus === 'idle') {
    runnerText = busy === 'submit' ? 'Getting the tests…' : 'Saving your code…';
  } else if (runnerStatus === 'starting') {
    runnerText = 'Starting Python. The first time, this downloads about 6 MB.';
  } else if (runnerStatus === 'running') {
    runnerText = busy === 'submit' ? 'Running all the tests…' : 'Running the examples…';
  }

  const problemPane = (
    <section aria-labelledby={ids.problem}>
      <ProblemPane
        problem={problem}
        headingId={ids.problem}
        hints={interview === undefined ? hints : null}
        revealed={revealed}
        onReveal={reveal}
      />
    </section>
  );

  const interviewerPane = interview && (
    <section
      ref={interviewerSection}
      aria-labelledby={ids.interviewer}
      tabIndex={-1}
      className="rounded-control"
    >
      <InterviewerPane
        interview={interview}
        headingId={ids.interviewer}
        onFinish={() => {
          setEndOpen(true);
        }}
      />
      <Jump to={notesSection}>Go to your notes</Jump>
    </section>
  );

  const notesPane = (
    <section
      ref={notesSection}
      aria-labelledby={ids.notes}
      tabIndex={-1}
      className="flex min-h-full flex-col gap-2 rounded-control"
    >
      <h2 id={ids.notes} className="text-lg">
        Notes
      </h2>
      {spokenOnly ? (
        <div className="flex flex-col items-start gap-3">
          <p>
            You are explaining out loud. Your words become text after the session, and the feedback
            reads them.
          </p>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => {
              setNotesOpen('asked');
            }}
          >
            Write notes too
          </Button>
        </div>
      ) : (
        <Textarea
          label={explainOnly ? 'Your explanation' : 'Your notes'}
          labelHidden={!explainOnly}
          fill={wide}
          hint={
            explainOnly
              ? 'Explain how you would solve it: the approach, why it works, and its time and space cost. It saves as you type.'
              : 'Your approach, why it works, and its time and space cost. Saves as you type.'
          }
          value={notes}
          maxLength={MAX_NOTE_CHARS}
          rows={explainOnly ? 14 : 6}
          required={false}
          onChange={(event) => {
            changeNotes(event.target.value);
          }}
          onBlur={() => {
            recorder.saveNote(NOTES_ID).catch(() => undefined);
          }}
        />
      )}
      {interview && <Jump to={interviewerSection}>Back to the interviewer</Jump>}
    </section>
  );

  const codePane = explainOnly ? undefined : (
    <section aria-labelledby={ids.code} className="flex min-h-0 flex-1 flex-col gap-3">
      <h2 id={ids.code} className="text-lg">
        Your code
      </h2>
      {detail.mode === 'debug' && (
        <p className="rounded-control border border-warn bg-warn-soft p-3 text-sm">
          <span className="font-semibold">
            Debugging{challenge === null ? '' : `: ${challenge.title}`}.
          </span>{' '}
          This code has a bug. Find it, fix it, and explain in your notes what went wrong.
        </p>
      )}
      <CodeEditor
        label="Solution in Python"
        value={code}
        onChange={changeCode}
        fill={wide}
        lines={18}
        {...(fontSize === undefined ? {} : { fontSize })}
        {...(loadEditor === undefined ? {} : { loader: loadEditor })}
        onBlur={() => {
          recorder.saveAll('blur').catch(() => undefined);
        }}
      />
      {tooLarge && (
        <p role="alert" className="flex items-start gap-2 text-sm font-semibold text-bad">
          <Icon name="alert" className="mt-0.5 shrink-0" />
          {TOO_LARGE}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <Button
          variant="secondary"
          onClick={() => {
            void runExamples();
          }}
          loading={busy === 'run'}
          disabled={busy === 'submit'}
        >
          <Icon name="play" />
          Run examples
        </Button>
        <Button
          onClick={() => {
            void submit();
          }}
          loading={busy === 'submit'}
          disabled={busy === 'run'}
        >
          Submit
        </Button>
        {runnerStatus !== 'idle' && (
          <Button variant="ghost" onClick={stop}>
            Stop
          </Button>
        )}
        <p role="status" className={HINT}>
          {runnerText}
        </p>
      </div>
    </section>
  );

  const testsPane = explainOnly ? undefined : (
    <section aria-labelledby={ids.tests}>
      <ResultsPane
        headingId={ids.tests}
        outcome={outcome}
        changed={outcome !== null && outcome.source !== storableCode(code)}
        error={runError}
        exampleCount={problem.examples.length}
        hiddenCount={problem.hidden_test_count}
      />
    </section>
  );

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3 border-b border-rule pb-3">
        <div className="flex min-w-0 flex-col gap-1">
          <p className="text-sm">
            {interview ? (
              <TextLink to="/simulator">Interview simulator</TextLink>
            ) : (
              <TextLink to="/practice">Problems</TextLink>
            )}
          </p>
          <h1 className="text-2xl">{detail.problem_title}</h1>
        </div>
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
          {/* An interview says so in the link above its title. */}
          {!interview && <Badge tone="info">{MODE_LABELS[detail.mode].name}</Badge>}
          {interview ? (
            <InterviewTimer interview={interview} recorder={recorder} />
          ) : (
            <SessionTimer time={time} limitMinutes={detail.settings.timer_minutes ?? null} />
          )}
          <SaveStatus
            upload={upload}
            onRetry={() => {
              recorder.retryUpload();
            }}
            onLeaveOut={() => {
              recorder.leaveOutUnsaved().catch((error: unknown) => {
                toast.error(messageFor(error));
              });
            }}
          />
          <Button
            variant="secondary"
            onClick={() => {
              setEndOpen(true);
            }}
          >
            End session
          </Button>
        </div>
      </div>

      {upload.kind === 'unstored' && (
        <p className="flex items-start gap-2 rounded-control border border-bad bg-bad-soft p-3 text-sm">
          <Icon name="alert" className="mt-0.5 shrink-0 text-bad" />
          {UNSTORED}
        </p>
      )}

      {!persistent && (
        <p className="flex items-start gap-2 rounded-control border border-warn bg-warn-soft p-3 text-sm">
          <Icon name="alert" className="mt-0.5 shrink-0" />
          This browser is not keeping a copy of your work on this device (private browsing can do
          this). Your work is sent as you go, but anything not sent yet is lost if you close or
          reload the page while offline.
        </p>
      )}

      {detail.settings.answer_mode !== 'text' && userId !== '' && (
        <SessionMicBar mic={mic} sessionId={detail.id} resumed={restored.resumed} />
      )}

      <RoomPanes
        interviewer={interviewerPane}
        problem={problemPane}
        code={codePane}
        tests={testsPane}
        notes={notesPane}
      />

      <EndSessionDialog
        open={endOpen}
        onClose={keepWorking}
        onConfirm={() => {
          void endSession();
        }}
        ending={ending}
        upload={upload}
        onLeaveOut={() => {
          void endSession(true);
        }}
        onRetry={() => {
          recorder.retryUpload();
        }}
        error={endError}
        notSubmitted={!explainOnly && !submitted}
      />
    </div>
  );
}

/** The room with the interviewer in it, once their lines have loaded. */
function InterviewRoom(props: RoomProps) {
  const script = useInterviewScript(props.detail.id);
  if (script.isPending) return <Skeleton label="Opening your interview" lines={8} />;
  if (script.isError) {
    return (
      <div className="flex max-w-3xl flex-col gap-6">
        <h1 className="text-3xl">{props.detail.problem_title}</h1>
        <ErrorState
          title="The interviewer could not be loaded"
          error={script.error}
          onRetry={() => {
            void script.refetch();
          }}
        />
      </div>
    );
  }
  return <StartedInterview {...props} script={script.data} />;
}

function StartedInterview({
  script,
  ...props
}: RoomProps & { readonly script: Parameters<typeof useInterview>[0] }) {
  const interview = useInterview(script, props.detail, props.recorder, props.restored);
  useHeardWords(interview, props.detail.id);
  return <Room {...props} interview={interview} />;
}

function SessionClosed({ detail }: { readonly detail: SessionDetail }) {
  return (
    <div className="flex max-w-3xl flex-col gap-6">
      <h1 className="text-3xl">{detail.problem_title}</h1>
      <Card title="This session has ended">
        <p>It is saved with its code, notes, runs and any recordings.</p>
        <div className="flex flex-wrap gap-3">
          <ButtonLink to={`/review/${detail.id}`}>Replay it and see the feedback</ButtonLink>
          <ButtonLink to={againPath(detail)} variant="secondary">
            Practise this problem again
          </ButtonLink>
        </div>
      </Card>
      <LeftBehindNotice detail={detail} />
    </div>
  );
}

interface PracticeRoomPageProps {
  /** For tests: a fake worker in place of Python. */
  readonly createWorker?: RunnerOptions['createWorker'];
  /** For tests: null gives the plain text editor in place of Monaco. */
  readonly loadEditor?: EditorLoader;
}

export function PracticeRoomPage({ createWorker, loadEditor }: PracticeRoomPageProps) {
  const { sessionId } = useParams();
  const session = useSessionDetail(sessionId);
  const detail = session.data;
  const problem = useProblem(detail?.status === 'active' ? detail.problem_id : undefined);
  const recording = useSessionRecorder(detail);

  if (session.isPending) return <Skeleton label="Opening your session" lines={8} />;
  if (session.isError) {
    return (
      <div className="flex max-w-3xl flex-col gap-6">
        <h1 className="text-3xl">Practice session</h1>
        <ErrorState
          title="This session could not be opened"
          error={session.error}
          onRetry={() => {
            void session.refetch();
          }}
        />
        <p>
          <TextLink to="/practice">Back to the problems</TextLink>
        </p>
      </div>
    );
  }
  const current = session.data;
  if (current.status !== 'active') return <SessionClosed detail={current} />;
  if (problem.isPending) return <Skeleton label="Opening your session" lines={8} />;
  if (problem.isError) {
    return (
      <div className="flex max-w-3xl flex-col gap-6">
        <h1 className="text-3xl">{current.problem_title}</h1>
        <ErrorState
          title="The problem could not be loaded"
          error={problem.error}
          onRetry={() => {
            void problem.refetch();
          }}
        />
      </div>
    );
  }

  const { status } = recording;
  if (status.kind === 'opening') return <Skeleton label="Opening your session" lines={8} />;
  if (status.kind === 'elsewhere') {
    return (
      <div className="flex max-w-3xl flex-col gap-6">
        <h1 className="text-3xl">{current.problem_title}</h1>
        <Card title="This session is open in another tab">
          <p>
            A session can be open in one tab at a time, so that nothing is recorded twice. Close it
            in the other tab or window, then try again here.
          </p>
          <div>
            <Button onClick={recording.tryAgain}>Try again</Button>
          </div>
        </Card>
      </div>
    );
  }
  if (status.kind === 'failed') {
    return (
      <div className="flex max-w-3xl flex-col gap-6">
        <h1 className="text-3xl">{current.problem_title}</h1>
        <ErrorState
          title="This session could not be opened on this page"
          message={status.message}
          onRetry={recording.tryAgain}
        />
      </div>
    );
  }
  const RoomFor = current.mode === 'simulator' ? InterviewRoom : Room;
  return (
    <RoomFor
      detail={current}
      problem={problem.data}
      recorder={status.recorder}
      restored={status.restored}
      persistent={status.persistent}
      upload={recording.upload}
      createWorker={createWorker}
      loadEditor={loadEditor}
    />
  );
}
