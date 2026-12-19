/** Fixtures for the practice pages: a problem, a session, its tests and a fake Python worker. */
import type {
  ProblemDetail,
  ProblemSummary,
  SessionDetail,
  SessionOut,
} from '../features/practice/api.ts';
import type { SessionEvent } from '../lib/contracts/sessionEvents.ts';
import type { RunMessage, WorkerReply } from '../lib/runner/protocol.ts';
import type { CaseStatus, WorkerLike } from '../lib/runner/index.ts';
import type { Handler } from './api.ts';

export const SESSION_ID = '0193b3a0-0000-7000-8000-00000000abcd';
export const STARTER = 'def pair_sum(nums, target):\n    pass\n';

export const PROBLEM: ProblemDetail = {
  id: 'pair-sum',
  version: 1,
  title: 'Pair Sum',
  topic: 'hash map',
  topics: ['hash map', 'arrays'],
  difficulty: 'easy',
  estimated_minutes: 15,
  modes: ['practice', 'explain_only', 'debug'],
  debug_challenges: [{ id: 'pair-sum-bug-1', title: 'Pairs that reuse one index' }],
  function_name: 'pair_sum',
  signature: 'def pair_sum(nums: list[int], target: int) -> list[int]:',
  statement: 'Return the positions of two numbers that add up to the target.\n\nAny pair will do.',
  input_spec: { nums: 'list of integers', target: 'integer' },
  output_spec: '[i, j] with i < j, or [] when there is none',
  constraints: ['0 <= len(nums) <= 10^4', 'An index may not be used twice'],
  assumptions: ['an index may not be used twice'],
  starter_code: STARTER,
  hints: [
    { id: 'hint-2', level: 2, text: 'Store each value with its position as you go.' },
    { id: 'hint-1', level: 1, text: 'Which other value would complete the pair?' },
  ],
  learning_objectives: [],
  check_mode: 'valid-pair',
  review_status: 'draft',
  examples: [
    { case_id: 'example-basic', input: { nums: [2, 7], target: 9 }, expected: [0, 1], position: 0 },
    { case_id: 'example-none', input: { nums: [1], target: 5 }, expected: [], position: 1 },
  ],
  hidden_test_count: 1,
};

export const SUMMARY: ProblemSummary = {
  id: 'pair-sum',
  title: 'Pair Sum',
  topic: 'hash map',
  topics: ['hash map', 'arrays'],
  difficulty: 'easy',
  review_status: 'draft',
  estimated_minutes: 15,
  modes: ['practice', 'explain_only', 'debug'],
  progress: null,
};

export const BUNDLE = {
  problem_id: 'pair-sum',
  version: 1,
  release_id: '0193b3a0-0000-7000-8000-000000000999',
  function_name: 'pair_sum',
  check_mode: 'valid-pair',
  tests: [
    {
      case_id: 'late-pair',
      input: { nums: [1, 2, 3], target: 5 },
      expected: [1, 2],
      position: 2,
      kind: 'edge',
      visible: false,
    },
    {
      case_id: 'example-basic',
      input: { nums: [2, 7], target: 9 },
      expected: [0, 1],
      position: 0,
      kind: 'example',
      visible: true,
    },
    {
      case_id: 'example-none',
      input: { nums: [1], target: 5 },
      expected: [],
      position: 1,
      kind: 'example',
      visible: true,
    },
  ],
};

export function sessionDetail(changes: Partial<SessionDetail> = {}): SessionDetail {
  return {
    id: SESSION_ID,
    problem_id: 'pair-sum',
    problem_title: 'Pair Sum',
    problem_version: 1,
    release_id: '0193b3a0-0000-7000-8000-000000000999',
    mode: 'practice',
    status: 'active',
    settings: { answer_mode: 'text', max_hint_level: 2, timer_minutes: null, challenge_id: null },
    created_at: '2026-12-17T10:00:00Z',
    started_at: '2026-12-17T10:00:00Z',
    ended_at: null,
    duration_ms: null,
    submitted: false,
    result_summary: null,
    recording_count: 0,
    function_name: 'pair_sum',
    check_mode: 'valid-pair',
    starting_code: STARTER,
    resume: {
      last_seq: 0,
      last_t_ms: 0,
      code: null,
      notes: {},
      hints_revealed: [],
      interview_steps: [],
      mic: { last_segment_no: 0, open: null },
    },
    ...changes,
  };
}

/** A session as the list of sessions gives it. */
export function sessionOut(changes: Partial<SessionOut> = {}): SessionOut {
  const detail = sessionDetail();
  return {
    id: detail.id,
    problem_id: detail.problem_id,
    problem_title: detail.problem_title,
    problem_version: detail.problem_version,
    mode: detail.mode,
    status: detail.status,
    settings: detail.settings,
    created_at: detail.created_at,
    started_at: detail.started_at,
    ended_at: detail.ended_at,
    duration_ms: detail.duration_ms,
    submitted: detail.submitted,
    result_summary: detail.result_summary,
    recording_count: detail.recording_count,
    ...changes,
  };
}

/** A Python worker that answers each case with the status the test chose (pass by default). */
export class FakePython implements WorkerLike {
  onmessage: ((event: MessageEvent<WorkerReply>) => void) | null = null;
  onerror: ((event: ErrorEvent) => void) | null = null;
  readonly sent: RunMessage[] = [];
  readonly #statuses: Readonly<Record<string, CaseStatus>>;

  constructor(statuses: Readonly<Record<string, CaseStatus>> = {}) {
    this.#statuses = statuses;
    queueMicrotask(() => {
      this.#reply({ type: 'ready', harness_version: '1', pyodide_version: '314.0.8' });
    });
  }

  postMessage(message: RunMessage) {
    this.sent.push(message);
    const cases = message.request.cases.map((testCase) => {
      const status = this.#statuses[testCase.case_id] ?? 'pass';
      return {
        case_id: testCase.case_id,
        status,
        got: status === 'pass' ? JSON.stringify(testCase.expected) : '[9, 9]',
        expected: JSON.stringify(testCase.expected),
        stdout: '',
        error: null,
        note: null,
        elapsed_ms: 1,
      };
    });
    const passed = cases.filter((item) => item.status === 'pass').length;
    queueMicrotask(() => {
      this.#reply({
        type: 'done',
        result: {
          status: passed === cases.length ? 'pass' : 'fail',
          passed,
          total: cases.length,
          cases,
          stdout: '',
          error: null,
          output_truncated: false,
          elapsed_ms: 2,
          harness_version: '1',
        },
      });
    });
  }

  terminate() {
    this.onmessage = null;
  }

  #reply(message: WorkerReply) {
    this.onmessage?.({ data: message } as MessageEvent<WorkerReply>);
  }
}

/** The session's events endpoint and finish, keeping what they are sent. */
export class FakeEvents {
  readonly events: SessionEvent[] = [];
  finishedWith: number | null = null;
  /** Answer the next event batches with this response instead of storing them. */
  refuse: (() => Response) | null = null;

  handlers(sessionId = SESSION_ID): Record<string, Handler> {
    return {
      [`POST /api/v1/sessions/${sessionId}/events`]: async (request) => {
        if (this.refuse) return this.refuse();
        const body = (await request.json()) as { events: SessionEvent[] };
        const stored: number[] = [];
        const duplicates: number[] = [];
        for (const event of body.events) {
          if (this.events.some((known) => known.seq === event.seq)) duplicates.push(event.seq);
          else {
            this.events.push(event);
            stored.push(event.seq);
          }
        }
        this.events.sort((a, b) => a.seq - b.seq);
        return Response.json({
          stored,
          duplicates,
          last_seq: this.events.at(-1)?.seq ?? 0,
          gaps: [],
        });
      },
      [`POST /api/v1/sessions/${sessionId}/finish`]: async (request) => {
        const body = (await request.json()) as { last_seq: number };
        this.finishedWith = body.last_seq;
        return Response.json(
          sessionOut({ status: 'review_ready', ended_at: '2026-12-17T10:20:00Z' }),
        );
      },
    };
  }

  types(): string[] {
    return this.events.map((event) => event.type);
  }

  last<T extends SessionEvent['type']>(type: T): Extract<SessionEvent, { type: T }> | undefined {
    return this.events.findLast(
      (event): event is Extract<SessionEvent, { type: T }> => event.type === type,
    );
  }
}
