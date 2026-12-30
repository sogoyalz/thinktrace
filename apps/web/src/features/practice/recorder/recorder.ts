/**
 * Records a practice session as events (packages/contracts/session-events.schema.json).
 *
 * - Every event gets the next seq (from 1) and the session time (SessionClock).
 * - Events are written to the outbox on this device first, one at a time in seq order, then
 *   sent by the Uploader. A failed write takes back its seq, so the server never sees a gap.
 * - Code is saved as `code.snapshot` events: 500 ms after typing stops, and before a run, a
 *   submission, when the editor loses focus, when the page is hidden and at the end. A snapshot
 *   is only written when the code changed; each one has the next revision and a SHA-256.
 * - Notes are saved 1 s after typing stops and when the box loses focus.
 * - Opening a session that already has events (after a reload) restores the newest code, notes
 *   and hints from the server and the outbox, and records a `session.gap`.
 * - When the device refuses to store an edit (its storage may be full), the upload state says so,
 *   the edit is copied like the ones below, and storing it is tried again until it works.
 * - When the page is hidden or closed, edits not saved yet are also copied synchronously
 *   (drafts.ts), because the outbox write may not finish; the next open records them.
 */
import type { components } from '../../../lib/api/schema.ts';
import type {
  CodeSnapshotPayload,
  Mode,
  RunKind,
  SessionEvent,
} from '../../../lib/contracts/sessionEvents.ts';
import type { Basis, Step, TimedStep } from '../../simulator/engine.ts';
import type { RunResult } from '../../../lib/runner/types.ts';
import { ApiError } from '../../../lib/api/errors.ts';
import { storableCode, storableText, storableValue } from '../../../lib/storableText.ts';
import { SessionClock } from './clock.ts';
import { browserDrafts, type Draft, type DraftStore } from './drafts.ts';
import { runPayload } from './fitRun.ts';
import type { Outbox, OutboxRow, SessionMark } from './outbox.ts';
import { type SendBatch, takeBatch, type UploadState, Uploader } from './uploader.ts';

export type ResumeState = components['schemas']['ResumeOut'];
export type SnapshotReason = CodeSnapshotPayload['reason'];

/** The contract's limit on one snapshot's code, in UTF-8 bytes. */
export const MAX_CODE_BYTES = 64 * 1024;
export const MAX_NOTE_CHARS = 20_000;
export const NOTES_ID = 'notes';

export interface SavedCode {
  readonly revision: number;
  readonly source: string;
  readonly sha256: string;
}

export interface RecorderStart {
  /** Whose session it is, so that signing out clears only their work from this device. */
  readonly userId?: string;
  readonly sessionId: string;
  readonly mode: Mode;
  readonly problemId: string;
  readonly problemVersion: number;
  /** The code a new session starts with: the starter code, or the buggy code in debug mode. */
  readonly startingCode: string;
  /** What the server already has (GET /sessions/{id}: resume). */
  readonly resume: ResumeState;
}

export interface RecorderDeps {
  readonly outbox: Outbox;
  readonly send: SendBatch;
  /** What the server has now, for when the page's copy turns out to be out of date. */
  readonly readResume: () => Promise<ResumeState>;
  readonly onUpload?: (state: UploadState) => void;
  /** The monotonic clock, in ms (performance.now). */
  readonly now?: () => number;
  /** The wall clock, in ms (Date.now): only to say how long the page was closed. */
  readonly wallNow?: () => number;
  readonly newId?: () => string;
  /** Where unsaved edits are copied when the page is hidden; localStorage by default. */
  readonly drafts?: DraftStore;
  readonly snapshotDelayMs?: number;
  readonly noteDelayMs?: number;
  readonly uploadDelayMs?: number;
  readonly baseBackoffMs?: number;
  /** How long after the device refused to store an edit to try again. */
  readonly storeAgainMs?: number;
}

/** What the page shows when it opens: the newest saved code, notes and hints. */
export interface Restored {
  readonly code: string;
  readonly notes: Readonly<Record<string, string>>;
  readonly hintsRevealed: readonly string[];
  /** Simulator sessions: the interview so far, in order. */
  readonly interviewSteps: readonly TimedStep[];
  /** True when the session was already under way (the page was reloaded or reopened). */
  readonly resumed: boolean;
}

/** Code longer than a snapshot may be: it stays in the editor, but is not saved. */
export class CodeTooLargeError extends Error {
  constructor() {
    super(
      `Your code is longer than ${String(MAX_CODE_BYTES / 1024)} KB, so it cannot be saved. Remove some of it to save again.`,
    );
    this.name = 'CodeTooLargeError';
  }
}

/** The device refused to store something. */
export class NotStoredError extends ApiError {
  constructor(cause: unknown) {
    super({
      kind: 'server',
      status: 0,
      code: 'not_stored',
      message: 'This browser could not store your work. Its storage may be full.',
      retryable: true,
      cause,
    });
    this.name = 'NotStoredError';
  }
}

type PayloadOf<T extends SessionEvent['type']> = Extract<SessionEvent, { type: T }>['payload'];

export async function sha256Hex(text: string): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, '0')).join('');
}

function utf8Bytes(text: string): number {
  return new TextEncoder().encode(text).length;
}

/**
 * True when the server has another text for a note than the one that still waits here, though it
 * has passed that event's number: either it stored the event and the answer was lost, and the
 * note was changed on another device since, or another device used the number first.
 */
function olderNoteWaits(rows: readonly OutboxRow[], resume: ResumeState): boolean {
  const waiting = new Map<string, { seq: number; text: string }>();
  for (const { event, seq } of rows) {
    if (event.type === 'candidate.note')
      waiting.set(event.payload.note_id, { seq, text: event.payload.text });
  }
  return [...waiting].some(
    ([id, note]) => note.seq <= resume.last_seq && resume.notes[id] !== note.text,
  );
}

interface Opening {
  readonly lastSeq: number;
  readonly lastT: number;
  readonly code: SavedCode | null;
  readonly notes: Record<string, string>;
  readonly hints: Set<string>;
  /** session.ended is already written (an earlier try to finish did not get through). */
  readonly ended: boolean;
  readonly lastSegmentNo: number;
}

export class SessionRecorder {
  readonly #start: RecorderStart;
  readonly #deps: RecorderDeps;
  readonly #clock: SessionClock;
  readonly #uploader: Uploader;
  #seq: number;
  #saved: SavedCode | null;
  #latestSource: string;
  #savedNotes: Record<string, string>;
  /** Edits on their way to the device's storage. A page that closes now can't tell if they arrive. */
  #storingCode: string | null = null;
  readonly #storingNotes = new Map<string, string>();
  readonly #latestNotes = new Map<string, string>();
  readonly #hints: Set<string>;
  #queue: Promise<unknown> = Promise.resolve();
  #codeTimer: ReturnType<typeof setTimeout> | null = null;
  readonly #noteTimers = new Map<string, ReturnType<typeof setTimeout>>();
  #storeTimer: ReturnType<typeof setTimeout> | null = null;
  #unstored = false;
  #closed = false;
  #ended: boolean;
  #lastSegmentNo: number;

  private constructor(start: RecorderStart, deps: RecorderDeps, opening: Opening) {
    this.#start = start;
    this.#deps = deps;
    this.#clock = new SessionClock(opening.lastT, deps.now);
    this.#seq = opening.lastSeq;
    this.#saved = opening.code;
    this.#latestSource = opening.code?.source ?? start.startingCode;
    this.#savedNotes = opening.notes;
    this.#hints = opening.hints;
    this.#ended = opening.ended;
    this.#lastSegmentNo = opening.lastSegmentNo;
    this.#uploader = new Uploader({
      sessionId: start.sessionId,
      outbox: deps.outbox,
      send: deps.send,
      onState: () => {
        this.#report();
      },
      ...(deps.uploadDelayMs === undefined ? {} : { delayMs: deps.uploadDelayMs }),
      ...(deps.baseBackoffMs === undefined ? {} : { baseBackoffMs: deps.baseBackoffMs }),
    });
  }

  /** Start recording a session, or carry on with one this device or the server has events for. */
  static async open(
    start: RecorderStart,
    deps: RecorderDeps,
  ): Promise<{ recorder: SessionRecorder; restored: Restored }> {
    const { outbox } = deps;
    const [waiting, mark] = await Promise.all([
      outbox.pending(start.sessionId),
      outbox.mark(start.sessionId),
    ]);
    let rows = waiting;
    // The page may hold a copy of the session from before this device's last events were sent,
    // for example after leaving the room by a link and coming back. Opening with it would show
    // old work, and save that over the newer work.
    const covered = (rows[0]?.seq ?? Number.POSITIVE_INFINITY) <= start.resume.last_seq + 1;
    const outOfDate = (mark?.last_seq ?? 0) > start.resume.last_seq && !covered;
    let resume = outOfDate ? await deps.readResume() : start.resume;
    if (olderNoteWaits(rows, resume)) {
      // Sending tells the two apart: what the server already has, it calls a duplicate.
      const known = rows.filter((row) => row.seq <= resume.last_seq);
      try {
        for (let rest = known; rest.length > 0;) {
          const batch = takeBatch(rest);
          await deps.send(
            start.sessionId,
            batch.map((row) => row.event),
          );
          rest = rest.slice(batch.length);
        }
        await outbox.remove(
          start.sessionId,
          known.map((row) => row.seq),
        );
        rows = rows.filter((row) => row.seq > resume.last_seq);
        resume = await deps.readResume();
      } catch {
        // Offline, or a conflict: what waits here is shown, and the uploader says what is wrong.
      }
    }
    const drafts = deps.drafts ?? browserDrafts;
    const draft = drafts.read(start.sessionId);
    let code: SavedCode | null = resume.code;
    const notes: Record<string, string> = { ...resume.notes };
    const hints = new Set(resume.hints_revealed);
    // By seq: an event can be both stored on the server and still waiting here.
    const steps = new Map<number, TimedStep>(
      resume.interview_steps.map(({ seq, ...step }) => [seq, step]),
    );
    let lastSegmentNo = resume.mic.last_segment_no;
    // A recording that was going when the page closed: nothing has said yet that it is over.
    let openSegment = resume.mic.open;
    let lastT = Math.max(resume.last_t_ms, mark?.last_t_ms ?? 0, draft?.t_ms ?? 0);
    for (const { event, seq } of rows) {
      lastT = Math.max(lastT, event.t_ms);
      if (
        event.type === 'code.snapshot' &&
        (code === null || event.payload.revision > code.revision)
      ) {
        code = {
          revision: event.payload.revision,
          source: event.payload.source,
          sha256: event.payload.sha256,
        };
      } else if (event.type === 'candidate.note') {
        notes[event.payload.note_id] = event.payload.text;
      } else if (event.type === 'hint.revealed') {
        hints.add(event.payload.hint_id);
      } else if (event.type === 'simulator.step') {
        steps.set(seq, { ...event.payload, t_ms: event.t_ms });
      } else if (event.type === 'mic.segment.started') {
        const { recording_id, segment_no } = event.payload;
        lastSegmentNo = Math.max(lastSegmentNo, segment_no);
        openSegment = { recording_id, segment_no };
      } else if (
        event.type === 'mic.segment.ended' &&
        openSegment?.recording_id === event.payload.recording_id
      ) {
        openSegment = null;
      }
    }
    const lastSeq = Math.max(resume.last_seq, mark?.last_seq ?? 0, rows.at(-1)?.seq ?? 0);
    const ended = rows.some(({ event }) => event.type === 'session.ended');
    const recorder = new SessionRecorder(start, deps, {
      lastSeq,
      lastT,
      code,
      notes,
      hints,
      ended,
      lastSegmentNo,
    });

    try {
      await recorder.#begin(lastSeq, lastT, mark, openSegment, code === null, draft);
    } catch (error) {
      recorder.stop();
      throw error;
    }
    drafts.clear(start.sessionId);
    return {
      recorder,
      restored: {
        code: recorder.#latestSource,
        notes: { ...notes },
        hintsRevealed: [...hints],
        interviewSteps: [...steps.entries()].sort(([a], [b]) => a - b).map(([, step]) => step),
        resumed: lastSeq > 0,
      },
    };
  }

  /** The first events of this page: a new session's start, or a gap and what a reload cut off. */
  async #begin(
    lastSeq: number,
    lastT: number,
    mark: SessionMark | undefined,
    openSegment: ResumeState['mic']['open'],
    isNew: boolean,
    draft: Draft | null,
  ): Promise<void> {
    if (lastSeq === 0) {
      const start = this.#start;
      await this.#serial(() =>
        this.#append('session.started', {
          mode: start.mode,
          problem_id: start.problemId,
          problem_version: start.problemVersion,
          language: 'python',
        }),
      );
    } else {
      const wallGap = mark === undefined ? null : Math.max(0, this.#wallNow() - mark.wall_ms);
      await this.#serial(() =>
        this.#append('session.gap', {
          reason: 'reload',
          previous_t_ms: lastT,
          resumed_t_ms: lastT,
          wall_gap_ms: wallGap,
        }),
      );
    }
    if (openSegment !== null) await this.micEnded({ ...openSegment, reason: 'page_closed' });
    if (isNew) await this.saveCode('start');
    else if (draft !== null) await this.#recordDraft(draft);
  }

  /** Session time now, in ms. */
  time(): number {
    return this.#clock.read();
  }

  get lastSeq(): number {
    return this.#seq;
  }

  /** The number of the last recording made in this session; 0 before the first. */
  get lastSegmentNo(): number {
    return this.#lastSegmentNo;
  }

  get savedCode(): SavedCode | null {
    return this.#saved;
  }

  get uploadState(): UploadState {
    return this.#unstored ? { kind: 'unstored' } : this.#uploader.state;
  }

  #report(): void {
    this.#deps.onUpload?.(this.uploadState);
  }

  /** The device refused to store an edit: say so, keep a copy, and try again until it works. */
  #couldNotStore(): void {
    if (this.#closed) return;
    this.keepDraft();
    this.#unstored = true;
    this.#report();
    this.#storeTimer ??= setTimeout(() => {
      this.#storeTimer = null;
      this.saveAll('edit').catch(() => undefined);
    }, this.#deps.storeAgainMs ?? 5000);
  }

  /** The editor changed: save it once typing pauses. */
  codeChanged(source: string): void {
    if (this.#closed) return;
    this.#latestSource = storableCode(source);
    if (this.#codeTimer !== null) clearTimeout(this.#codeTimer);
    this.#codeTimer = setTimeout(() => {
      this.#codeTimer = null;
      this.saveCode('edit').catch(() => undefined);
    }, this.#deps.snapshotDelayMs ?? 500);
  }

  /** Save the editor's code now, if it changed. Resolves with the saved code. */
  saveCode(reason: SnapshotReason): Promise<SavedCode> {
    if (this.#codeTimer !== null) {
      clearTimeout(this.#codeTimer);
      this.#codeTimer = null;
    }
    return this.#serial(async () => {
      const source = this.#latestSource;
      if (this.#saved !== null && this.#saved.source === source) return this.#saved;
      if (utf8Bytes(source) > MAX_CODE_BYTES) throw new CodeTooLargeError();
      this.#storingCode = source;
      try {
        const code: SavedCode = {
          revision: (this.#saved?.revision ?? 0) + 1,
          source,
          sha256: await sha256Hex(source),
        };
        await this.#appendEdit('code.snapshot', {
          language: 'python',
          source: code.source,
          revision: code.revision,
          sha256: code.sha256,
          reason,
        });
        this.#saved = code;
        return code;
      } finally {
        this.#storingCode = null;
      }
    });
  }

  /** A note changed: save it once typing pauses. */
  noteChanged(noteId: string, text: string): void {
    if (this.#closed) return;
    this.#latestNotes.set(noteId, storableText(text.slice(0, MAX_NOTE_CHARS)));
    const timer = this.#noteTimers.get(noteId);
    if (timer !== undefined) clearTimeout(timer);
    this.#noteTimers.set(
      noteId,
      setTimeout(() => {
        this.#noteTimers.delete(noteId);
        this.saveNote(noteId).catch(() => undefined);
      }, this.#deps.noteDelayMs ?? 1000),
    );
  }

  saveNote(noteId: string): Promise<void> {
    const timer = this.#noteTimers.get(noteId);
    if (timer !== undefined) clearTimeout(timer);
    this.#noteTimers.delete(noteId);
    return this.#serial(async () => {
      const text = this.#latestNotes.get(noteId);
      if (text === undefined || text === (this.#savedNotes[noteId] ?? '')) return;
      this.#storingNotes.set(noteId, text);
      try {
        await this.#appendEdit('candidate.note', { note_id: noteId, text, source: 'typed' });
        this.#savedNotes[noteId] = text;
      } finally {
        this.#storingNotes.delete(noteId);
      }
    });
  }

  revealHint(hintId: string, level: number): Promise<void> {
    return this.#serial(async () => {
      if (this.#hints.has(hintId)) return;
      await this.#append('hint.revealed', { hint_id: hintId, level });
      this.#hints.add(hintId);
    });
  }

  /** A signal in a mock interview, and where it took the interview. */
  recordStep(step: Step, basis: Basis): Promise<void> {
    const { signal, say, stage, hint_level, follow_up, covered } = step;
    const [first, ...others] = covered ?? [];
    return this.#serial(() =>
      this.#append('simulator.step', {
        signal,
        say: [...say],
        stage,
        hint_level,
        basis,
        ...(follow_up == null
          ? {}
          : {
              follow_up: {
                id: follow_up.id,
                why: follow_up.why,
                ...(follow_up.about == null ? {} : { about: storableText(follow_up.about) }),
              },
            }),
        ...(first === undefined ? {} : { covered: [first, ...others] }),
      }),
    );
  }

  promptStarted(prompt: PayloadOf<'interviewer.prompt.started'>): Promise<void> {
    return this.#serial(() => this.#append('interviewer.prompt.started', prompt));
  }

  promptEnded(prompt: PayloadOf<'interviewer.prompt.ended'>): Promise<void> {
    return this.#serial(() => this.#append('interviewer.prompt.ended', prompt));
  }

  micStarted(segment: PayloadOf<'mic.segment.started'>): Promise<void> {
    this.#lastSegmentNo = Math.max(this.#lastSegmentNo, segment.segment_no);
    return this.#serial(() => this.#append('mic.segment.started', segment));
  }

  micEnded(segment: PayloadOf<'mic.segment.ended'>): Promise<void> {
    return this.#serial(() => this.#append('mic.segment.ended', segment));
  }

  /** The server has a part of the recording. Parts that arrive after the end are not noted. */
  micChunkStored(chunk: PayloadOf<'mic.chunk.stored'>): Promise<void> {
    return this.#serial(async () => {
      if (this.#ended || this.#closed) return;
      await this.#append('mic.chunk.stored', chunk);
    });
  }

  /** Save the code and record that a run is starting. */
  async startRun(
    kind: RunKind,
    caseIds: readonly string[],
  ): Promise<{ runId: string; code: SavedCode }> {
    const code = await this.saveCode(kind);
    const runId = this.#newId();
    await this.#serial(() =>
      this.#append('run.requested', {
        run_id: runId,
        kind,
        revision: code.revision,
        sha256: code.sha256,
        case_ids: [...caseIds],
      }),
    );
    return { runId, code };
  }

  completeRun(runId: string, kind: RunKind, revision: number, result: RunResult): Promise<void> {
    return this.#serial(() =>
      this.#append('run.completed', runPayload(runId, kind, revision, result)),
    );
  }

  failRun(runId: string, message: string): Promise<void> {
    return this.#serial(() =>
      this.#append('run.failed', { run_id: runId, message: message.slice(0, 500) }),
    );
  }

  /** The learner submitted this code; runId is the run that checked it. */
  submitted(code: SavedCode, runId: string | null): Promise<void> {
    return this.#serial(() =>
      this.#append('session.submitted', {
        revision: code.revision,
        sha256: code.sha256,
        run_id: runId,
      }),
    );
  }

  /**
   * Copy the edits not saved yet to the draft store, at once (the page may be closing and the
   * outbox write may not finish). Call it before saveAll when the page is hidden.
   */
  keepDraft(): void {
    if (this.#closed) return;
    const draft: {
      t_ms: number;
      code?: NonNullable<Draft['code']>;
      notes?: Record<string, NonNullable<Draft['notes']>[string]>;
    } = { t_ms: this.time() };
    const saved = this.#saved;
    const source = this.#latestSource;
    const storing = this.#storingCode;
    if (
      saved !== null &&
      (source !== saved.source || (storing !== null && storing !== source)) &&
      utf8Bytes(source) <= MAX_CODE_BYTES
    ) {
      draft.code = { source, base: saved.revision, ...(storing === null ? {} : { storing }) };
    }
    for (const [noteId, text] of this.#latestNotes) {
      const base = this.#savedNotes[noteId] ?? '';
      const going = this.#storingNotes.get(noteId);
      if (text !== base || (going !== undefined && going !== text)) {
        (draft.notes ??= {})[noteId] = {
          text,
          base,
          ...(going === undefined ? {} : { storing: going }),
        };
      }
    }
    if (draft.code === undefined && draft.notes === undefined) this.#drafts.clear(this.#id);
    else this.#drafts.write(this.#id, draft);
  }

  /** Record a draft's edits, unless something newer was saved since it was taken. */
  async #recordDraft(draft: Draft): Promise<void> {
    const { code } = draft;
    const saved = this.#saved;
    // What was being stored when the copy was taken may have got through after all.
    const gotThrough = saved?.revision === (code?.base ?? 0) + 1 && saved.source === code?.storing;
    if (code !== undefined && (saved?.revision === code.base || gotThrough)) {
      this.#latestSource = storableCode(code.source);
      await this.saveCode('hidden').catch((error: unknown) => {
        if (!(error instanceof CodeTooLargeError)) throw error;
      });
    }
    for (const [noteId, note] of Object.entries(draft.notes ?? {})) {
      const text = this.#savedNotes[noteId] ?? '';
      if (text !== note.base && text !== note.storing) continue;
      this.#latestNotes.set(noteId, storableText(note.text.slice(0, MAX_NOTE_CHARS)));
      await this.saveNote(noteId);
    }
  }

  /** Save the code and every note now (the editor lost focus, or the page is being hidden). */
  async saveAll(reason: 'edit' | 'blur' | 'hidden' | 'end'): Promise<void> {
    const notes = [...new Set([...this.#latestNotes.keys(), ...this.#noteTimers.keys()])];
    await Promise.all([
      this.saveCode(reason).catch((error: unknown) => {
        if (!(error instanceof CodeTooLargeError)) throw error;
      }),
      ...notes.map((noteId) => this.saveNote(noteId)),
    ]);
    if (this.#unstored) {
      this.#unstored = false;
      this.#report();
    }
    // The copy taken on the way out goes, unless something was typed while this was being stored.
    this.keepDraft();
  }

  /**
   * Record the end of the session and send everything. Resolves with the last seq. Safe to call
   * again when sending failed: session.ended is written once.
   */
  async end(): Promise<number> {
    await this.saveAll('end');
    await this.#serial(async () => {
      if (this.#ended) return;
      await this.#append('session.ended', { reason: 'finished' });
      this.#ended = true;
    });
    await this.#uploader.flush();
    return this.#seq;
  }

  /** Send everything now (e.g. before finishing). */
  flush(): Promise<void> {
    return this.#uploader.flush();
  }

  /**
   * Go on without what the server refuses, when the learner has chosen to. A
   * `session.events_lost` event takes its place, so that the session has no hole in it and says
   * that something is missing. The code and notes as they are now are saved again at the end.
   */
  async leaveOutUnsaved(): Promise<void> {
    const state = this.#uploader.state;
    if (state.kind !== 'stopped' || state.remedy === null) return;
    const { remedy } = state;
    await this.#serial(async () => {
      const { outbox, readResume } = this.#deps;
      const rows = await outbox.pending(this.#id);
      const [first] = rows;
      if (first === undefined) return;
      let lost: readonly OutboxRow[] = [first];
      let { seq } = first;
      let lastSeq = this.#seq;
      if (remedy === 'rest') {
        const resume = await readResume();
        const unsaved = rows.filter((row) => row.seq > resume.last_seq);
        lost = unsaved.length > 0 ? unsaved : rows;
        seq = resume.last_seq + 1;
        lastSeq = seq;
        for (const [noteId, text] of Object.entries(this.#savedNotes)) {
          if (!this.#latestNotes.has(noteId)) this.#latestNotes.set(noteId, text);
        }
        this.#savedNotes = { ...resume.notes };
        this.#saved = resume.code;
        this.#ended = false;
      }
      const event: SessionEvent = {
        schema_version: 1,
        event_id: this.#newId(),
        seq,
        t_ms: remedy === 'rest' ? this.#clock.read() : first.event.t_ms,
        type: 'session.events_lost',
        payload: {
          count: lost.length,
          types: [...new Set(lost.map((row) => row.event.type))] as [string, ...string[]],
        },
      };
      const gone = remedy === 'rest' ? rows : lost;
      await outbox.leaveOut(
        { session_id: this.#id, seq, event },
        gone.map((row) => row.seq),
        lastSeq,
      );
      this.#seq = lastSeq;
    });
    if (remedy === 'event') this.#uploader.retry();
  }

  retryUpload(): void {
    this.#uploader.retry();
  }

  /** Stop recording: save what is waiting, try once more to send it, then let go. */
  async close(): Promise<void> {
    if (this.#closed) return;
    try {
      await this.saveAll('hidden');
    } catch {
      // Saving can fail (storage full): keep a copy of the edits for next time.
      this.keepDraft();
    }
    this.#closed = true;
    try {
      await this.#uploader.flush();
    } catch {
      // Waiting events stay in the outbox and go when the session is next opened.
    } finally {
      this.#uploader.dispose();
    }
  }

  /** Stop at once: nothing more is saved or sent. What is in the outbox stays there. */
  stop(): void {
    this.#closed = true;
    if (this.#codeTimer !== null) clearTimeout(this.#codeTimer);
    this.#codeTimer = null;
    if (this.#storeTimer !== null) clearTimeout(this.#storeTimer);
    this.#storeTimer = null;
    for (const timer of this.#noteTimers.values()) clearTimeout(timer);
    this.#noteTimers.clear();
    this.#uploader.dispose();
  }

  /** Forget the session on this device (after it finished or was deleted). */
  async forget(): Promise<void> {
    this.stop();
    this.#drafts.clear(this.#id);
    await this.#deps.outbox.clear(this.#id);
  }

  get #id(): string {
    return this.#start.sessionId;
  }

  get #drafts(): DraftStore {
    return this.#deps.drafts ?? browserDrafts;
  }

  #wallNow(): number {
    return (this.#deps.wallNow ?? Date.now)();
  }

  #newId(): string {
    return (this.#deps.newId ?? (() => crypto.randomUUID()))();
  }

  /** Run one change at a time, in order, so seq follows the order of writes. */
  #serial<T>(work: () => Promise<T>): Promise<T> {
    const run = this.#queue.then(work);
    this.#queue = run.catch(() => undefined);
    return run;
  }

  /** The same for an edit, which can be stored later when the device refuses it now. */
  async #appendEdit<T extends 'code.snapshot' | 'candidate.note'>(
    type: T,
    payload: PayloadOf<T>,
  ): Promise<void> {
    try {
      await this.#append(type, payload);
    } catch (error) {
      if (error instanceof NotStoredError) this.#couldNotStore();
      throw error;
    }
  }

  /** Write the next event to the outbox. Only call inside #serial. */
  async #append<T extends SessionEvent['type']>(type: T, payload: PayloadOf<T>): Promise<void> {
    if (this.#closed) throw new Error('This session is no longer being recorded on this page.');
    const seq = this.#seq + 1;
    const event = {
      schema_version: 1,
      event_id: this.#newId(),
      seq,
      t_ms: this.#clock.read(),
      type,
      payload: storableValue(payload),
    } as SessionEvent;
    await this.#deps.outbox
      .add({ session_id: this.#start.sessionId, seq, event }, this.#wallNow(), this.#start.userId)
      .catch((error: unknown) => {
        throw new NotStoredError(error);
      });
    this.#seq = seq;
    this.#uploader.kick();
  }
}
