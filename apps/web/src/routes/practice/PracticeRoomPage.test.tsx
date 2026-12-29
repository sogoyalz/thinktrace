import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { deviceOutbox } from '../../features/practice/recorder/outbox.ts';
import { closeAllRecorders } from '../../features/practice/useSessionRecorder.ts';
import type { SessionDetail } from '../../features/practice/api.ts';
import { sha256Hex } from '../../features/practice/recorder/recorder.ts';
import { apiError, type Handler, LEARNER, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { interviewScript } from '../../test/interview.ts';
import {
  BUNDLE,
  FakeEvents,
  FakePython,
  PROBLEM,
  SESSION_ID,
  STARTER,
  sessionDetail,
} from '../../test/practice.ts';
import { renderRoutes } from '../../test/render.tsx';
import { screenIsWide } from '../../test/screen.ts';
import { useToasts } from '../../stores/toasts.ts';
import { PracticeRoomPage } from './PracticeRoomPage.tsx';

const SOLUTION = 'def pair_sum(nums, target):\n    return [0, 1]\n';

function setup(
  detail: SessionDetail = sessionDetail(),
  options: { statuses?: Record<string, 'pass' | 'fail'>; extra?: Record<string, Handler> } = {},
) {
  const server = new FakeEvents();
  const api = signedInAs(LEARNER, {
    [`GET /api/v1/sessions/${SESSION_ID}`]: () => Response.json(detail),
    'GET /api/v1/problems/pair-sum': () => Response.json(PROBLEM),
    'GET /api/v1/problems/pair-sum/judge-bundle': () => Response.json(BUNDLE),
    ...server.handlers(),
    ...options.extra,
  });
  const workers: FakePython[] = [];
  const view = renderRoutes(
    [
      {
        path: '/practice/session/:sessionId',
        element: (
          <PracticeRoomPage
            loadEditor={null}
            createWorker={() => {
              const worker = new FakePython(options.statuses);
              workers.push(worker);
              return worker;
            }}
          />
        ),
      },
      { path: '/practice/session/:sessionId/processing', element: <h1>Processing page</h1> },
    ],
    `/practice/session/${SESSION_ID}`,
  );
  return { ...view, server, api, workers, user: userEvent.setup() };
}

beforeEach(() => {
  screenIsWide(false);
});

async function opened() {
  await screen.findByRole('heading', { level: 1, name: 'Pair Sum' });
  return screen.getByRole('textbox', { name: 'Solution in Python' });
}

afterEach(async () => {
  await closeAllRecorders();
  await (await deviceOutbox()).clear(SESSION_ID);
});

describe('PracticeRoomPage', () => {
  it('opens the session with the problem, the starting code and the notes, and records the start', async () => {
    const { container, server } = setup();
    const editor = await opened();
    expect(editor).toHaveValue(STARTER);
    expect(screen.getByRole('heading', { level: 2, name: 'Problem' })).toBeVisible();
    expect(
      screen.getByText('def pair_sum(nums: list[int], target: int) -> list[int]:'),
    ).toBeVisible();
    expect(screen.getByText('Solve and explain')).toBeVisible();
    expect(screen.getByRole('textbox', { name: 'Your notes' })).toHaveValue('');
    // The same constraint in another case is listed once.
    expect(screen.getAllByText(/an index may not be used twice/i)).toHaveLength(1);
    await waitFor(() => {
      expect(server.types()).toEqual(['session.started', 'code.snapshot']);
    });
    expect(server.events[0]).toMatchObject({
      seq: 1,
      payload: { mode: 'practice', problem_id: 'pair-sum', problem_version: 1 },
    });
    expect(server.events[1]?.payload).toMatchObject({
      reason: 'start',
      revision: 1,
      source: STARTER,
      sha256: await sha256Hex(STARTER),
    });
    expect(await screen.findByText('Saved')).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('runs the examples: saves the code first, then records the run and shows the results', async () => {
    const { server, user, workers } = setup(sessionDetail(), {
      statuses: { 'example-none': 'fail' },
    });
    const editor = await opened();
    await user.clear(editor);
    await user.type(editor, 'x = 1');
    await user.click(screen.getByRole('button', { name: 'Run examples' }));

    const results = await screen.findByRole('region', { name: 'Test results' });
    expect(within(results).getByRole('status')).toHaveTextContent('1 of 2 tests passed');
    expect(within(results).getByText('Example 1')).toBeVisible();
    expect(within(results).getByText('Example 2')).toBeVisible();
    expect(workers[0]?.sent[0]?.request).toMatchObject({
      code: 'x = 1',
      function_name: 'pair_sum',
      check_mode: 'valid-pair',
      cases: [{ case_id: 'example-basic' }, { case_id: 'example-none' }],
    });
    await waitFor(() => {
      expect(server.types().slice(2)).toEqual(['code.snapshot', 'run.requested', 'run.completed']);
    });
    const requested = server.last('run.requested');
    // Clicking the button took focus from the editor, which saved the code; the run uses that
    // revision rather than writing the same code again.
    expect(server.events[2]?.payload).toMatchObject({
      reason: 'blur',
      revision: 2,
      source: 'x = 1',
    });
    expect(requested?.payload).toMatchObject({
      kind: 'run',
      revision: 2,
      case_ids: ['example-basic', 'example-none'],
    });
    expect(server.last('run.completed')?.payload).toMatchObject({
      run_id: requested?.payload.run_id,
      kind: 'run',
      status: 'fail',
      passed: 1,
      total: 2,
    });
  });

  it('submits: runs every test from the judge bundle, hides the hidden ones and records the submission', async () => {
    const { container, server, user, workers } = setup();
    const editor = await opened();
    await user.clear(editor);
    await user.click(editor);
    await user.paste(SOLUTION);
    await user.click(screen.getByRole('button', { name: 'Submit' }));

    expect(await screen.findByText('Submitted. Your solution passed all 3 tests.')).toBeVisible();
    const results = screen.getByRole('region', { name: 'Test results' });
    expect(within(results).getByText('Hidden test: 1 of 1')).toBeVisible();
    expect(workers[0]?.sent[0]?.request.cases.map((testCase) => testCase.case_id)).toEqual([
      'example-basic',
      'example-none',
      'late-pair',
    ]);
    await waitFor(() => {
      expect(server.types().slice(-3)).toEqual([
        'run.requested',
        'run.completed',
        'session.submitted',
      ]);
    });
    const runId = server.last('run.requested')?.payload.run_id;
    expect(server.last('session.submitted')?.payload).toEqual({
      revision: 2,
      sha256: await sha256Hex(SOLUTION),
      run_id: runId,
    });
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('says when the results are of older code', async () => {
    const { user } = setup();
    const editor = await opened();
    await user.click(screen.getByRole('button', { name: 'Run examples' }));
    await screen.findByRole('region', { name: 'Test results' });
    const changed = /You have changed your code since/;
    expect(screen.queryByText(changed)).not.toBeInTheDocument();
    await user.type(editor, '#');
    expect(screen.getByText(changed)).toBeVisible();
    await user.type(editor, '{Backspace}');
    expect(screen.queryByText(changed)).not.toBeInTheDocument();
    await user.type(editor, '# better');
    await user.click(screen.getByRole('button', { name: 'Run examples' }));
    await waitFor(() => {
      expect(screen.queryByText(changed)).not.toBeInTheDocument();
    });
  });

  it('stops a run that is going, records that it has no result, and can run again', async () => {
    const answer = vi
      .spyOn(FakePython.prototype, 'postMessage')
      .mockImplementation(() => undefined);
    const { user, server } = setup();
    await opened();
    expect(screen.queryByRole('button', { name: 'Stop' })).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Run examples' }));
    await user.click(await screen.findByRole('button', { name: 'Stop' }));
    expect(await screen.findByText('You stopped this run, so it has no result.')).toBeVisible();
    await waitFor(() => {
      expect(server.last('run.failed')?.payload.run_id).toBe(
        server.last('run.requested')?.payload.run_id,
      );
    });
    expect(server.last('run.completed')).toBeUndefined();
    answer.mockRestore();
    await user.click(screen.getByRole('button', { name: 'Run examples' }));
    expect(await screen.findByRole('region', { name: 'Test results' })).toBeVisible();
    expect(screen.queryByText(/You stopped this run/)).not.toBeInTheDocument();
  });

  it('says so when the tests cannot be loaded, and runs nothing', async () => {
    const { server, user, workers } = setup(sessionDetail(), {
      extra: {
        'GET /api/v1/problems/pair-sum/judge-bundle': () =>
          apiError(503, 'unavailable', 'ThinkTrace is not available right now.'),
      },
    });
    await opened();
    await user.click(screen.getByRole('button', { name: 'Submit' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'The tests could not be loaded, so nothing was submitted. ThinkTrace is not available right now.',
    );
    expect(workers).toHaveLength(0);
    expect(server.types()).not.toContain('run.requested');
  });

  it('opens hints one at a time, up to the level set, and moves focus to each one', async () => {
    const { server, user } = setup();
    await opened();
    await user.click(screen.getByRole('button', { name: 'Show hint 1 of 2' }));
    const first = await screen.findByText('Which other value would complete the pair?');
    await waitFor(() => {
      expect(first.closest('p')).toHaveFocus();
    });
    await user.click(screen.getByRole('button', { name: 'Show hint 2 of 2' }));
    expect(await screen.findByText('Store each value with its position as you go.')).toBeVisible();
    expect(screen.getByText('You have opened every hint for this session.')).toBeVisible();
    await waitFor(() => {
      expect(
        server.events.filter((event) => event.type === 'hint.revealed').map((e) => e.payload),
      ).toEqual([
        { hint_id: 'hint-1', level: 1 },
        { hint_id: 'hint-2', level: 2 },
      ]);
    });
  });

  it('offers only the hints the session allows, or none', async () => {
    setup(
      sessionDetail({
        settings: {
          answer_mode: 'text',
          max_hint_level: 0,
          timer_minutes: null,
          challenge_id: null,
        },
      }),
    );
    await opened();
    expect(screen.getByText('Hints are turned off for this session.')).toBeVisible();
    expect(screen.queryByRole('button', { name: /Show hint/ })).not.toBeInTheDocument();
  });

  it('saves the notes when the box loses focus', async () => {
    const { server, user } = setup();
    await opened();
    await user.type(
      screen.getByRole('textbox', { name: 'Your notes' }),
      'Use a map of seen values.',
    );
    await user.tab();
    await waitFor(() => {
      expect(server.last('candidate.note')?.payload).toEqual({
        note_id: 'notes',
        text: 'Use a map of seen values.',
        source: 'typed',
      });
    });
  });

  it('carries on after a reload with the saved code, notes and hints, and records the gap', async () => {
    const code = 'def pair_sum(nums, target):\n    return []\n';
    const { server } = setup(
      sessionDetail({
        resume: {
          last_seq: 6,
          last_t_ms: 42_000,
          code: { revision: 3, source: code, sha256: await sha256Hex(code) },
          notes: { notes: 'My plan so far.' },
          hints_revealed: ['hint-1'],
          interview_steps: [],
          mic: { last_segment_no: 0, open: null },
        },
      }),
    );
    expect(await opened()).toHaveValue(code);
    expect(screen.getByRole('textbox', { name: 'Your notes' })).toHaveValue('My plan so far.');
    expect(screen.getByText('Which other value would complete the pair?')).toBeVisible();
    expect(screen.getByRole('button', { name: 'Show hint 2 of 2' })).toBeVisible();
    await waitFor(() => {
      expect(useToasts.getState().toasts.map((toast) => toast.message)).toContain(
        'Welcome back. Your code and notes are as you left them.',
      );
    });
    await waitFor(() => {
      expect(server.events).toHaveLength(1);
    });
    expect(server.events[0]).toMatchObject({
      seq: 7,
      type: 'session.gap',
      payload: { reason: 'reload', previous_t_ms: 42_000 },
    });
    // The session clock carries on from where it stopped, and it is a real clock: the event can
    // be recorded some milliseconds after the page opened.
    const resumedAt = server.events[0]?.t_ms ?? 0;
    expect(resumedAt).toBeGreaterThanOrEqual(42_000);
    expect(resumedAt).toBeLessThan(47_000);
  });

  it('shows the time left, and says when time is up', async () => {
    setup(
      sessionDetail({
        settings: { answer_mode: 'text', max_hint_level: 2, timer_minutes: 1, challenge_id: null },
        resume: {
          last_seq: 2,
          last_t_ms: 61_000,
          code: null,
          notes: {},
          hints_revealed: [],
          interview_steps: [],
          mic: { last_segment_no: 0, open: null },
        },
      }),
    );
    await opened();
    expect(screen.getByText('Time is up', { selector: '[aria-hidden="true"]' })).toBeVisible();
    expect(
      screen.getByText(/Time is up\. You can keep working, or end the session/),
    ).toBeInTheDocument();
  });

  it('says when the server refuses the work, and lets the learner try again', async () => {
    const { server, user } = setup();
    server.refuse = () => apiError(422, 'invalid_event', 'An event did not match the contract.');
    await opened();
    expect(await screen.findByText('Not saved')).toBeVisible();
    expect(
      screen.getByText(/Your work could not be saved\. An event did not match the contract\./),
    ).toBeInTheDocument();
    server.refuse = null;
    await user.click(screen.getByRole('button', { name: 'Try saving again' }));
    expect(await screen.findByText('Saved')).toBeVisible();
    expect(server.types()).toEqual(['session.started', 'code.snapshot']);
  });

  it('ends the session: sends everything, finishes it and goes on to the review', async () => {
    const { server, user, router } = setup();
    await opened();
    await user.click(screen.getByRole('button', { name: 'End session' }));
    const dialog = screen.getByRole('dialog', { name: 'End this session?' });
    expect(
      within(dialog).getByText(
        'You have not submitted a solution. You can still end the session without one.',
      ),
    ).toBeVisible();
    await user.click(within(dialog).getByRole('button', { name: 'End session' }));
    expect(await screen.findByRole('heading', { name: 'Processing page' })).toBeVisible();
    expect(router.state.location.pathname).toBe(`/practice/session/${SESSION_ID}/processing`);
    expect(server.types().at(-1)).toBe('session.ended');
    expect(server.finishedWith).toBe(server.events.at(-1)?.seq);
    expect(await (await deviceOutbox()).pending(SESSION_ID)).toEqual([]);
  });

  it('keeps the learner in the room when the session cannot be ended', async () => {
    const { user } = setup(sessionDetail(), {
      extra: {
        [`POST /api/v1/sessions/${SESSION_ID}/finish`]: () =>
          apiError(409, 'events_missing', 'Some events have not arrived yet.'),
      },
    });
    await opened();
    await user.click(screen.getByRole('button', { name: 'End session' }));
    const dialog = screen.getByRole('dialog', { name: 'End this session?' });
    await user.click(within(dialog).getByRole('button', { name: 'End session' }));
    expect(await within(dialog).findByRole('alert')).toHaveTextContent(
      'The session could not be ended. Some events have not arrived yet.',
    );
    await user.click(within(dialog).getByRole('button', { name: 'Keep working' }));
    expect(screen.getByRole('textbox', { name: 'Solution in Python' })).toBeVisible();
  });

  it('in explain-only mode shows the problem and the explanation, without an editor or tests', async () => {
    const { container } = setup(sessionDetail({ mode: 'explain_only' }));
    await screen.findByRole('heading', { level: 1, name: 'Pair Sum' });
    expect(screen.getByRole('textbox', { name: 'Your explanation' })).toBeVisible();
    expect(screen.queryByRole('textbox', { name: 'Solution in Python' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Run examples' })).not.toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Tests' })).not.toBeInTheDocument();
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('in debug mode starts from the code with the bug, and says what to do', async () => {
    const buggy = 'def pair_sum(nums, target):\n    return [0, 0]\n';
    setup(
      sessionDetail({
        mode: 'debug',
        starting_code: buggy,
        settings: {
          answer_mode: 'text',
          max_hint_level: 2,
          timer_minutes: null,
          challenge_id: 'pair-sum-bug-1',
        },
      }),
    );
    expect(await opened()).toHaveValue(buggy);
    expect(screen.getByText(/Debugging: Pairs that reuse one index\./)).toBeVisible();
  });

  it('says when another tab has the session open', async () => {
    const request = vi.fn((_name: string, _options: unknown, callback: (lock: null) => unknown) =>
      Promise.resolve(callback(null)),
    );
    Object.defineProperty(navigator, 'locks', { configurable: true, value: { request } });
    try {
      const { user } = setup();
      expect(
        await screen.findByRole('heading', { name: 'This session is open in another tab' }),
      ).toBeVisible();
      expect(screen.queryByRole('textbox', { name: 'Solution in Python' })).not.toBeInTheDocument();
      await user.click(screen.getByRole('button', { name: 'Try again' }));
      expect(request.mock.calls.length).toBeGreaterThan(4);
    } finally {
      Reflect.deleteProperty(navigator, 'locks');
    }
  });

  it('opens side by side in a browser that keeps nothing for this site', async () => {
    vi.spyOn(window, 'localStorage', 'get').mockImplementation(() => {
      throw new DOMException('denied', 'SecurityError');
    });
    screenIsWide(true);
    setup();
    await opened();
    expect(screen.getByRole('group', { name: 'Pane sizes' })).toBeInTheDocument();
  });

  it('on a wide screen, puts the panes side by side, with dividers and size buttons', async () => {
    screenIsWide(true);
    const { user } = setup();
    await screen.findByRole('heading', { level: 1, name: 'Pair Sum' });
    expect(
      screen.getAllByRole('separator').map((separator) => separator.getAttribute('aria-label')),
    ).toEqual([
      'Resize the problem and code panes',
      'Resize the code and tests panes',
      'Resize the tests and notes panes',
    ]);
    const sizes = screen.getByRole('group', { name: 'Pane sizes' });
    expect(
      within(sizes)
        .getAllByRole('button')
        .map((button) => button.textContent),
    ).toEqual(['Default', 'Wider code', 'Wider problem', 'Wider notes']);
    await user.click(within(sizes).getByRole('button', { name: 'Wider code' }));
    expect(screen.getByRole('textbox', { name: 'Solution in Python' })).toBeInTheDocument();
  });

  it('shows an ended session as saved, with no editor', async () => {
    setup(sessionDetail({ status: 'review_ready', ended_at: '2026-12-17T10:20:00Z' }));
    expect(await screen.findByRole('heading', { name: 'This session has ended' })).toBeVisible();
    expect(screen.getByRole('link', { name: 'Replay it and see the feedback' })).toHaveAttribute(
      'href',
      `/review/${SESSION_ID}`,
    );
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
  });
});

describe('PracticeRoomPage when work cannot be kept', () => {
  async function waitingHere(text: string) {
    const outbox = await deviceOutbox();
    const event = {
      schema_version: 1 as const,
      event_id: '0193b3a0-0000-7000-9000-000000000001',
      seq: 7,
      t_ms: 5000,
      type: 'candidate.note' as const,
      payload: { note_id: 'notes', text, source: 'typed' as const },
    };
    await outbox.add({ session_id: SESSION_ID, seq: 7, event }, Date.now());
    return outbox;
  }
  const ended = sessionDetail({ status: 'review_ready', ended_at: '2026-12-17T10:20:00Z' });

  it('says so when this browser cannot store an edit, and stops saying so when it can', async () => {
    const outbox = await deviceOutbox();
    const { user } = setup();
    await opened();
    const add = vi.spyOn(outbox, 'add').mockRejectedValue(new Error('QuotaExceededError'));
    const notes = screen.getByRole('textbox', { name: 'Your notes' });
    await user.type(notes, 'x');
    await user.tab();
    expect(await screen.findByText('Newest edits not saved')).toBeVisible();
    expect(screen.queryByText('Saved')).not.toBeInTheDocument();
    add.mockRestore();
    await user.type(notes, 'y');
    await user.click(screen.getByRole('textbox', { name: 'Solution in Python' }));
    await user.tab();
    expect(await screen.findByText('Saved', undefined, { timeout: 8000 })).toBeVisible();
    expect(screen.queryByText('Newest edits not saved')).not.toBeInTheDocument();
  }, 15_000);

  it('shows work that an ended session does not have, until it is removed', async () => {
    const outbox = await waitingHere('Written on the train.');
    const { user, container } = setup(ended, {
      extra: {
        [`POST /api/v1/sessions/${SESSION_ID}/events`]: () =>
          apiError(409, 'session_not_active', 'This session has ended.'),
      },
    });
    expect(await screen.findByRole('textbox', { name: 'Your notes on this device' })).toHaveValue(
      'Written on the train.',
    );
    expect(await axeViolations(container)).toEqual([]);
    await user.click(screen.getByRole('button', { name: 'Remove it from this device' }));
    await waitFor(() => {
      expect(screen.queryByText(/work that is not in the session/)).not.toBeInTheDocument();
    });
    expect(await outbox.pending(SESSION_ID)).toEqual([]);
  });

  it('quietly forgets work the ended session already has', async () => {
    const outbox = await waitingHere('Already there.');
    setup({
      ...ended,
      resume: { ...ended.resume, last_seq: 7, notes: { notes: 'Already there.' } },
    });
    await screen.findByRole('heading', { name: 'This session has ended' });
    await waitFor(async () => {
      expect(await outbox.pending(SESSION_ID)).toEqual([]);
    });
    expect(screen.queryByText(/work that is not in the session/)).not.toBeInTheDocument();
  });
});

describe('PracticeRoomPage in a mock interview', () => {
  const INTERVIEW = sessionDetail({ mode: 'simulator' });

  function interview(detail: SessionDetail = INTERVIEW, user = LEARNER as typeof LISTENER) {
    const view = setup(detail, {
      extra: {
        'GET /api/v1/auth/me': () => Response.json(user),
        [`GET /api/v1/sessions/${SESSION_ID}/interview`]: () => Response.json(interviewScript()),
      },
    });
    const press = async (...names: string[]) => {
      for (const name of names) await view.user.click(await screen.findByRole('button', { name }));
    };
    return { ...view, press };
  }

  const LISTENER = { ...LEARNER, can_play_audio: true as boolean };

  it('runs from start to finish, with the tests answered by the interviewer', async () => {
    const { container, server, press } = interview();
    await opened();
    expect(screen.queryByRole('heading', { name: 'Hints' })).not.toBeInTheDocument();
    expect(screen.queryByText(/Time so far/)).not.toBeInTheDocument();
    await press('Start the interview');
    expect(screen.getByRole('log', { name: 'Conversation' })).toHaveTextContent(
      'Line ivb-open-01.',
    );
    expect(screen.getByText('Stage 1 of 6: Understanding')).toBeVisible();
    expect(screen.getByText(/Time so far/)).toBeInTheDocument();
    // The button just pressed is gone, so the keyboard stays with the interviewer.
    expect(screen.getByRole('group', { name: 'Your side of the interview' })).toHaveFocus();
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await press(
      'I described an efficient approach',
      'I answered the question',
      'My code is ready',
      'I answered the question',
    );
    expect(screen.getByText('Stage 5 of 6: Testing')).toBeVisible();
    await press('Run examples');
    await waitFor(() => {
      expect(server.last('simulator.step')?.payload.signal).toBe('tests_pass');
    });
    await press('I answered the question', 'I am finished');
    expect(screen.getByText(/The interview is over/)).toBeVisible();
    await press('End the session');
    await waitFor(() => {
      expect(screen.getByRole('dialog', { name: 'End this session?' })).toBeVisible();
    });
    await waitFor(() => {
      expect(server.types().filter((item) => item === 'simulator.step')).toHaveLength(8);
      expect(server.types().at(-1)).toBe('interviewer.prompt.ended');
    });
    const count = (type: string) => server.types().filter((item) => item === type).length;
    expect(count('interviewer.prompt.started')).toBe(count('interviewer.prompt.ended'));
    expect(server.events[0]?.payload).toMatchObject({ mode: 'simulator' });
  });

  it('never takes the keyboard out of the code when the interviewer moves on', async () => {
    const { user, press } = interview();
    await opened();
    await press('Start the interview', 'I described an efficient approach');
    // Answered without a change of stage.
    await press('I gave the time and space cost');
    expect(screen.getByText('Stage 2 of 6: Approach')).toBeVisible();
    const editor = screen.getByRole('textbox', { name: 'Solution in Python' });
    await user.clear(editor);
    // By keyboard alone: typing into the box would click it, and hide a lost focus.
    await user.keyboard('def pair_sum(nums, target): return 1');
    expect(screen.getByText('Stage 4 of 6: Coding')).toBeVisible();
    expect(editor).toHaveFocus();
    expect(editor).toHaveValue('def pair_sum(nums, target): return 1');
  });

  it('carries on after a reload with the conversation so far, hints included', async () => {
    const { press, server } = interview(
      sessionDetail({
        mode: 'simulator',
        resume: {
          last_seq: 12,
          last_t_ms: 61_000,
          code: null,
          notes: {},
          hints_revealed: ['ivb-support-02'],
          mic: { last_segment_no: 0, open: null },
          interview_steps: [
            {
              seq: 3,
              t_ms: 5000,
              signal: 'start',
              say: ['ivb-open-01'],
              stage: 'understanding',
              hint_level: 0,
            },
            {
              seq: 6,
              t_ms: 9000,
              signal: 'proposes_brute',
              say: ['ivb-optimize-03'],
              stage: 'optimization',
              hint_level: 0,
            },
            {
              seq: 9,
              t_ms: 12_000,
              signal: 'stuck',
              say: ['ivb-support-02'],
              stage: 'optimization',
              hint_level: 1,
            },
          ],
        },
      }),
    );
    await opened();
    expect(screen.getByText('Stage 3 of 6: Optimization')).toBeVisible();
    expect(screen.getByText('Line ivb-optimize-03.')).toBeVisible();
    await press('Ask for a hint', 'Ask for a hint', 'Ask for a hint');
    expect(screen.getByRole('region', { name: 'The key idea' })).toHaveTextContent(
      'One pass with a complement map',
    );
    await waitFor(() => {
      expect(server.last('hint.revealed')?.payload).toEqual({
        hint_id: 'sim-hint-direct',
        level: 4,
      });
    });
  });

  it('plays the lines when audio is allowed, and only after the interview starts', async () => {
    const play = vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue(undefined);
    vi.spyOn(HTMLMediaElement.prototype, 'pause').mockReturnValue(undefined);
    const { press, server } = interview(INTERVIEW, LISTENER);
    await opened();
    expect(play).not.toHaveBeenCalled();
    await press('Start the interview');
    await press('Stop talking');
    expect(play).toHaveBeenCalled();
    await waitFor(() => {
      expect(
        server.events.some(
          (event) =>
            event.type === 'interviewer.prompt.ended' && event.payload.outcome === 'stopped',
        ),
      ).toBe(true);
    });
    expect(screen.getByRole('button', { name: 'Hear that again' })).toBeVisible();
    await press('Interviewer’s voice: on');
    expect(screen.queryByRole('button', { name: 'Hear that again' })).not.toBeInTheDocument();
  });

  it('says so when the interviewer cannot be loaded', async () => {
    setup(INTERVIEW, {
      extra: {
        [`GET /api/v1/sessions/${SESSION_ID}/interview`]: () =>
          apiError(422, 'no_simulator', 'The interview simulator is not available yet.'),
      },
    });
    expect(await screen.findByText('The interviewer could not be loaded')).toBeVisible();
  });
});
