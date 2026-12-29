/**
 * Generated from packages/contracts/session-events.schema.json by `pnpm gen:contracts`.
 * Do not edit by hand: change the schema and run the command again.
 */

/**
 * One event in a practice session's log (PROJECT_PLAN.md section 6.1). The browser writes events; the API checks each one against this schema and rejects unknown types. Times are milliseconds from the session's start, on the browser's monotonic clock. seq orders events and starts at 1.
 */
export type SessionEvent =
  | SessionStartedEvent
  | SessionGapEvent
  | SessionEndedEvent
  | SessionEventsLostEvent
  | SessionSubmittedEvent
  | CodeSnapshotEvent
  | RunRequestedEvent
  | RunCompletedEvent
  | RunFailedEvent
  | CandidateNoteEvent
  | HintRevealedEvent
  | SimulatorStepEvent
  | InterviewerPromptStartedEvent
  | InterviewerPromptEndedEvent
  | MicSegmentStartedEvent
  | MicSegmentEndedEvent
  | MicChunkStoredEvent;
export type Uuid = string;
export type Seq = number;
/**
 * Milliseconds from the session's start. At most seven days.
 */
export type TimeMs = number;
export type Mode = 'practice' | 'explain_only' | 'debug' | 'simulator';
export type Slug = string;
/**
 * The code's revision: 1 for the first snapshot, then one more for each change.
 */
export type Revision = number;
export type Sha256 = string;
/**
 * run: the visible example tests. submit: every test, hidden ones included.
 */
export type RunKind = 'run' | 'submit';
export type CaseId = string;
/**
 * The session's recordings are numbered from 1 in the order they were made.
 */
export type SegmentNo = number;

export interface SessionStartedEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'session.started';
  payload: SessionStartedPayload;
}
export interface SessionStartedPayload {
  mode: Mode;
  problem_id: Slug;
  problem_version: number;
  language: 'python';
}
export interface SessionGapEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'session.gap';
  payload: SessionGapPayload;
}
/**
 * The page was reloaded or reopened. Session time carries on from the last saved event (previous_t_ms); the time the page was closed is not counted. wall_gap_ms is how long that was by the wall clock, when known.
 */
export interface SessionGapPayload {
  reason: 'reload';
  previous_t_ms: TimeMs;
  resumed_t_ms: TimeMs;
  wall_gap_ms: number | null;
}
export interface SessionEndedEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'session.ended';
  payload: SessionEndedPayload;
}
export interface SessionEndedPayload {
  reason: 'finished';
}
export interface SessionEventsLostEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'session.events_lost';
  payload: SessionEventsLostPayload;
}
/**
 * Work that could not be saved and that the learner chose to leave out, so that the session could go on or end. It takes the place of the events that were lost.
 */
export interface SessionEventsLostPayload {
  count: number;
  /**
   * The kinds of event that were lost, each once.
   *
   * @minItems 1
   * @maxItems 30
   */
  types: [string, ...string[]];
}
export interface SessionSubmittedEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'session.submitted';
  payload: SessionSubmittedPayload;
}
export interface SessionSubmittedPayload {
  revision: Revision;
  sha256: Sha256;
  run_id: Uuid | null;
}
export interface CodeSnapshotEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'code.snapshot';
  payload: CodeSnapshotPayload;
}
/**
 * The whole source. Sent 500 ms after typing stops, and straight away before a run, a submit, when the editor loses focus and when the session ends. At most 64 KiB in UTF-8 (the API checks bytes; the schema can only count characters).
 */
export interface CodeSnapshotPayload {
  language: 'python';
  source: string;
  revision: Revision;
  sha256: Sha256;
  reason: 'start' | 'edit' | 'run' | 'submit' | 'blur' | 'end' | 'hidden';
}
export interface RunRequestedEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'run.requested';
  payload: RunRequestedPayload;
}
export interface RunRequestedPayload {
  run_id: Uuid;
  kind: RunKind;
  revision: Revision;
  sha256: Sha256;
  /**
   * @maxItems 100
   */
  case_ids: CaseId[];
}
export interface RunCompletedEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'run.completed';
  payload: RunCompletedPayload;
}
export interface RunCompletedPayload {
  run_id: Uuid;
  kind: RunKind;
  revision: Revision;
  status: 'pass' | 'fail' | 'error' | 'timeout';
  passed: number;
  total: number;
  /**
   * @maxItems 100
   */
  cases: CaseResult[];
  stdout: string;
  error: CodeError | null;
  output_truncated: boolean;
  elapsed_ms: number;
  runner_version: string;
}
export interface CaseResult {
  case_id: CaseId;
  status: 'pass' | 'fail' | 'error' | 'timeout' | 'not_run';
  got: string | null;
  expected: string | null;
  stdout: string;
  error: CodeError | null;
  note: string | null;
  elapsed_ms: number;
}
export interface CodeError {
  type: string;
  message: string;
  line: number | null;
  traceback: string;
}
export interface RunFailedEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'run.failed';
  payload: RunFailedPayload;
}
/**
 * The runner itself could not run the code (for example, Python failed to load). Not a wrong answer.
 */
export interface RunFailedPayload {
  run_id: Uuid;
  message: string;
}
export interface CandidateNoteEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'candidate.note';
  payload: CandidateNotePayload;
}
/**
 * The whole text of a note, sent a moment after typing stops. The latest event for a note_id is its current text.
 */
export interface CandidateNotePayload {
  note_id: Slug;
  text: string;
  source: 'typed';
}
export interface HintRevealedEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'hint.revealed';
  payload: HintRevealedPayload;
}
export interface HintRevealedPayload {
  hint_id: string;
  level: number;
}
export interface SimulatorStepEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'simulator.step';
  payload: SimulatorStepPayload;
}
/**
 * Interview simulator: something the learner did, and where the rules took the interview.
 */
export interface SimulatorStepPayload {
  signal: Slug;
  stage: Slug;
  hint_level: number;
  /**
   * The interviewer's lines for this step, in order.
   *
   * @maxItems 10
   */
  say: Slug[];
  /**
   * What the browser had to go on: the room saw it happen, or the learner pressed a button and there were new notes, a recording, or nothing but the button. It never changes the interview. Missing in older sessions.
   */
  basis?: 'room' | 'notes' | 'recording' | 'button';
  /**
   * A question about the learner's own words that took the place of the rule's line. Its id is the only one in say. Missing when none was asked.
   */
  follow_up?: {
    id: Slug;
    /**
     * What it is about: a claim to look at again, something the problem does not promise, code that differs from the words, a cost, something the learner was unsure of or said in a few words, a missing reason or plan, a test, the learner's own question, or tests that keep failing.
     */
    why:
      | 'second_look'
      | 'promise'
      | 'code'
      | 'cost'
      | 'unsure'
      | 'short'
      | 'reason'
      | 'way'
      | 'test'
      | 'given'
      | 'stuck';
    /**
     * The sentence in the notes that it is about. Never words from a recording, which can be deleted on their own.
     */
    about?: string;
  };
  /**
   * The problem's own questions that the learner's words answered already, so they are not asked. Missing when there are none.
   *
   * @minItems 1
   * @maxItems 20
   */
  covered?: [Slug, ...Slug[]];
}
export interface InterviewerPromptStartedEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'interviewer.prompt.started';
  payload: InterviewerPromptStartedPayload;
}
/**
 * The interviewer starts a line, as audio with its caption or as a caption alone.
 */
export interface InterviewerPromptStartedPayload {
  playback_id: Uuid;
  prompt_id: Slug;
  text: string;
  /**
   * The clip being played; null when the line is only shown.
   */
  clip_id: Slug | null;
  /**
   * The signal it answers, or heard_again.
   */
  reason: string;
}
export interface InterviewerPromptEndedEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'interviewer.prompt.ended';
  payload: InterviewerPromptEndedPayload;
}
/**
 * The line started with the same playback_id is over.
 */
export interface InterviewerPromptEndedPayload {
  playback_id: Uuid;
  prompt_id: Slug;
  /**
   * played: heard to the end. shown: a caption alone. stopped: cut short. failed: the audio could not be played.
   */
  outcome: 'played' | 'shown' | 'stopped' | 'failed';
}
export interface MicSegmentStartedEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'mic.segment.started';
  payload: MicSegmentStartedPayload;
}
/**
 * The microphone started recording. The event's t_ms is where the recording starts on the session's timeline.
 */
export interface MicSegmentStartedPayload {
  recording_id: Uuid;
  segment_no: SegmentNo;
  mime: 'audio/webm' | 'audio/mp4';
}
export interface MicSegmentEndedEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'mic.segment.ended';
  payload: MicSegmentEndedPayload;
}
/**
 * The recording is over; nothing more is added to it.
 */
export interface MicSegmentEndedPayload {
  recording_id: Uuid;
  segment_no: SegmentNo;
  /**
   * stopped: by the learner. session_ended: the session ended. limit: it reached the longest allowed. interrupted: the microphone went away. page_closed: the page was closed or reloaded; the last seconds may be missing.
   */
  reason: 'stopped' | 'session_ended' | 'limit' | 'interrupted' | 'page_closed';
}
export interface MicChunkStoredEvent {
  schema_version: 1;
  event_id: Uuid;
  seq: Seq;
  t_ms: TimeMs;
  type: 'mic.chunk.stored';
  payload: MicChunkStoredPayload;
}
/**
 * A part of the recording reached the server. t_ms is when it arrived, not where its sound belongs.
 */
export interface MicChunkStoredPayload {
  recording_id: Uuid;
  idx: number;
  bytes: number;
  sha256: Sha256;
}
