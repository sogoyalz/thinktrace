/** A learner's own session, from its stored events, as a `Replay`. */
import type { RunCompletedPayload, SessionEvent } from '../../lib/contracts/sessionEvents.ts';
import { followUpReason, saysExplained, signalLabel } from '../simulator/labels.ts';
import {
  byTime,
  type CodeVersion,
  type Line,
  type Moment,
  type Replay,
  type Run,
  runWords,
  type Sound,
} from './replay.ts';

/** Edits closer together than this are one stop on the timeline. Each still shows in the code. */
const ONE_EDIT_MS = 10_000;
/** Pauses in note-taking shorter than this are one stop too. */
const ONE_NOTE_MS = 20_000;
/** A caption that was only shown has no length of its own: about 150 words a minute. */
const MS_PER_WORD = 400;

/** A recording that can be played. */
export interface PlayableRecording {
  readonly id: string;
  readonly duration_ms: number | null;
}

/** Text of a recording; the times are within the recording. */
export interface SpokenPart {
  readonly id: string;
  readonly start_ms: number;
  readonly end_ms: number;
  readonly text: string;
}

interface SessionParts {
  readonly events: readonly SessionEvent[];
  readonly recordings: readonly PlayableRecording[];
  /** What was said in each recording, by the recording's id. */
  readonly spoken?: ReadonlyMap<string, readonly SpokenPart[]>;
  /** The problem's example tests, in order. Any other test is a hidden one. */
  readonly exampleIds: readonly string[];
  /** What the editor held at the start. Null for a session without code. */
  readonly startingCode: string | null;
  /** Null while the session is still open. */
  readonly durationMs: number | null;
}

function failedTests(run: RunCompletedPayload, exampleIds: readonly string[]): string[] {
  const failed = run.cases.filter((result) => result.status !== 'pass');
  const examples = failed.flatMap(({ case_id }) => {
    const at = exampleIds.indexOf(case_id);
    return at < 0 ? [] : [`Example ${String(at + 1)}`];
  });
  const hidden = failed.length - examples.length;
  return hidden === 0
    ? examples
    : [...examples, hidden === 1 ? '1 hidden test' : `${String(hidden)} hidden tests`];
}

/** Puts an edit or a note with the one just before it when they are close together. */
function addOrExtend(moments: Moment[], next: Moment, withinMs: number) {
  const last = moments.findLast((moment) => moment.kind !== 'prompt');
  if (last?.kind === next.kind && last.label === next.label && next.atMs - last.endMs < withinMs) {
    // The stop is where the edit is finished, so that the finished edit is what it shows.
    moments[moments.indexOf(last)] = { ...next, id: last.id };
  } else {
    moments.push(next);
  }
}

export function sessionReplay(parts: SessionParts): Replay {
  const events = [...parts.events].sort((a, b) => a.seq - b.seq);
  const lengths = new Map(parts.recordings.map(({ id, duration_ms }) => [id, duration_ms ?? 0]));
  const ended = new Map(
    events.flatMap((event) =>
      event.type === 'interviewer.prompt.ended'
        ? [[event.payload.playback_id, event] as const]
        : [],
    ),
  );
  const sources = new Map(
    events.flatMap((event) =>
      event.type === 'code.snapshot'
        ? [[event.payload.revision, event.payload.source] as const]
        : [],
    ),
  );
  const lines: Line[] = [];
  const code: CodeVersion[] =
    parts.startingCode === null
      ? []
      : [{ id: 'start', atMs: 0, source: parts.startingCode, revision: null }];
  const runs: Run[] = [];
  const notes: { atMs: number; text: string }[] = [];
  const noteTexts = new Map<string, string>();
  const recordings: Sound[] = [];
  const clips: Sound[] = [];
  const moments: Moment[] = [];
  const mark = (id: string, atMs: number, label: string) => {
    moments.push({ id, atMs, endMs: atMs, kind: 'marker', label });
  };

  /** Why the interviewer asked something about the learner's own words, by line. */
  const askedAbout = new Map<string, string>();
  const words: { line: Line; moment: Moment }[] = [];
  for (const event of events) {
    const { event_id: id, t_ms: atMs } = event;
    switch (event.type) {
      case 'code.snapshot': {
        const { source, revision } = event.payload;
        if (code.at(-1)?.source === source) break;
        addOrExtend(
          moments,
          { id, atMs, endMs: atMs, kind: 'code', label: 'You edit the code' },
          ONE_EDIT_MS,
        );
        code.push({ id, atMs, source, revision });
        break;
      }
      case 'run.completed': {
        const { payload } = event;
        const run: Run = {
          id: payload.run_id,
          atMs,
          passed: payload.passed,
          total: payload.total,
          submitted: payload.kind === 'submit',
          error: payload.error === null ? null : `${payload.error.type}: ${payload.error.message}`,
          failed: failedTests(payload, parts.exampleIds),
          source: sources.get(payload.revision) ?? null,
        };
        runs.push(run);
        moments.push({ id: run.id, atMs, endMs: atMs, kind: 'run', label: runWords(run) });
        break;
      }
      case 'run.failed':
        mark(id, atMs, 'Python could not run the code');
        break;
      case 'candidate.note': {
        noteTexts.set(event.payload.note_id, event.payload.text);
        notes.push({ atMs, text: [...noteTexts.values()].join('\n\n').trim() });
        addOrExtend(
          moments,
          { id, atMs, endMs: atMs, kind: 'speech', label: 'You write in your notes' },
          ONE_NOTE_MS,
        );
        break;
      }
      case 'hint.revealed':
        mark(id, atMs, `You open hint ${String(event.payload.level)}`);
        break;
      case 'simulator.step': {
        const asked = event.payload.follow_up;
        if (asked) askedAbout.set(asked.id, followUpReason(asked.why, asked.about));
        const label = signalLabel(event.payload.signal);
        if (label === null) break;
        lines.push({ id, atMs, endMs: atMs, speaker: 'candidate', text: label, about: null });
        const only = event.payload.basis === 'button' && saysExplained(event.payload.signal);
        mark(
          id,
          atMs,
          `You tell the interviewer: ${label}${only ? ' (no notes or recording)' : ''}`,
        );
        break;
      }
      case 'interviewer.prompt.started': {
        const { playback_id, text, clip_id } = event.payload;
        const end = ended.get(playback_id);
        const reading = text.split(/\s+/).length * MS_PER_WORD;
        const endMs = Math.max(atMs, end?.t_ms ?? atMs + reading);
        const about = askedAbout.get(event.payload.prompt_id) ?? null;
        lines.push({ id: playback_id, atMs, endMs, speaker: 'interviewer', text, about });
        moments.push({ id: playback_id, atMs, endMs, kind: 'prompt', label: text });
        const outcome = end?.payload.outcome;
        const heard = outcome === 'played' || outcome === 'stopped';
        if (clip_id !== null && heard) {
          clips.push({ id: playback_id, atMs, endMs, source: { kind: 'clip', id: clip_id } });
        }
        break;
      }
      case 'mic.segment.started': {
        const { recording_id } = event.payload;
        const length = lengths.get(recording_id) ?? 0;
        mark(
          id,
          atMs,
          length > 0 ? 'You start recording' : 'You start recording (no sound to play here)',
        );
        for (const part of parts.spoken?.get(recording_id) ?? []) {
          if (part.text === '') continue;
          const when = { id: part.id, atMs: atMs + part.start_ms, endMs: atMs + part.end_ms };
          words.push({
            line: { ...when, speaker: 'candidate', text: part.text, about: null },
            moment: { ...when, kind: 'speech', label: part.text },
          });
        }
        if (length > 0) {
          recordings.push({
            id: recording_id,
            atMs,
            endMs: atMs + length,
            source: { kind: 'recording', id: recording_id },
          });
        }
        break;
      }
      case 'session.events_lost':
        mark(id, atMs, 'Some work here could not be saved');
        break;
      case 'session.gap':
        mark(id, atMs, 'You come back after the page was closed');
        break;
      default:
        break;
    }
  }

  // Added last, so that they do not come between two edits of the same notes.
  lines.push(...words.map(({ line }) => line));
  moments.push(...words.map(({ moment }) => moment));

  // One sound at a time: the learner's own voice wins over the interviewer's clip.
  const sounds = [
    ...recordings,
    ...clips.filter(
      (clip) => !recordings.some((own) => own.atMs < clip.endMs && clip.atMs < own.endMs),
    ),
  ].sort(byTime);
  const last = Math.max(0, ...events.map((event) => event.t_ms));
  // Events are in the order they were stored. Finding a moment needs the order of time; what
  // happened at the same millisecond keeps the order it was stored in.
  for (const list of [lines, code, runs, notes, moments]) list.sort(byTime);
  return {
    durationMs: Math.max(parts.durationMs ?? 0, last),
    lines,
    code,
    runs,
    notes,
    sounds,
    moments,
  };
}
