/** Any moment of a replay, checked at the edges, and on every one of the 35 real demos. */
import { describe, expect, it } from 'vitest';
import stored from '../../../../../content/replay/demos.json?raw';
import type { SessionEvent } from '../../lib/contracts/sessionEvents.ts';
import { demoFindings } from '../review/demoLabels.ts';
import { changedLines, demoReplay, soundAt, stateAt } from './replay.ts';
import { sessionReplay } from './sessionReplay.ts';

interface StoredDemo {
  id: string;
  duration_ms: number;
  events: { t_ms: number; type: string; turn: string; [key: string]: unknown }[];
  feedback: { criterion: string; observed: string; evidence: string[] }[];
}

const { demos } = JSON.parse(stored) as { demos: StoredDemo[] };

describe('changedLines', () => {
  it('marks only the lines between the parts that stayed the same', () => {
    expect([...changedLines('a\nnew\nb\nc', 'a\nb\nc')]).toEqual([1]);
    expect([...changedLines('a\nB\nc', 'a\nb\nc')]).toEqual([1]);
    expect([...changedLines('a\na', 'a')]).toEqual([1]);
  });

  it('marks nothing for the first version, an unchanged one or a deleted line', () => {
    expect(changedLines('a', null).size).toBe(0);
    expect(changedLines('a', 'a').size).toBe(0);
    expect(changedLines('a\nc', 'a\nb\nc').size).toBe(0);
  });
});

describe('every demo', () => {
  it('finds all 35', () => {
    expect(demos).toHaveLength(35);
  });

  it.each(demos.map((demo) => [demo.id, demo] as const))(
    '%s shows the right words, code and tests at every event and either side of it',
    (_id, demo) => {
      const replay = demoReplay(demo.events, demo.duration_ms);
      const speech = demo.events.filter(({ type }) => type === 'speech');
      const snapshots = demo.events.filter(({ type }) => type === 'code_snapshot');
      const tests = demo.events.filter(({ type }) => type === 'test_run');
      const times = new Set(
        demo.events.flatMap(({ t_ms }) => [t_ms - 1, t_ms, t_ms + 1]).filter((t) => t >= 0),
      );
      for (const t of [...times, demo.duration_ms, demo.duration_ms + 60_000]) {
        const state = stateAt(replay, t);
        const until = <T extends { t_ms: number }>(list: readonly T[]) =>
          list.filter((event) => event.t_ms <= t);
        expect(state.said.map((line) => line.text)).toEqual(
          until(speech).map((event) => event.transcript),
        );
        expect(state.code?.source ?? null).toBe(until(snapshots).at(-1)?.code ?? null);
        expect(state.run?.passed ?? null).toBe(until(tests).at(-1)?.passed ?? null);
      }
      // Each line has its own clip, and they never overlap.
      expect(replay.sounds).toHaveLength(speech.length);
      for (const sound of replay.sounds) expect(soundAt(replay.sounds, sound.atMs)).toBe(sound);
      // Every part that was seen can be jumped to.
      for (const [at, finding] of demoFindings(demo.feedback, replay.moments).entries()) {
        expect(finding.observed).toBe(demo.feedback[at]?.observed === 'evidence in replay');
        expect(finding.atMs.every((t) => t <= demo.duration_ms)).toBe(true);
      }
    },
  );

  it('skips what it does not know', () => {
    const replay = demoReplay([null, 'x', { type: 'later', t_ms: 5 }, { type: 'speech' }], 10);
    expect(replay.lines).toHaveLength(1);
    expect(stateAt(replay, 0).code).toBeNull();
  });
});

type Draft = { [T in SessionEvent['type']]: [number, T, unknown] }[SessionEvent['type']];

function log(...drafts: Draft[]): SessionEvent[] {
  return drafts.map(
    ([t_ms, type, payload], at) =>
      ({
        schema_version: 1,
        event_id: `event-${String(at + 1)}`,
        seq: at + 1,
        t_ms,
        type,
        payload,
      }) as SessionEvent,
  );
}

const snapshot = (source: string, revision: number) => ({ source, revision, reason: 'edit' });
const note = (text: string, note_id = 'notes') => ({ note_id, text, source: 'typed' });
const result = (kind: string, passed: number, cases: [string, string][]) => ({
  run_id: `run-${String(passed)}`,
  kind,
  revision: 1,
  passed,
  total: cases.length,
  error: null,
  cases: cases.map(([case_id, status]) => ({ case_id, status })),
});
const SESSION = {
  recordings: [],
  exampleIds: ['example-basic'],
  startingCode: 'start',
  durationMs: 60_000,
};

describe('a session', () => {
  const replay = sessionReplay({
    ...SESSION,
    events: log(
      [0, 'session.started', {}],
      [0, 'code.snapshot', snapshot('start', 1)],
      [10_000, 'code.snapshot', snapshot('one', 2)],
      [12_000, 'code.snapshot', snapshot('two', 3)],
      [20_000, 'candidate.note', note('A plan')],
      [
        30_000,
        'run.completed',
        result('submit', 0, [
          ['example-basic', 'fail'],
          ['h', 'error'],
        ]),
      ],
      [45_000, 'candidate.note', note('A better plan')],
      [60_000, 'session.ended', { reason: 'finished' }],
    ),
  });

  it('shows the code and notes from their own moment on, and not before', () => {
    expect(stateAt(replay, 0).code?.source).toBe('start');
    expect(stateAt(replay, 9_999).code?.source).toBe('start');
    expect(stateAt(replay, 10_000).code?.source).toBe('one');
    expect(stateAt(replay, 11_000)).toMatchObject({ codeBefore: { source: 'start' }, notes: null });
    expect(stateAt(replay, 12_000).code?.revision).toBe(3);
    expect(stateAt(replay, 44_999).notes).toBe('A plan');
    expect(stateAt(replay, 45_000).notes).toBe('A better plan');
  });

  it('keeps the last state after the end', () => {
    const end = stateAt(replay, 10 ** 9);
    expect(end).toEqual(stateAt(replay, replay.durationMs));
    expect(end.code?.source).toBe('two');
  });

  it('says which tests failed without naming the hidden ones', () => {
    expect(stateAt(replay, 29_999).run).toBeNull();
    expect(stateAt(replay, 30_000).run).toMatchObject({
      submitted: true,
      failed: ['Example 1', '1 hidden test'],
    });
  });

  it('puts edits close together into one stop, where the edit is finished', () => {
    const edits = replay.moments.filter(({ kind }) => kind === 'code');
    expect(edits.map(({ atMs }) => atMs)).toEqual([12_000]);
  });

  it('has no code in a session where none is written', () => {
    const explained = sessionReplay({ ...SESSION, startingCode: null, events: [] });
    expect(stateAt(explained, 60_000).code).toBeNull();
  });

  it('shows only the starting code for a session without events', () => {
    const empty = sessionReplay({ ...SESSION, durationMs: null, events: [] });
    expect(empty.durationMs).toBe(0);
    expect(stateAt(empty, 0)).toMatchObject({
      code: { source: 'start' },
      run: null,
      notes: null,
      moment: null,
    });
  });

  it('places recordings on the timeline, and never plays two sounds at once', () => {
    const prompt = (id: string) => ({
      playback_id: id,
      prompt_id: 'p',
      text: 'What does it cost?',
      clip_id: `clip-${id}`,
      reason: 'x',
    });
    const over = (id: string, outcome: string) => ({ playback_id: id, prompt_id: 'p', outcome });
    const { sounds, lines } = sessionReplay({
      ...SESSION,
      recordings: [{ id: 'mine', duration_ms: 10_000 }],
      events: log(
        [1_000, 'interviewer.prompt.started', prompt('first')],
        [3_000, 'interviewer.prompt.ended', over('first', 'played')],
        [5_000, 'mic.segment.started', { recording_id: 'mine', segment_no: 1 }],
        [6_000, 'interviewer.prompt.started', prompt('during')],
        [8_000, 'interviewer.prompt.ended', over('during', 'played')],
        [9_000, 'mic.segment.started', { recording_id: 'deleted', segment_no: 2 }],
        [20_000, 'interviewer.prompt.started', prompt('shown')],
        [22_000, 'interviewer.prompt.ended', over('shown', 'shown')],
      ),
    });
    expect(sounds.map(({ id, atMs, endMs }) => [id, atMs, endMs])).toEqual([
      ['first', 1_000, 3_000],
      ['mine', 5_000, 15_000],
    ]);
    expect(lines.map(({ id }) => id)).toEqual(['first', 'during', 'shown']);
  });
});
