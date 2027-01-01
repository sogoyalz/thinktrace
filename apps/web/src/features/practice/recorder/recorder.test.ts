import 'fake-indexeddb/auto';
import { waitFor } from '@testing-library/react';
import { ApiError } from '../../../lib/api/errors.ts';
import type { SessionEvent } from '../../../lib/contracts/sessionEvents.ts';
import type { RunResult } from '../../../lib/runner/types.ts';
import { SessionClock } from './clock.ts';
import { MemoryDrafts } from './drafts.ts';
import { RUN_EVENT_BUDGET, runPayload } from './fitRun.ts';
import { MemoryOutbox, type Outbox, openOutbox } from './outbox.ts';
import {
  CodeTooLargeError,
  NOTES_ID,
  type RecorderDeps,
  type RecorderStart,
  type ResumeState,
  SessionRecorder,
  sha256Hex,
} from './recorder.ts';
import {
  type BatchResult,
  MAX_BATCH_EVENTS,
  SERVER_TRIES,
  takeBatch,
  Uploader,
} from './uploader.ts';

const STARTER = 'def pair_sum(nums, target):\n    pass\n';
const EMPTY_RESUME: ResumeState = {
  last_seq: 0,
  last_t_ms: 0,
  code: null,
  notes: {},
  hints_revealed: [],
  interview_steps: [],
  mic: { last_segment_no: 0, open: null },
};

let counter = 0;
function sessionId(): string {
  counter += 1;
  return `0193b3a0-0000-7000-8000-${String(counter).padStart(12, '0')}`;
}

function start(id: string, resume = EMPTY_RESUME): RecorderStart {
  return {
    sessionId: id,
    mode: 'practice',
    problemId: 'pair-sum',
    problemVersion: 1,
    startingCode: STARTER,
    resume,
  };
}

/** A server that stores whatever it is sent, or fails the way a test says. */
class FakeServer {
  readonly batches: SessionEvent[][] = [];
  readonly stored = new Map<number, SessionEvent>();
  failures: ApiError[] = [];

  readonly send = (_id: string, events: readonly SessionEvent[]): Promise<BatchResult> => {
    const failure = this.failures.shift();
    if (failure) return Promise.reject(failure);
    this.batches.push([...events]);
    const stored: number[] = [];
    const duplicates: number[] = [];
    for (const event of events) {
      if (this.stored.has(event.seq)) duplicates.push(event.seq);
      else {
        this.stored.set(event.seq, event);
        stored.push(event.seq);
      }
    }
    return Promise.resolve({
      stored,
      duplicates,
      last_seq: Math.max(...this.stored.keys()),
      gaps: [],
    });
  };

  /** What GET /sessions/{id} gives now. */
  resume(): ResumeState {
    const state = { ...EMPTY_RESUME };
    const notes: Record<string, string> = {};
    const hints: string[] = [];
    for (const event of this.events()) {
      state.last_seq = event.seq;
      state.last_t_ms = event.t_ms;
      if (event.type === 'code.snapshot') {
        const { revision, source, sha256 } = event.payload;
        state.code = { revision, source, sha256 };
      } else if (event.type === 'candidate.note') {
        notes[event.payload.note_id] = event.payload.text;
      } else if (event.type === 'hint.revealed') hints.push(event.payload.hint_id);
    }
    return { ...state, notes, hints_revealed: hints };
  }

  events(): SessionEvent[] {
    return [...this.stored.values()].sort((a, b) => a.seq - b.seq);
  }
}

function offline(): ApiError {
  return new ApiError({
    kind: 'network',
    status: 0,
    code: 'network',
    message: 'Offline',
    retryable: true,
  });
}

function deps(outbox: Outbox, server: FakeServer, extra: Partial<RecorderDeps> = {}): RecorderDeps {
  let ids = 0;
  return {
    outbox,
    send: server.send,
    readResume: () => Promise.resolve(server.resume()),
    snapshotDelayMs: 20,
    noteDelayMs: 20,
    uploadDelayMs: 5,
    baseBackoffMs: 5,
    storeAgainMs: 20,
    newId: () => {
      ids += 1;
      return `0193b3a0-0000-7000-9000-${String(ids).padStart(12, '0')}`;
    },
    ...extra,
  };
}

function result(statuses: readonly ('pass' | 'fail')[]): RunResult {
  return {
    status: statuses.every((s) => s === 'pass') ? 'pass' : 'fail',
    passed: statuses.filter((s) => s === 'pass').length,
    total: statuses.length,
    cases: statuses.map((status, index) => ({
      case_id: `case-${String(index)}`,
      status,
      got: '[0, 1]',
      expected: '[0, 1]',
      stdout: '',
      error: null,
      note: null,
      elapsed_ms: 1.4,
    })),
    stdout: '',
    error: null,
    output_truncated: false,
    elapsed_ms: 12.6,
    runner_version: '1+pyodide.314.0.8',
  };
}

describe('SessionClock', () => {
  it('counts from the offset and never goes backwards', () => {
    let now = 1000;
    const clock = new SessionClock(5000, () => now);
    expect(clock.read()).toBe(5000);
    now = 1250.4;
    expect(clock.read()).toBe(5250);
    now = 1100; // a clock that jumped back
    expect(clock.read()).toBe(5250);
  });
});

describe('SessionRecorder', () => {
  it('starts a new session with session.started and the starting code', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const outbox = await openOutbox(`test-${id}`);
    // A clock that stands still: with the real one, opening can take long enough to be 1 ms.
    const { recorder, restored } = await SessionRecorder.open(
      start(id),
      deps(outbox, server, { now: () => 1000 }),
    );
    expect(restored).toEqual({
      code: STARTER,
      notes: {},
      hintsRevealed: [],
      interviewSteps: [],
      resumed: false,
    });
    await recorder.flush();
    const [started, snapshot] = server.events();
    expect(started).toMatchObject({ seq: 1, t_ms: 0, type: 'session.started', schema_version: 1 });
    expect(started?.payload).toEqual({
      mode: 'practice',
      problem_id: 'pair-sum',
      problem_version: 1,
      language: 'python',
    });
    expect(snapshot).toMatchObject({ seq: 2, type: 'code.snapshot' });
    expect(snapshot?.payload).toEqual({
      language: 'python',
      source: STARTER,
      revision: 1,
      sha256: await sha256Hex(STARTER),
      reason: 'start',
    });
    expect(await outbox.pending(id)).toEqual([]);
    await recorder.close();
  });

  it('hashes code the way the server does (SHA-256 of the UTF-8 bytes)', async () => {
    expect(await sha256Hex('')).toBe(
      'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
    );
    expect(await sha256Hex('abc')).toBe(
      'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad',
    );
    // "é" is two bytes in UTF-8: C3 A9.
    const digest = await crypto.subtle.digest('SHA-256', new Uint8Array([0xc3, 0xa9]));
    const hex = [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
    expect(await sha256Hex('é')).toBe(hex);
  });

  it('saves code once typing pauses, and only when it changed', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const { recorder } = await SessionRecorder.open(start(id), deps(new MemoryOutbox(), server));
    recorder.codeChanged('a');
    recorder.codeChanged('ab');
    recorder.codeChanged('abc');
    await waitFor(() => {
      expect(server.events().filter((e) => e.type === 'code.snapshot')).toHaveLength(2);
    });
    const snapshot = server.events().at(-1);
    expect(snapshot?.payload).toMatchObject({ source: 'abc', revision: 2, reason: 'edit' });
    const same = await recorder.saveCode('blur');
    expect(same.revision).toBe(2);
    recorder.codeChanged('abcd');
    const changed = await recorder.saveCode('blur');
    expect(changed).toMatchObject({ revision: 3, source: 'abcd' });
    await recorder.flush();
    expect(server.events().filter((e) => e.type === 'code.snapshot')).toHaveLength(3);
    await recorder.close();
  });

  it('records a run: the code first, then the request and the result', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const { recorder } = await SessionRecorder.open(start(id), deps(new MemoryOutbox(), server));
    recorder.codeChanged('def pair_sum(nums, target):\n    return [0, 1]\n');
    const { runId, code } = await recorder.startRun('run', ['case-0', 'case-1']);
    expect(code.revision).toBe(2);
    await recorder.completeRun(runId, 'run', code.revision, result(['pass', 'fail']));
    await recorder.flush();
    const types = server.events().map((e) => e.type);
    expect(types).toEqual([
      'session.started',
      'code.snapshot',
      'code.snapshot',
      'run.requested',
      'run.completed',
    ]);
    const [snapshot, requested, completed] = server.events().slice(2);
    expect(snapshot?.payload).toMatchObject({ reason: 'run', revision: 2 });
    expect(requested?.payload).toEqual({
      run_id: runId,
      kind: 'run',
      revision: 2,
      sha256: code.sha256,
      case_ids: ['case-0', 'case-1'],
    });
    expect(completed?.payload).toMatchObject({
      run_id: runId,
      status: 'fail',
      passed: 1,
      total: 2,
      elapsed_ms: 13,
    });
    await recorder.close();
  });

  it('records each hint once, and notes once typing pauses', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const { recorder } = await SessionRecorder.open(start(id), deps(new MemoryOutbox(), server));
    await recorder.revealHint('hint-1', 1);
    await recorder.revealHint('hint-1', 1);
    recorder.noteChanged('notes', 'first');
    recorder.noteChanged('notes', 'first idea');
    await waitFor(() => {
      expect(server.events().filter((e) => e.type === 'candidate.note')).toHaveLength(1);
    });
    await recorder.saveNote('notes');
    await recorder.flush();
    expect(server.events().filter((e) => e.type === 'hint.revealed')).toHaveLength(1);
    expect(server.events().find((e) => e.type === 'candidate.note')?.payload).toEqual({
      note_id: 'notes',
      text: 'first idea',
      source: 'typed',
    });
    await recorder.close();
  });

  it('asks the server again when the page opens with an out-of-date copy of the session', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const outbox = new MemoryOutbox();
    const first = await SessionRecorder.open(start(id), deps(outbox, server));
    first.recorder.codeChanged('my solution');
    await first.recorder.revealHint('hint-1', 1);
    await first.recorder.close();
    expect(await outbox.pending(id)).toEqual([]);
    // The learner left the room by a link and came back: the page still has the first copy.
    const second = await SessionRecorder.open(start(id), deps(outbox, server));
    expect(second.restored).toMatchObject({
      code: 'my solution',
      hintsRevealed: ['hint-1'],
      resumed: true,
    });
    await second.recorder.flush();
    expect(server.events().at(-1)?.type).toBe('session.gap');
    await second.recorder.close();
  });

  it('does not open with an out-of-date copy when the server cannot be reached', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const outbox = new MemoryOutbox();
    const first = await SessionRecorder.open(start(id), deps(outbox, server));
    first.recorder.codeChanged('my solution');
    await first.recorder.close();
    const before = server.events().length;
    await expect(
      SessionRecorder.open(
        start(id),
        deps(outbox, server, { readResume: () => Promise.reject(offline()) }),
      ),
    ).rejects.toThrow('Offline');
    expect(await outbox.pending(id)).toEqual([]);
    expect(server.events()).toHaveLength(before);
  });

  it('closes a recording that a reload cut off, also when nothing had been sent yet', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const outbox = new MemoryOutbox();
    const segment = { recording_id: crypto.randomUUID(), segment_no: 1 };
    server.failures = Array.from({ length: 1000 }, offline);
    const first = await SessionRecorder.open(start(id), deps(outbox, server));
    await first.recorder.micStarted({ ...segment, mime: 'audio/webm' });
    expect(first.recorder.lastSegmentNo).toBe(1);
    first.recorder.stop();

    server.failures = [];
    const second = await SessionRecorder.open(start(id), deps(outbox, server));
    expect(second.recorder.lastSegmentNo).toBe(1);
    await second.recorder.flush();
    expect(server.events().slice(-2)).toMatchObject([
      { type: 'session.gap' },
      { type: 'mic.segment.ended', payload: { ...segment, reason: 'page_closed' } },
    ]);
    // Nothing is noted once the session has ended, even if a part arrives later.
    await second.recorder.end();
    const before = server.events().length;
    await second.recorder.micChunkStored({
      recording_id: segment.recording_id,
      idx: 0,
      bytes: 10,
      sha256: 'a'.repeat(64),
    });
    await second.recorder.flush();
    expect(server.events()).toHaveLength(before);
  });

  it('keeps work on the device while offline, and carries on after a reload', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const name = `test-${id}`;
    let now = 0;
    let wall = 1_000_000;
    server.failures = Array.from({ length: 1000 }, offline);
    const first = await SessionRecorder.open(
      start(id),
      deps(await openOutbox(name), server, { now: () => now, wallNow: () => wall }),
    );
    now = 4000;
    first.recorder.codeChanged('typed before the reload');
    await first.recorder.saveCode('hidden');
    now = 5000;
    first.recorder.noteChanged('notes', 'my plan');
    await first.recorder.saveNote('notes');
    await first.recorder.revealHint('hint-1', 1);
    expect(server.events()).toEqual([]);
    // The page goes away without anything reaching the server.
    first.recorder.close().catch(() => undefined);
    await waitFor(async () => {
      expect(await (await openOutbox(name)).pending(id)).toHaveLength(5);
    });

    server.failures = [];
    wall += 8000;
    now = 100; // a new page: performance.now() starts again
    const second = await SessionRecorder.open(
      start(id),
      deps(await openOutbox(name), server, { now: () => now, wallNow: () => wall }),
    );
    expect(second.restored).toEqual({
      code: 'typed before the reload',
      notes: { notes: 'my plan' },
      hintsRevealed: ['hint-1'],
      interviewSteps: [],
      resumed: true,
    });
    now = 1100;
    second.recorder.codeChanged('typed after the reload');
    await second.recorder.saveCode('edit');
    await second.recorder.flush();
    const events = server.events();
    expect(events.map((e) => e.seq)).toEqual([1, 2, 3, 4, 5, 6, 7]);
    expect(events.map((e) => e.type)).toEqual([
      'session.started',
      'code.snapshot',
      'code.snapshot',
      'candidate.note',
      'hint.revealed',
      'session.gap',
      'code.snapshot',
    ]);
    expect(events[5]).toMatchObject({
      t_ms: 5000,
      payload: { reason: 'reload', previous_t_ms: 5000, resumed_t_ms: 5000, wall_gap_ms: 8000 },
    });
    expect(events[6]).toMatchObject({ t_ms: 6000, payload: { revision: 3 } });
    await second.recorder.close();
  });

  it('records edits copied on the way out when the page closed before saving them', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const outbox = new MemoryOutbox();
    const drafts = new MemoryDrafts();
    let now = 0;
    const first = await SessionRecorder.open(
      start(id),
      deps(outbox, server, { drafts, now: () => now }),
    );
    await first.recorder.flush();
    now = 3000;
    first.recorder.codeChanged('typed just before the reload');
    first.recorder.noteChanged('notes', 'a last thought');
    first.recorder.keepDraft();
    // The page unloads before the pause ends, so nothing more reaches the outbox.
    first.recorder.stop();
    expect(drafts.read(id)).toEqual({
      t_ms: 3000,
      code: { source: 'typed just before the reload', base: 1 },
      notes: { notes: { text: 'a last thought', base: '' } },
    });

    now = 50; // a new page
    const resume: ResumeState = {
      ...EMPTY_RESUME,
      last_seq: 2,
      code: { revision: 1, source: STARTER, sha256: await sha256Hex(STARTER) },
    };
    const second = await SessionRecorder.open(
      start(id, resume),
      deps(outbox, server, { drafts, now: () => now }),
    );
    expect(second.restored).toMatchObject({
      code: 'typed just before the reload',
      notes: { notes: 'a last thought' },
    });
    await second.recorder.flush();
    const events = server.events().slice(2);
    expect(events.map((e) => [e.seq, e.type, e.t_ms])).toEqual([
      [3, 'session.gap', 3000],
      [4, 'code.snapshot', 3000],
      [5, 'candidate.note', 3000],
    ]);
    expect(events[0]?.payload).toMatchObject({ previous_t_ms: 3000, resumed_t_ms: 3000 });
    expect(events[1]?.payload).toMatchObject({ reason: 'hidden', revision: 2 });
    expect(drafts.read(id)).toBeNull();
    await second.recorder.close();
  });

  it('ignores a copy older than what was saved after it', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const outbox = new MemoryOutbox();
    const drafts = new MemoryDrafts();
    const first = await SessionRecorder.open(start(id), deps(outbox, server, { drafts }));
    first.recorder.codeChanged('older code');
    first.recorder.noteChanged('notes', 'older note');
    first.recorder.keepDraft();
    // The page stayed open: the edits were saved, changed and saved again...
    await first.recorder.saveCode('edit');
    await first.recorder.saveNote('notes');
    first.recorder.codeChanged('newer code');
    first.recorder.noteChanged('notes', 'newer note');
    await first.recorder.saveCode('edit');
    await first.recorder.saveNote('notes');
    await first.recorder.flush();
    // ...then the browser crashed, so no newer copy was taken.
    first.recorder.stop();
    expect(drafts.read(id)?.code?.source).toBe('older code');

    const resume: ResumeState = {
      last_seq: 6,
      last_t_ms: 0,
      code: { revision: 3, source: 'newer code', sha256: await sha256Hex('newer code') },
      notes: { notes: 'newer note' },
      hints_revealed: [],
      interview_steps: [],
      mic: { last_segment_no: 0, open: null },
    };
    const second = await SessionRecorder.open(start(id, resume), deps(outbox, server, { drafts }));
    expect(second.restored).toMatchObject({
      code: 'newer code',
      notes: { notes: 'newer note' },
    });
    await second.recorder.flush();
    expect(
      server
        .events()
        .slice(6)
        .map((e) => e.type),
    ).toEqual(['session.gap']);
    expect(drafts.read(id)).toBeNull();
    await second.recorder.close();
  });

  it('drops the copy once everything is saved, and keeps none when nothing is unsaved', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const drafts = new MemoryDrafts();
    const { recorder } = await SessionRecorder.open(
      start(id),
      deps(new MemoryOutbox(), server, { drafts }),
    );
    recorder.keepDraft();
    expect(drafts.read(id)).toBeNull();
    recorder.codeChanged('x = 1');
    recorder.keepDraft();
    expect(drafts.read(id)?.code).toEqual({ source: 'x = 1', base: 1 });
    await recorder.saveAll('hidden');
    expect(drafts.read(id)).toBeNull();
    await recorder.close();
  });

  it('keeps a copy of what was typed while an earlier edit was still being stored', async () => {
    const drafts = new MemoryDrafts();
    const outbox = new MemoryOutbox();
    const id = sessionId();
    const { recorder } = await SessionRecorder.open(
      start(id),
      deps(outbox, new FakeServer(), { drafts, snapshotDelayMs: 60_000 }),
    );
    let stored: (() => void) | null = null;
    const add = outbox.add.bind(outbox);
    outbox.add = async (...row) => {
      await new Promise<void>((resolve) => {
        stored = resolve;
      });
      await add(...row);
    };
    recorder.codeChanged('x = 1');
    const saving = recorder.saveAll('blur');
    await waitFor(() => {
      expect(stored).not.toBeNull();
    });
    recorder.codeChanged('x = 12');
    recorder.keepDraft();
    (stored as (() => void) | null)?.();
    await saving;
    expect(drafts.read(id)?.code).toEqual({ source: 'x = 12', base: 2 });
    recorder.stop();
  });

  // The device keeps an earlier edit, but the page is gone before it hears so.
  it.each([
    ['typed on', 'x = 12', 'a last thought'],
    ['taken back', STARTER, ''],
  ])(
    'keeps what was %s while an earlier edit was being stored, when only that one got through',
    async (_, lastCode, lastNote) => {
      for (const kind of ['code', 'note'] as const) {
        const drafts = new MemoryDrafts();
        const outbox = new MemoryOutbox();
        const server = new FakeServer();
        const id = sessionId();
        const { recorder } = await SessionRecorder.open(
          start(id),
          deps(outbox, server, { drafts, snapshotDelayMs: 60_000, noteDelayMs: 60_000 }),
        );
        await recorder.flush();
        const add = outbox.add.bind(outbox);
        let stored = false;
        outbox.add = async (...row) => {
          await add(...row);
          stored = true;
          return new Promise<void>(() => undefined);
        };
        const type = (code: string, note: string): void => {
          if (kind === 'code') recorder.codeChanged(code);
          else recorder.noteChanged(NOTES_ID, note);
        };
        type('x = 1', 'a last');
        recorder.saveAll('blur').catch(() => undefined);
        await waitFor(() => {
          expect(stored).toBe(true);
        });
        type(lastCode, lastNote);
        recorder.keepDraft();
        recorder.stop();
        outbox.add = add;

        const second = await SessionRecorder.open(
          start(id, server.resume()),
          deps(outbox, server, { drafts }),
        );
        await second.recorder.end();
        const { code, notes } = server.resume();
        if (kind === 'code') expect(code?.source).toBe(lastCode);
        else expect(notes[NOTES_ID]).toBe(lastNote);
      }
    },
  );

  it('restores an interview from the server and this device, each step once and in order', async () => {
    const id = sessionId();
    const server = new FakeServer();
    const outbox = new MemoryOutbox();
    const step = (signal: string) => ({
      signal,
      say: [`line-${signal}`],
      stage: 's',
      hint_level: 0,
    });
    let now = 0;
    const first = await SessionRecorder.open(start(id), deps(outbox, server, { now: () => now }));
    server.failures = Array.from(
      { length: 50 },
      () =>
        new ApiError({
          kind: 'network',
          status: 0,
          code: 'offline',
          message: 'Offline',
          retryable: true,
        }),
    );
    now = 1000;
    await first.recorder.recordStep(step('a'), 'button');
    now = 2000;
    await first.recorder.recordStep(step('b'), 'room');
    const seq = first.recorder.lastSeq;
    first.recorder.stop();
    const { restored } = await SessionRecorder.open(
      start(id, {
        ...EMPTY_RESUME,
        last_seq: seq - 1,
        // The server has this one, but the answer saying so was lost.
        interview_steps: [{ seq: seq - 1, t_ms: 1000, ...step('a') }],
      }),
      deps(outbox, new FakeServer()),
    );
    expect(restored.interviewSteps).toEqual([
      { ...step('a'), t_ms: 1000, basis: 'button' },
      { ...step('b'), t_ms: 2000, basis: 'room' },
    ]);
  });

  it('picks up after events the server already has', async () => {
    const server = new FakeServer();
    const id = sessionId();
    const resume = {
      last_seq: 9,
      last_t_ms: 60_000,
      code: { revision: 4, source: 'saved code', sha256: await sha256Hex('saved code') },
      notes: { notes: 'saved note' },
      hints_revealed: ['hint-1'],
      interview_steps: [],
      mic: { last_segment_no: 0, open: null },
    };
    const { recorder, restored } = await SessionRecorder.open(
      start(id, resume),
      deps(new MemoryOutbox(), server),
    );
    expect(restored).toEqual({
      code: 'saved code',
      notes: { notes: 'saved note' },
      hintsRevealed: ['hint-1'],
      interviewSteps: [],
      resumed: true,
    });
    await recorder.flush();
    expect(server.events()).toEqual([
      expect.objectContaining({
        seq: 10,
        t_ms: 60_000,
        type: 'session.gap',
        payload: expect.objectContaining({ wall_gap_ms: null }) as unknown,
      }),
    ]);
    await recorder.close();
  });

  it('takes back the seq when the device cannot store an event', async () => {
    const server = new FakeServer();
    const outbox = new MemoryOutbox();
    const id = sessionId();
    const { recorder } = await SessionRecorder.open(start(id), deps(outbox, server));
    const add = vi.spyOn(outbox, 'add').mockRejectedValueOnce(new Error('QuotaExceededError'));
    await expect(recorder.revealHint('hint-1', 1)).rejects.toMatchObject({
      code: 'not_stored',
      cause: { message: 'QuotaExceededError' },
    });
    await recorder.revealHint('hint-2', 2);
    add.mockRestore();
    await recorder.flush();
    expect(server.events().map((e) => [e.seq, e.type])).toEqual([
      [1, 'session.started'],
      [2, 'code.snapshot'],
      [3, 'hint.revealed'],
    ]);
    await recorder.close();
  });

  it('refuses to save code over 64 KB, without using up a seq', async () => {
    const server = new FakeServer();
    const { recorder } = await SessionRecorder.open(
      start(sessionId()),
      deps(new MemoryOutbox(), server),
    );
    recorder.codeChanged('é'.repeat(40_000));
    await expect(recorder.saveCode('run')).rejects.toBeInstanceOf(CodeTooLargeError);
    expect(recorder.lastSeq).toBe(2);
    await recorder.close();
  });

  it('ends with session.ended once everything is sent', async () => {
    const server = new FakeServer();
    const { recorder } = await SessionRecorder.open(
      start(sessionId()),
      deps(new MemoryOutbox(), server),
    );
    recorder.codeChanged('final code');
    recorder.noteChanged('notes', 'final note');
    const lastSeq = await recorder.end();
    expect(lastSeq).toBe(5);
    expect(server.events().map((e) => e.type)).toEqual([
      'session.started',
      'code.snapshot',
      'code.snapshot',
      'candidate.note',
      'session.ended',
    ]);
    expect(server.events()[2]?.payload).toMatchObject({ reason: 'end' });
    await recorder.close();
  });

  it('writes session.ended once when ending is tried again, also after a reload', async () => {
    const id = sessionId();
    const outbox = new MemoryOutbox();
    const server = new FakeServer();
    const first = await SessionRecorder.open(start(id), deps(outbox, server));
    await first.recorder.flush();
    server.failures = [
      new ApiError({
        kind: 'invalid',
        status: 400,
        code: 'bad_batch',
        message: 'Refused',
        retryable: false,
      }),
    ];
    await expect(first.recorder.end()).rejects.toMatchObject({ code: 'bad_batch' });
    first.recorder.stop();

    // The page is reloaded: the unsent session.ended is still in the outbox.
    const resume: ResumeState = {
      ...EMPTY_RESUME,
      last_seq: 2,
      code: { revision: 1, source: STARTER, sha256: await sha256Hex(STARTER) },
    };
    const second = await SessionRecorder.open(start(id, resume), deps(outbox, server));
    expect(await second.recorder.end()).toBe(4);
    expect(await second.recorder.end()).toBe(4);
    expect(server.events().map((e) => e.type)).toEqual([
      'session.started',
      'code.snapshot',
      'session.ended',
      'session.gap',
    ]);
    second.recorder.stop();
  });
});

describe('work the server cannot take', () => {
  const NUL = String.fromCharCode(0);
  const HALF = '\ud83d';

  it('never writes text the database cannot store', async () => {
    const server = new FakeServer();
    const outbox = new MemoryOutbox();
    const id = sessionId();
    const { recorder } = await SessionRecorder.open(start(id), deps(outbox, server));
    recorder.codeChanged(`print('${NUL}${HALF}')`);
    recorder.noteChanged(NOTES_ID, `a${NUL}b😀`);
    const { runId, code } = await recorder.startRun('run', ['example-1']);
    const run = result(['pass']);
    const [first] = run.cases;
    if (first === undefined) throw new Error('no case');
    await recorder.completeRun(runId, 'run', code.revision, {
      ...run,
      stdout: `${NUL}\n`,
      cases: [{ ...first, stdout: `${NUL}\n`, got: HALF }],
    });
    await recorder.end();
    const sent = JSON.stringify(server.events());
    expect(sent).not.toMatch(/\\u0000|\\ud83d/i);
    expect(server.resume().notes).toEqual({ notes: 'a\ufffdb😀' });
    expect(code.source).toBe("print('\ufffd')");
    expect(code.sha256).toBe(await sha256Hex("print('\ufffd')"));
    recorder.stop();
  });

  function refusing(
    server: FakeServer,
    isRefused: (event: SessionEvent) => boolean,
    error: ApiError,
  ) {
    return (id: string, events: readonly SessionEvent[]) =>
      events.some(isRefused) ? Promise.reject(error) : server.send(id, events);
  }

  it('ends a session without the one event that is refused, also after a reload', async () => {
    const server = new FakeServer();
    const outbox = await openOutbox(`left-out-${String(Math.random())}`);
    const id = sessionId();
    const error = new ApiError({
      kind: 'invalid',
      status: 422,
      code: 'invalid_event',
      message: 'Refused.',
      retryable: false,
    });
    const send = refusing(server, (e) => e.type === 'hint.revealed', error);
    const first = await SessionRecorder.open(start(id), { ...deps(outbox, server), send });
    await first.recorder.revealHint('hint-1', 1);
    first.recorder.noteChanged(NOTES_ID, 'typed after it');
    await expect(first.recorder.end()).rejects.toBe(error);
    first.recorder.stop();

    const { recorder } = await SessionRecorder.open(start(id, server.resume()), {
      ...deps(outbox, server),
      send,
    });
    await expect(recorder.end()).rejects.toBe(error);
    expect(recorder.uploadState).toMatchObject({ remedy: 'event', refused: 'hint.revealed' });
    await recorder.leaveOutUnsaved();
    const last = await recorder.end();
    const events = server.events();
    expect(events.map((e) => e.seq)).toEqual(Array.from({ length: last }, (_, i) => i + 1));
    expect(events.find((e) => e.type === 'session.events_lost')?.payload).toEqual({
      count: 1,
      types: ['hint.revealed'],
    });
    expect(server.resume().notes).toEqual({ notes: 'typed after it' });
    expect(events.filter((e) => e.type === 'session.ended')).toHaveLength(1);
    expect(await outbox.pending(id)).toEqual([]);
    recorder.stop();
  });

  it('ends a full session with the newest code and notes', async () => {
    const server = new FakeServer();
    const outbox = new MemoryOutbox();
    const id = sessionId();
    const full = new ApiError({
      kind: 'too_large',
      status: 413,
      code: 'session_full',
      message: 'This session holds as much as one session can.',
      retryable: false,
    });
    let limit = Number.POSITIVE_INFINITY;
    const send = (sid: string, events: readonly SessionEvent[]) =>
      server.stored.size + events.length > limit + 5 ||
      (server.stored.size + events.length > limit &&
        !events.some((e) => e.type === 'session.ended'))
        ? Promise.reject(full)
        : server.send(sid, events);
    const { recorder } = await SessionRecorder.open(start(id), { ...deps(outbox, server), send });
    await recorder.flush();
    limit = server.stored.size;
    for (let n = 1; n <= 20; n += 1) await recorder.revealHint(`hint-${String(n)}`, 1);
    recorder.codeChanged('final = True');
    recorder.noteChanged(NOTES_ID, 'final words');
    await expect(recorder.end()).rejects.toBe(full);
    expect(recorder.uploadState).toMatchObject({ kind: 'stopped', remedy: 'rest' });
    await recorder.leaveOutUnsaved();
    const last = await recorder.end();
    expect(server.events().map((e) => e.seq)).toEqual(
      Array.from({ length: last }, (_, i) => i + 1),
    );
    expect(server.events().map((e) => e.type)).toEqual([
      'session.started',
      'code.snapshot',
      'session.events_lost',
      'code.snapshot',
      'candidate.note',
      'session.ended',
    ]);
    expect(server.resume()).toMatchObject({
      code: { source: 'final = True', revision: 2 },
      notes: { notes: 'final words' },
    });
    recorder.stop();
  });
});

describe('Uploader', () => {
  async function waiting(outbox: Outbox, id: string, count: number) {
    for (let seq = 1; seq <= count; seq += 1) {
      await outbox.add(
        {
          session_id: id,
          seq,
          event: {
            schema_version: 1,
            event_id: `0193b3a0-0000-7000-a000-${String(seq).padStart(12, '0')}`,
            seq,
            t_ms: seq,
            type: 'hint.revealed',
            payload: { hint_id: `hint-${String(seq)}`, level: 1 },
          },
        },
        0,
      );
    }
  }

  it('tries again after a lost connection, then sends', async () => {
    const server = new FakeServer();
    const outbox = new MemoryOutbox();
    const id = sessionId();
    await waiting(outbox, id, 3);
    server.failures = [offline(), offline()];
    const states: string[] = [];
    const uploader = new Uploader({
      sessionId: id,
      outbox,
      send: server.send,
      baseBackoffMs: 5,
      onState: (state) => states.push(state.kind),
    });
    await uploader.flush();
    expect(server.events()).toHaveLength(3);
    expect(states).toEqual(['saving', 'waiting', 'saving', 'waiting', 'saving', 'saved']);
    uploader.dispose();
  });

  it('stops on a refusal that retrying cannot fix, keeping the events', async () => {
    const server = new FakeServer();
    const outbox = new MemoryOutbox();
    const id = sessionId();
    await waiting(outbox, id, 2);
    const conflict = new ApiError({
      kind: 'conflict',
      status: 409,
      code: 'event_conflict',
      message: 'Event 1 was already saved with different content.',
      retryable: false,
    });
    server.failures = [conflict, conflict]; // the two together, then the first on its own
    const uploader = new Uploader({ sessionId: id, outbox, send: server.send });
    await expect(uploader.flush()).rejects.toBe(conflict);
    expect(uploader.state).toMatchObject({ kind: 'stopped', pending: 2 });
    expect(await outbox.pending(id)).toHaveLength(2);
    uploader.retry();
    await waitFor(() => {
      expect(uploader.state.kind).toBe('saved');
    });
    uploader.dispose();
  });

  /** A server that cannot take one of the events, whatever it is sent with. */
  function pickyServer(bad: number, error: ApiError) {
    const server = new FakeServer();
    let calls = 0;
    const send = (id: string, events: readonly SessionEvent[]) => {
      calls += 1;
      const refused = events.some((e) => e.seq === bad && e.type !== 'session.events_lost');
      return refused ? Promise.reject(error) : server.send(id, events);
    };
    return { server, send, calls: () => calls };
  }
  const broken = new ApiError({
    kind: 'server',
    status: 500,
    code: 'internal_error',
    message: 'Something went wrong on our side. Try again later.',
    retryable: false,
  });
  const invalid = new ApiError({
    kind: 'invalid',
    status: 422,
    code: 'invalid_event',
    message: 'Event 1 breaks the contract.',
    retryable: false,
  });

  it.each([
    ['refuses', invalid],
    ['fails on', broken],
  ])('saves the events before the one the server %s, then stops', async (_name, error) => {
    const outbox = new MemoryOutbox();
    const id = sessionId();
    await waiting(outbox, id, 200);
    const { server, send, calls } = pickyServer(150, error);
    const uploader = new Uploader({ sessionId: id, outbox, send, baseBackoffMs: 1 });
    await expect(uploader.flush()).rejects.toBe(error);
    expect(server.events()).toHaveLength(149);
    expect(uploader.state).toMatchObject({
      kind: 'stopped',
      pending: 51,
      remedy: 'event',
      refused: 'hint.revealed',
    });
    const before = calls();
    expect(before).toBeLessThan(170);
    // More events do not start it again: the tries are bounded.
    uploader.kick();
    await new Promise((resolve) => setTimeout(resolve, 20));
    expect(calls()).toBe(before);
    uploader.dispose();
  });

  it('looks again after a while when the server was at fault', async () => {
    const server = new FakeServer();
    const outbox = new MemoryOutbox();
    const id = sessionId();
    await waiting(outbox, id, 1);
    server.failures = Array.from({ length: SERVER_TRIES }, () => broken);
    const uploader = new Uploader({
      sessionId: id,
      outbox,
      send: server.send,
      baseBackoffMs: 1,
      delayMs: 0,
      lookAgainMs: 0,
    });
    await expect(uploader.flush()).rejects.toBe(broken);
    uploader.kick();
    await waitFor(() => {
      expect(uploader.state.kind).toBe('saved');
    });
    uploader.dispose();
  });

  it('sends at most 200 events in one batch', async () => {
    const server = new FakeServer();
    const outbox = new MemoryOutbox();
    const id = sessionId();
    await waiting(outbox, id, 450);
    const uploader = new Uploader({ sessionId: id, outbox, send: server.send });
    await uploader.flush();
    expect(MAX_BATCH_EVENTS).toBe(200);
    expect(server.batches.map((batch) => batch.length)).toEqual([200, 200, 50]);
    expect(await outbox.pending(id)).toEqual([]);
    uploader.dispose();
  });

  it('keeps a batch under the byte limit, but always sends at least one event', async () => {
    const outbox = new MemoryOutbox();
    const id = sessionId();
    await waiting(outbox, id, 10);
    const rows = await outbox.pending(id);
    const oneEvent = new TextEncoder().encode(JSON.stringify(rows[0]?.event)).length + 1;
    expect(takeBatch(rows, oneEvent * 3)).toHaveLength(3);
    expect(takeBatch(rows, 1)).toHaveLength(1);
  });
});

describe('runPayload', () => {
  it('keeps a normal result as it is, with whole milliseconds', () => {
    const payload = runPayload('run-1', 'submit', 3, result(['pass']));
    expect(payload).toMatchObject({ run_id: 'run-1', kind: 'submit', revision: 3, elapsed_ms: 13 });
    expect(payload.cases[0]?.elapsed_ms).toBe(1);
    expect(payload.output_truncated).toBe(false);
  });

  it('drops output, then tracebacks, then long values to fit the size limit', () => {
    const big = result(Array.from({ length: 100 }, () => 'fail' as const));
    const huge: RunResult = {
      ...big,
      cases: big.cases.map((c) => ({
        ...c,
        stdout: 'x'.repeat(2000),
        got: 'y'.repeat(1000),
        expected: 'z'.repeat(1000),
        error: {
          type: 'ValueError',
          message: 'm'.repeat(1000),
          line: 3,
          traceback: 't'.repeat(4000),
        },
      })),
    };
    const payload = runPayload('run-1', 'run', 1, huge);
    const bytes = new TextEncoder().encode(JSON.stringify(payload)).length;
    expect(bytes).toBeLessThanOrEqual(RUN_EVENT_BUDGET);
    expect(payload.output_truncated).toBe(true);
    expect(payload.cases[0]?.stdout).toBe('');
    expect(payload.cases[0]?.error?.traceback).toBe('');
    expect(payload.cases[0]?.got).toHaveLength(200);
    expect(payload.passed).toBe(0);
    expect(payload.total).toBe(100);
  });
});

describe('work the device cannot keep, and work from elsewhere', () => {
  /** An outbox whose device refuses to store or read while `broken` says so. */
  class FailingOutbox extends MemoryOutbox {
    broken: 'add' | 'pending' | null = null;

    override add(...args: Parameters<MemoryOutbox['add']>): Promise<void> {
      if (this.broken === 'add') return Promise.reject(new Error('QuotaExceededError'));
      return super.add(...args);
    }

    override pending(id: string): ReturnType<MemoryOutbox['pending']> {
      if (this.broken === 'pending') return Promise.reject(new Error('The database is closed'));
      return super.pending(id);
    }
  }

  it('never says "saved" while an edit could not be stored, and stores it by itself later', async () => {
    const outbox = new FailingOutbox();
    const server = new FakeServer();
    const states: string[] = [];
    const { recorder } = await SessionRecorder.open(
      start(sessionId()),
      deps(outbox, server, { onUpload: (state) => states.push(state.kind) }),
    );
    await recorder.flush();
    outbox.broken = 'add';
    recorder.codeChanged('typed while the disk is full');
    recorder.noteChanged(NOTES_ID, 'a note while the disk is full');
    await waitFor(() => {
      expect(recorder.uploadState.kind).toBe('unstored');
    });
    expect(states.at(-1)).toBe('unstored');

    outbox.broken = null;
    await waitFor(() => {
      expect(server.resume().code?.source).toBe('typed while the disk is full');
      expect(server.resume().notes[NOTES_ID]).toBe('a note while the disk is full');
    });
    await waitFor(() => {
      expect(recorder.uploadState.kind).toBe('saved');
    });
    expect(states.at(-1)).toBe('saved');
    await recorder.close();
  });

  it('gives an answer when the device cannot read what is waiting, and can try again', async () => {
    const outbox = new FailingOutbox();
    const server = new FakeServer();
    const { recorder } = await SessionRecorder.open(start(sessionId()), deps(outbox, server));
    await recorder.flush();
    outbox.broken = 'pending';
    const ended = recorder.end().then(
      () => 'ended',
      () => 'refused',
    );
    const waited = new Promise((resolve) => setTimeout(resolve, 500, 'hangs'));
    expect(await Promise.race([ended, waited])).toBe('refused');
    outbox.broken = null;
    await recorder.end();
    expect(server.events().at(-1)?.type).toBe('session.ended');
    expect(server.events().filter((event) => event.type === 'session.ended')).toHaveLength(1);
    await recorder.close();
  });

  it('stores work once when the answer to a batch is lost', async () => {
    const outbox = new MemoryOutbox();
    const server = new FakeServer();
    let lose = false;
    const send: RecorderDeps['send'] = async (id, events) => {
      const answer = await server.send(id, events);
      if (!lose) return answer;
      lose = false;
      throw offline();
    };
    const { recorder } = await SessionRecorder.open(
      start(sessionId()),
      deps(outbox, server, { send }),
    );
    await recorder.flush();
    lose = true;
    recorder.codeChanged('the final code');
    await recorder.end();
    const code = server.events().filter((event) => event.type === 'code.snapshot');
    expect(code.map((event) => event.payload.source)).toEqual([STARTER, 'the final code']);
    expect(server.events().map((event) => event.seq)).toEqual([1, 2, 3, 4]);
    expect(await outbox.pending(server.batches[0]?.[0]?.event_id ?? '')).toEqual([]);
    await recorder.close();
  });

  it('does not bring back an old note over a newer one written on another device', async () => {
    const id = sessionId();
    const outbox = new MemoryOutbox();
    const server = new FakeServer();
    // The server stored the note, but the page closed before the answer came.
    let lost = false;
    const send: RecorderDeps['send'] = async (session, events) => {
      const answer = await server.send(session, events);
      if (lost) throw offline();
      return answer;
    };
    const here = await SessionRecorder.open(start(id), deps(outbox, server, { send }));
    await here.recorder.flush();
    lost = true;
    here.recorder.noteChanged(NOTES_ID, 'written here first');
    await waitFor(() => {
      expect(server.resume().notes[NOTES_ID]).toBe('written here first');
    });
    here.recorder.stop();
    // The learner goes on at another device.
    const there = await SessionRecorder.open(
      start(id, server.resume()),
      deps(new MemoryOutbox(), server),
    );
    there.recorder.noteChanged(NOTES_ID, 'written there later');
    await there.recorder.close();

    const back = await SessionRecorder.open(start(id, server.resume()), deps(outbox, server));
    expect(back.restored.notes[NOTES_ID]).toBe('written there later');
    await back.recorder.end();
    expect(server.resume().notes[NOTES_ID]).toBe('written there later');
    const seqs = server.events().map((event) => event.seq);
    expect(seqs).toEqual(seqs.map((_, index) => index + 1));
  });
});
