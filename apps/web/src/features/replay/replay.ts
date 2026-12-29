/**
 * Replays a session: what was said, the code and the last test run at any moment.
 *
 * A demo (content/replay/demos.json) and a learner's own session store their events
 * differently, so `demoReplay` and `sessionReplay` turn each into the same `Replay`, and
 * `stateAt` answers for both. Nothing here touches the page, so every moment can be tested.
 */
import type { TimelineKind } from '../../components/ui/Timeline.tsx';

export interface Line {
  readonly id: string;
  readonly atMs: number;
  readonly endMs: number;
  readonly speaker: 'interviewer' | 'candidate';
  readonly text: string;
  /** What the line does, in a few words ("states the cost"), or what a question is about. */
  readonly about: string | null;
}

export interface CodeVersion {
  readonly id: string;
  readonly atMs: number;
  readonly source: string;
  readonly revision: number | null;
}

export interface Run {
  readonly id: string;
  readonly atMs: number;
  readonly passed: number;
  readonly total: number;
  /** Every test was run, hidden ones included. */
  readonly submitted: boolean;
  /** Why it stopped, when the code could not be run to its end. */
  readonly error: string | null;
  /** Each test that failed, by the name the learner knew it by. */
  readonly failed: readonly string[];
  /** The code that ran, which may not be the code on show any more. Null when it is not known. */
  readonly source: string | null;
}

/** The learner's notes, whole, as they stood from this moment on. */
interface Notes {
  readonly atMs: number;
  readonly text: string;
}

/** Sound that belongs to a stretch of the session. */
export interface Sound {
  readonly id: string;
  readonly atMs: number;
  readonly endMs: number;
  /** The id of a clip, or of one of the learner's recordings. */
  readonly source: { readonly kind: 'clip' | 'recording'; readonly id: string };
}

/** A place worth stopping at. */
export interface Moment {
  readonly id: string;
  readonly atMs: number;
  readonly endMs: number;
  readonly kind: TimelineKind;
  readonly label: string;
}

/** Every list is in time order. */
export interface Replay {
  readonly durationMs: number;
  readonly lines: readonly Line[];
  readonly code: readonly CodeVersion[];
  readonly runs: readonly Run[];
  readonly notes: readonly Notes[];
  readonly sounds: readonly Sound[];
  readonly moments: readonly Moment[];
}

export interface ReplayState {
  /** Everything said so far, the newest last. */
  readonly said: readonly Line[];
  /** The line being said right now; null in a silence. */
  readonly speaking: Line | null;
  readonly code: CodeVersion | null;
  /** The code just before this version, to show what changed. */
  readonly codeBefore: CodeVersion | null;
  readonly run: Run | null;
  readonly notes: string | null;
  /** The latest place worth stopping at. */
  readonly moment: Moment | null;
}

/** How many of the items have happened by `tMs`. The items are in time order. */
export function countUpTo(items: readonly { readonly atMs: number }[], tMs: number): number {
  let low = 0;
  let high = items.length;
  while (low < high) {
    const middle = (low + high) >> 1;
    if ((items[middle]?.atMs ?? 0) <= tMs) low = middle + 1;
    else high = middle;
  }
  return low;
}

function latest<T extends { readonly atMs: number }>(items: readonly T[], tMs: number): T | null {
  return items[countUpTo(items, tMs) - 1] ?? null;
}

/** The session as it stood at `tMs`. An event counts from its own moment on. */
export function stateAt(replay: Replay, tMs: number): ReplayState {
  const said = replay.lines.slice(0, countUpTo(replay.lines, tMs));
  const codeCount = countUpTo(replay.code, tMs);
  const line = said.at(-1) ?? null;
  return {
    said,
    speaking: line !== null && tMs < line.endMs ? line : null,
    code: replay.code[codeCount - 1] ?? null,
    codeBefore: replay.code[codeCount - 2] ?? null,
    run: latest(replay.runs, tMs),
    notes: latest(replay.notes, tMs)?.text ?? null,
    moment: latest(replay.moments, tMs),
  };
}

/** The sound that covers `tMs`, if any. */
export function soundAt(sounds: readonly Sound[], tMs: number): Sound | null {
  return sounds.find((sound) => sound.atMs <= tMs && tMs < sound.endMs) ?? null;
}

/** Whether a result belongs to the code beside it, to earlier code, or to code nobody has. */
export function codeOfRun(run: Run, shown: CodeVersion | null): 'shown' | 'earlier' | 'unknown' {
  if (run.source === null) return 'unknown';
  return run.source === shown?.source ? 'shown' : 'earlier';
}

/** Line numbers (from 0) that are new or different since the code before. */
export function changedLines(code: string, before: string | null): ReadonlySet<number> {
  if (before === null || before === code) return new Set();
  const now = code.split('\n');
  const old = before.split('\n');
  let start = 0;
  while (start < now.length && start < old.length && now[start] === old[start]) start += 1;
  let same = 0;
  while (
    same < now.length - start &&
    same < old.length - start &&
    now[now.length - 1 - same] === old[old.length - 1 - same]
  ) {
    same += 1;
  }
  return new Set(Array.from({ length: now.length - same - start }, (_, at) => start + at));
}

export const byTime = (a: { readonly atMs: number }, b: { readonly atMs: number }) =>
  a.atMs - b.atMs;

/** A line short enough to name a moment. */
function brief(text: string): string {
  const words = text.trim().replaceAll(/\s+/g, ' ');
  return words.length <= 90 ? words : `${words.slice(0, 89).trimEnd()}…`;
}

export function runWords(run: Run): string {
  const what = run.submitted ? 'Submitted' : 'Ran the tests';
  return `${what}: ${String(run.passed)} of ${String(run.total)} passed`;
}

function lineMoment(line: Line): Moment {
  return {
    id: line.id,
    atMs: line.atMs,
    endMs: line.endMs,
    kind: line.speaker === 'interviewer' ? 'prompt' : 'speech',
    label: brief(line.text),
  };
}

function runMoment(run: Run): Moment {
  return { id: run.id, atMs: run.atMs, endMs: run.atMs, kind: 'run', label: runWords(run) };
}

// --- demos --------------------------------------------------------------------------------

type Fields = Readonly<Record<string, unknown>>;

export function isFields(value: unknown): value is Fields {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export function text(value: unknown): string {
  return typeof value === 'string' ? value : '';
}

const number = (value: unknown): number => (typeof value === 'number' ? value : 0);

const APPROACH_CHANGES: Readonly<Record<string, string>> = {
  refine: 'The candidate improves the approach',
  correction: 'The candidate corrects the approach',
};

/** A demo's events are content JSON, so each is read with care and unknown ones are skipped. */
export function demoReplay(events: readonly unknown[], durationMs: number): Replay {
  const known = events.filter(isFields);
  const about = new Map(
    known
      .filter((event) => event.type === 'annotation')
      .map((event) => [text(event.turn), text(event.text)]),
  );
  const lines: Line[] = [];
  const code: CodeVersion[] = [];
  const runs: Run[] = [];
  const sounds: Sound[] = [];
  const moments: Moment[] = [];
  for (const event of known) {
    const atMs = number(event.t_ms);
    const turn = text(event.turn);
    if (event.type === 'speech') {
      const line: Line = {
        id: turn,
        atMs,
        endMs: number(event.end_ms),
        speaker: text(event.speaker).startsWith('interviewer') ? 'interviewer' : 'candidate',
        text: text(event.transcript),
        about: about.get(turn) ?? null,
      };
      lines.push(line);
      moments.push(lineMoment(line));
      sounds.push({
        id: turn,
        atMs,
        endMs: line.endMs,
        source: { kind: 'clip', id: text(event.clip) },
      });
    } else if (event.type === 'code_snapshot') {
      const id = `code:${text(event.snapshot)}`;
      code.push({ id, atMs, source: text(event.code), revision: null });
      moments.push({ id, atMs, endMs: atMs, kind: 'code', label: 'The code appears' });
    } else if (event.type === 'test_run') {
      const results = Array.isArray(event.results) ? event.results.filter(isFields) : [];
      const run: Run = {
        id: `run:${text(event.snapshot)}`,
        atMs,
        passed: number(event.passed),
        total: number(event.total),
        submitted: false,
        error: null,
        failed: results.filter((result) => result.passed !== true).map(({ case: id }) => text(id)),
        source: code.find(({ id }) => id === `code:${text(event.snapshot)}`)?.source ?? null,
      };
      runs.push(run);
      moments.push(runMoment(run));
    } else if (event.type === 'approach_change') {
      moments.push({
        id: `change:${turn}`,
        atMs,
        endMs: atMs,
        kind: 'marker',
        label: APPROACH_CHANGES[text(event.kind)] ?? 'The candidate changes the approach',
      });
    }
  }
  for (const list of [lines, code, runs, sounds, moments]) list.sort(byTime);
  return { durationMs, lines, code, runs, notes: [], sounds, moments };
}
