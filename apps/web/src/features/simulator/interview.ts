/**
 * One mock interview: it takes what the learner does, runs it through the rules (engine.ts),
 * says the interviewer's lines and records it all in the session.
 *
 * What the learner does reaches it in two ways:
 * - buttons: "I described an efficient approach", "I am stuck";
 * - the room: starting to type code, test results, the clock, and long quiet spells.
 *
 * Signals from the room are dropped when the rules have no answer to them, so they never fill
 * the record. Some signals in the policy need the learner's words (naming an algorithm without
 * a reason, stating a wrong cost, apologising for a pause): those come from the text of a
 * recording, if there is any (useHeardWords.ts), and each at most once. Quiet spells only ever get a check-in, never a hint, and are not counted.
 *
 * A button is only the learner's word for it, so the interviewer never says that something was
 * good or right because of one. Each step also keeps what stood behind it: new notes, a
 * recording, or nothing but the button. Nothing is held back or counted against anyone for it.
 * With nothing but the button, one short question is offered beside the interview, once in each
 * stage. It is not one of the interviewer's lines, changes nothing in the rules, is not
 * recorded, and may be left.
 *
 * After some signals the learner's words are read first (options.listen, api.ts): that may give a
 * question about them, which then takes the place of the rule's line. Until the answer comes, or
 * for LISTEN_MS at most, other signals wait in line. Without an answer the rules go on alone, so
 * an interview needs no connection.
 *
 * Every step is saved as a `simulator.step` event, and each line as interviewer.prompt.started
 * and .ended, so a reload carries on from the same place and a replay can show the interview.
 */
import {
  advance,
  type Basis,
  findRule,
  type Heard,
  type InterviewState,
  stateAfter,
  type Step,
  type TimedStep,
} from './engine.ts';
import type { InterviewScript } from './api.ts';
import { PROMPTS, saysExplained, signalLabel } from './labels.ts';
import type { Speaker } from './speaker.ts';

const MINUTE = 60_000;
/** No typing, notes, runs or buttons for this long: the interviewer checks in. */
export const QUIET_MS = 2 * MINUTE;
/** Writing code for this long with nothing explained: the interviewer asks about it. */
export const CODING_QUIET_MS = 2 * MINUTE;
export const TIME_LOW_MS = 5 * MINUTE;
/** This many edits, or this many characters at once, count as having started to code. */
const CODING_EDITS = 20;
const CODING_CHARS = 20;
/** Stages that come before testing: only there does "a few minutes left" change anything. */
const BEFORE_TESTING = new Set(['understanding', 'approach', 'optimization', 'implementation']);
/** Fewer new characters than this in the notes explain nothing, not even "O(n)". */
const NOTE_CHARS = 4;
/** A recording shorter than this has no answer in it. */
const RECORDED_MS = 3000;
/** The interviewer never keeps a learner waiting longer than this for a question. */
export const LISTEN_MS = 1500;
const KEY_IDEA_LINE = 'sim-hint-direct';

export type PromptOutcome = 'played' | 'shown' | 'stopped' | 'failed';

/** The part of the session recorder an interview writes to. */
export interface InterviewRecorder {
  time(): number;
  recordStep(step: Step, basis: Basis): Promise<void>;
  revealHint(hintId: string, level: number): Promise<void>;
  promptStarted(prompt: {
    playback_id: string;
    prompt_id: string;
    text: string;
    clip_id: string | null;
    reason: string;
  }): Promise<void>;
  promptEnded(prompt: {
    playback_id: string;
    prompt_id: string;
    outcome: PromptOutcome;
  }): Promise<void>;
}

export interface Remark {
  readonly key: string;
  readonly who: 'interviewer' | 'learner';
  readonly text: string;
  /** The learner said they explained something, and there is no trace of it. */
  readonly onlyTold?: boolean;
  /** The learner's own sentence that this question is about. */
  readonly about?: string | null;
}

export interface InterviewView {
  readonly stage: string;
  /** Session time when the interview started, in ms; null before that. */
  readonly startedAt: number | null;
  readonly conversation: readonly Remark[];
  /** Stages with something behind them: notes, a recording, code or a test run. */
  readonly backedStages: ReadonlySet<string>;
  readonly speaking: boolean;
  /** The interviewer is reading what the learner wrote or said. */
  readonly listening: boolean;
  readonly keyIdeaShown: boolean;
  /** The learner's last button got no answer, because everything there has been said. */
  readonly unanswered: boolean;
  /** A question to write a line about, or null. It may be left. */
  readonly prompt: string | null;
  readonly audioFailed: boolean;
  /** The interviewer's last turn has a recording. */
  readonly lastHasAudio: boolean;
}

/** What there is to go on for a question about the learner's words. */
export interface Listening {
  readonly stage: string;
  readonly signal: string;
  readonly notes: string;
  readonly code: string;
  /** The lines that were said, and those that need not be. */
  readonly said: readonly string[];
}

export interface HeardWords extends Heard {
  /** The sentence the question is about is in the notes, and not only in a recording. */
  readonly aboutIsNote?: boolean;
}

interface InterviewOptions {
  readonly script: InterviewScript;
  readonly recorder: InterviewRecorder;
  readonly speaker: Speaker;
  readonly steps: readonly TimedStep[];
  readonly code: string;
  readonly notes?: string;
  readonly limitMs: number | null;
  readonly onSaveError?: () => void;
  readonly newId?: () => string;
  /** Reads the learner's words. Without it, or when it fails, the rules decide alone. */
  readonly listen?: (to: Listening, stop: AbortSignal) => Promise<HeardWords>;
}

interface Waiting {
  readonly id: string;
  readonly reason: string;
}

/** Room signals that show work, not the clock or a quiet spell. */
const WORK = new Set([
  'rushes_to_code',
  'starts_coding',
  'test_fails',
  'too_slow',
  'fixes_bug',
  'tests_pass',
  'names_without_reason',
  'complexity_wrong',
]);

function isBacked(basis: Basis | null | undefined, signal: string): boolean {
  if (basis === 'room') return WORK.has(signal);
  return (basis === 'notes' || basis === 'recording') && saysExplained(signal);
}

/** The learner says they explained something, and there is only their word for it. */
function onlyTold(basis: Basis | null | undefined, signal: string): boolean {
  return basis === 'button' && saysExplained(signal);
}

function promptedStages(start: string, steps: readonly TimedStep[]): Set<string> {
  const prompted = new Set<string>();
  let stage = start;
  for (const step of steps) {
    if (onlyTold(step.basis, step.signal)) prompted.add(stage);
    stage = step.stage;
  }
  return prompted;
}

function backedStages(start: string, steps: readonly TimedStep[]): ReadonlySet<string> {
  const backed = new Set<string>();
  let stage = start;
  for (const step of steps) {
    if (isBacked(step.basis, step.signal)) backed.add(stage);
    stage = step.stage;
  }
  return backed;
}

/** The step as it is saved. Words from a recording stay out of it: the learner can delete a
 * recording and its text, and must not find them here afterwards. */
function storable(step: Step, heard: HeardWords): Step {
  if (step.follow_up == null || heard.aboutIsNote === true) return step;
  return { ...step, follow_up: { ...step.follow_up, about: null } };
}

export class Interview {
  readonly script: InterviewScript;
  readonly limitMs: number | null;
  readonly #options: InterviewOptions;
  readonly #lines: ReadonlyMap<string, InterviewScript['lines'][number]>;
  readonly #listeners = new Set<() => void>();
  readonly #signals: Set<string>;
  #state: InterviewState;
  #view: InterviewView;
  #lastSay: readonly string[];
  #steps: number;

  #audible = false;
  #queue: Waiting[] = [];
  #current: { line: Waiting; playbackId: string } | null = null;

  #lastActivity: number;
  #code: string;
  #stageCode: string;
  #edits = 0;
  #codingSeen: boolean;
  #codingSince: number | null = null;
  #failing: { revision: number | null } | null;

  #notes: string;
  /** The notes and the time when this stage began, and when the interviewer last spoke. */
  #stageBegan: { notes: string; at: number };
  #lastTurn: { notes: string; at: number };
  #recordingSince: number | null = null;
  /** Stages in which a question was offered already, also before a reload. */
  readonly #prompted: Set<string>;
  readonly #recorded: { from: number; to: number }[] = [];
  /** Something was recorded, also before a reload. */
  #spoke: boolean;
  #listeningTo: { signal: string; fromRoom: boolean; stop: AbortController } | null = null;
  /** Signals that came while the interviewer was reading. */
  #inLine: { signal: string; fromRoom: boolean }[] = [];

  constructor(options: InterviewOptions) {
    const { script, steps } = options;
    this.#options = options;
    this.script = script;
    this.limitMs = options.limitMs;
    this.#lines = new Map(script.lines.map((line) => [line.id, line]));
    this.#state = stateAfter(script.policy, steps);
    this.#signals = new Set(steps.map((step) => step.signal));
    this.#lastSay = steps.findLast((step) => step.say.length > 0)?.say ?? [];
    this.#lastActivity = options.recorder.time();
    this.#code = options.code;
    this.#stageCode = options.code;
    this.#codingSeen = this.#state.stage === 'understanding' && this.#signals.has('rushes_to_code');
    const tested = steps.findLast((step) =>
      ['test_fails', 'too_slow', 'fixes_bug', 'tests_pass'].includes(step.signal),
    );
    this.#failing =
      tested?.signal === 'test_fails' || tested?.signal === 'too_slow' ? { revision: null } : null;
    this.#notes = options.notes ?? '';
    this.#stageBegan = { notes: this.#notes, at: this.#lastActivity };
    this.#lastTurn = this.#stageBegan;
    this.#prompted = promptedStages(script.policy.start_stage, steps);
    this.#spoke = steps.some((step) => step.basis === 'recording');
    this.#view = {
      backedStages: backedStages(script.policy.start_stage, steps),
      stage: this.#state.stage,
      startedAt: steps[0]?.t_ms ?? null,
      conversation: steps.flatMap((step, index) => this.#remarks(step, index)),
      speaking: false,
      listening: false,
      keyIdeaShown: this.#state.said.has(KEY_IDEA_LINE),
      unanswered: false,
      prompt: null,
      audioFailed: false,
      lastHasAudio: this.#lastSay.some((id) => this.#lines.get(id)?.has_audio),
    };
    this.#steps = steps.length;
  }

  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => {
      this.#listeners.delete(listener);
    };
  };

  readonly getView = (): InterviewView => this.#view;

  /** Session time left, in ms, or null without a clock. */
  #timeLeft(now: number): number | null {
    const { startedAt } = this.#view;
    if (this.limitMs === null || startedAt === null) return null;
    return this.limitMs - (now - startedAt);
  }

  get #running(): boolean {
    return this.#view.startedAt !== null && this.#state.stage !== 'done';
  }

  /** The learner pressed a button. */
  tell(signal: string): void {
    this.#act(signal, false);
  }

  /** The editor's text changed. */
  codeChanged(source: string): void {
    const now = this.#options.recorder.time();
    this.#lastActivity = now;
    this.#code = source;
    if (!this.#running) return;
    this.#edits += 1;
    this.#codingSince ??= now;
    if (this.#codingSeen) return;
    const changed = Math.abs(source.length - this.#stageCode.length);
    if (this.#edits < CODING_EDITS && changed < CODING_CHARS) return;
    this.#codingSeen = true;
    this.#act(this.#state.stage === 'understanding' ? 'rushes_to_code' : 'starts_coding', true);
  }

  /** The learner explained something in the notes. */
  noteChanged(text: string): void {
    this.#notes = text;
    this.#lastActivity = this.#options.recorder.time();
    this.#codingSince = null;
    if (this.#view.prompt !== null && this.#behind('answers') === 'notes') this.skipPrompt();
  }

  /** The learner leaves the question, or has written something. */
  skipPrompt(): void {
    this.#update({ prompt: null });
  }

  /** The microphone started or stopped. Whether anything was said is not known here. */
  recordingChanged(on: boolean): void {
    const now = this.#options.recorder.time();
    this.#spoke ||= on;
    if (on) this.#recordingSince ??= now;
    else if (this.#recordingSince !== null) {
      this.#recorded.push({ from: this.#recordingSince, to: now });
      this.#recordingSince = null;
    }
  }

  /** What there is behind a button: what was written or recorded since the stage began or, for
   * an answer, since the question. */
  #behind(signal: string): Basis {
    const { notes, at } = signal === 'answers' ? this.#lastTurn : this.#stageBegan;
    const now = this.#options.recorder.time();
    const written = this.#notes.replaceAll(/\s/g, '').length - notes.replaceAll(/\s/g, '').length;
    if (written >= NOTE_CHARS) return 'notes';
    const spells = [...this.#recorded];
    if (this.#recordingSince !== null) spells.push({ from: this.#recordingSince, to: now });
    const recorded = spells.reduce(
      (sum, { from, to }) => sum + Math.max(0, to - Math.max(from, at)),
      0,
    );
    return recorded >= RECORDED_MS ? 'recording' : 'button';
  }

  /** The text of a recording holds something the interviewer may react to. */
  heard(signal: string): void {
    if (this.#running && !this.#signals.has(signal)) this.#act(signal, true);
  }

  /**
   * The code ran against the examples or every test. `tooSlow` is a run that passed some tests
   * before it ran out of time.
   */
  ran(passed: boolean, revision: number, tooSlow = false): void {
    this.#lastActivity = this.#options.recorder.time();
    if (!this.#running) return;
    if (!passed) {
      this.#failing = { revision };
      this.#act(tooSlow ? 'too_slow' : 'test_fails', true);
      return;
    }
    const fixed = this.#failing !== null && this.#failing.revision !== revision;
    this.#failing = null;
    if (!(fixed && this.#act('fixes_bug', true))) this.#act('tests_pass', true);
  }

  /** Called about once a second. While the page is hidden, nothing is said about the quiet. */
  tick(visible: boolean): void {
    if (!this.#running || this.#listeningTo !== null) return;
    const now = this.#options.recorder.time();
    const left = this.#timeLeft(now);
    if (left !== null && left <= 0) {
      this.#act('time_up', true);
      return;
    }
    if (
      left !== null &&
      left <= TIME_LOW_MS &&
      !this.#signals.has('time_low') &&
      BEFORE_TESTING.has(this.#state.stage)
    ) {
      this.#act('time_low', true);
      return;
    }
    if (!visible || this.#current !== null) {
      this.#lastActivity = now;
      return;
    }
    if (this.#codingSince !== null && now - this.#codingSince >= CODING_QUIET_MS) {
      this.#codingSince = null;
      if (this.#act('coding_silent', true)) return;
    }
    if (now - this.#lastActivity >= QUIET_MS) {
      this.#lastActivity = now;
      this.#act('silent_long', true);
    }
  }

  /** Whether lines may be heard. Turning it off stops the one being played. */
  setAudible(audible: boolean): void {
    this.#audible = audible;
    if (!audible) this.stopSpeaking();
  }

  setRate(rate: number): void {
    this.#options.speaker.setRate(rate);
  }

  hearAgain(): void {
    this.#say(this.#lastSay, 'heard_again');
  }

  /** Stop the line being played; the rest of the turn stays on the page as text. */
  stopSpeaking(): void {
    if (this.#current !== null) {
      this.#options.speaker.stop();
      this.#end('stopped');
    }
    for (const line of this.#queue.splice(0)) this.#show(line);
    this.#update({ speaking: false });
  }

  /** Take a signal, at once or after reading the learner's words. Returns whether the rules have an
   * answer to it. */
  #act(signal: string, fromRoom: boolean): boolean {
    const now = this.#listeningTo;
    if (now !== null) {
      if (fromRoom && !this.#hasAnswer(signal)) return false;
      const last = this.#inLine.at(-1) ?? now;
      // The same button twice in a moment is one press.
      if (last.signal !== signal) this.#inLine.push({ signal, fromRoom });
      return true;
    }
    if (this.#worthReading(signal, fromRoom)) {
      void this.#read(signal, fromRoom);
      return true;
    }
    return this.#take(signal, fromRoom, fromRoom ? 'room' : this.#behind(signal), {});
  }

  #hasAnswer(signal: string): boolean {
    const { policy, problem } = this.script;
    const { step } = advance(this.#state, signal, policy, problem);
    return step.say.length > 0 || step.stage !== this.#state.stage;
  }

  /** There are words to read, or the rules have run out of lines for what happens in the room. */
  #worthReading(signal: string, fromRoom: boolean): boolean {
    const { policy } = this.script;
    if (this.#options.listen === undefined || !policy.probes?.signals.includes(signal))
      return false;
    if (fromRoom && findRule(policy, this.#state.stage, signal) === null) return false;
    return this.#spoke || this.#notes.trim() !== '' || (fromRoom && !this.#hasAnswer(signal));
  }

  async #read(signal: string, fromRoom: boolean): Promise<void> {
    const stop = new AbortController();
    const basis = fromRoom ? 'room' : this.#behind(signal);
    const reading = { signal, fromRoom, stop };
    this.#listeningTo = reading;
    this.stopSpeaking();
    this.#update({ listening: true, unanswered: false });
    const late = setTimeout(() => {
      stop.abort();
    }, LISTEN_MS);
    const heard = await this.#listen(signal, stop.signal);
    clearTimeout(late);
    // The room was closed meanwhile.
    if (this.#listeningTo !== reading) return;
    this.#listeningTo = null;
    this.#update({ listening: false });
    this.#take(signal, fromRoom, basis, heard);
    const waiting = this.#inLine.splice(0);
    for (const next of waiting) this.#act(next.signal, next.fromRoom);
  }

  /** What was heard, or nothing when it takes too long or goes wrong. */
  async #listen(signal: string, stop: AbortSignal): Promise<HeardWords> {
    const nothing = new Promise<HeardWords>((resolve) => {
      stop.addEventListener('abort', () => {
        resolve({});
      });
    });
    const { listen } = this.#options;
    if (listen === undefined) return {};
    const { stage, said } = this.#state;
    const to = { stage, signal, notes: this.#notes, code: this.#code, said: [...said] };
    try {
      return await Promise.race([listen(to, stop), nothing]);
    } catch {
      return {};
    }
  }

  /** The room closes: nothing waits for an answer any more. */
  stopListening(): void {
    const waiting = this.#listeningTo;
    this.#listeningTo = null;
    this.#inLine = [];
    waiting?.stop.abort();
    if (waiting !== null) this.#update({ listening: false });
  }

  /** Run one signal through the rules. Returns whether it changed or said anything. */
  #take(signal: string, fromRoom: boolean, basis: Basis, heard: HeardWords): boolean {
    const before = this.#state;
    const { policy, problem } = this.script;
    const { state, step } = advance(before, signal, policy, problem, heard);
    const answered = step.say.length > 0 || step.stage !== before.stage;
    if (fromRoom && !answered) return false;
    const { recorder } = this.#options;
    const now = recorder.time();
    this.#state = state;
    this.#signals.add(signal);
    this.#lastActivity = now;
    if (!fromRoom) this.#codingSince = null;
    if (step.stage !== before.stage) {
      this.#stageCode = this.#code;
      this.#edits = 0;
      this.#codingSeen = false;
      this.#codingSince = null;
      this.#stageBegan = { notes: this.#notes, at: now };
    }
    if (step.say.length > 0) this.#lastTurn = { notes: this.#notes, at: now };
    this.#save(recorder.recordStep(storable(step, heard), basis));
    const hint = step.say.at(-1);
    if (hint !== undefined && step.hint_level > before.hintLevel) {
      this.#save(recorder.revealHint(hint, step.hint_level));
    }
    this.#update({
      stage: state.stage,
      startedAt: this.#view.startedAt ?? now,
      conversation: [...this.#view.conversation, ...this.#remarks({ ...step, basis }, this.#steps)],
      backedStages: isBacked(basis, signal)
        ? new Set([...this.#view.backedStages, before.stage])
        : this.#view.backedStages,
      keyIdeaShown: state.said.has(KEY_IDEA_LINE),
      unanswered: !answered,
      ...(fromRoom
        ? {}
        : { prompt: step.follow_up == null ? this.#promptFor(before.stage, signal, basis) : null }),
    });
    this.#steps += 1;
    if (step.say.length > 0) {
      this.#lastSay = step.say;
      this.#update({ lastHasAudio: step.say.some((id) => this.#lines.get(id)?.has_audio) });
      this.#say(step.say, signal);
    }
    return true;
  }

  #promptFor(stage: string, signal: string, basis: Basis): string | null {
    if (!onlyTold(basis, signal) || this.#prompted.has(stage)) return null;
    this.#prompted.add(stage);
    return PROMPTS[signal] ?? null;
  }

  #remarks(step: Step & { readonly basis?: Basis | null }, index: number): Remark[] {
    const told = signalLabel(step.signal);
    return [
      ...(told === null
        ? []
        : [
            {
              key: `${String(index)}-you`,
              who: 'learner' as const,
              text: told,
              onlyTold: onlyTold(step.basis, step.signal),
            },
          ]),
      ...step.say.map((id) => ({
        key: id,
        who: 'interviewer' as const,
        text: this.#text(id),
        about: step.follow_up?.id === id ? (step.follow_up.about ?? null) : null,
      })),
    ];
  }

  #text(id: string): string {
    return this.#lines.get(id)?.text ?? 'This line is missing. Carry on with your answer.';
  }

  /** Say lines in order: those with a recording are played, the others are only shown. */
  #say(ids: readonly string[], reason: string): void {
    this.stopSpeaking();
    this.#queue = ids.map((id) => ({ id, reason }));
    this.#update({ audioFailed: false });
    this.#next();
  }

  #next(): void {
    for (let line = this.#queue.shift(); line !== undefined; line = this.#queue.shift()) {
      if (!this.#audible || !this.#lines.get(line.id)?.has_audio) {
        this.#show(line);
        continue;
      }
      this.#current = { line, playbackId: this.#start(line, line.id) };
      this.#update({ speaking: true });
      this.#options.speaker.play(line.id, {
        ended: () => {
          this.#end('played');
          this.#next();
        },
        failed: () => {
          this.#end('failed');
          this.#update({ audioFailed: true });
          this.#next();
        },
      });
      return;
    }
    this.#lastActivity = this.#options.recorder.time();
    this.#update({ speaking: false });
  }

  #start(line: Waiting, clipId: string | null): string {
    const playbackId = (this.#options.newId ?? (() => crypto.randomUUID()))();
    this.#save(
      this.#options.recorder.promptStarted({
        playback_id: playbackId,
        prompt_id: line.id,
        text: this.#text(line.id),
        clip_id: clipId,
        reason: line.reason,
      }),
    );
    return playbackId;
  }

  #show(line: Waiting): void {
    const playbackId = this.#start(line, null);
    this.#save(
      this.#options.recorder.promptEnded({
        playback_id: playbackId,
        prompt_id: line.id,
        outcome: 'shown',
      }),
    );
  }

  #end(outcome: PromptOutcome): void {
    if (this.#current === null) return;
    const { line, playbackId } = this.#current;
    this.#current = null;
    this.#save(
      this.#options.recorder.promptEnded({
        playback_id: playbackId,
        prompt_id: line.id,
        outcome,
      }),
    );
  }

  #save(write: Promise<void>): void {
    write.catch(() => this.#options.onSaveError?.());
  }

  #update(changes: Partial<InterviewView>): void {
    this.#view = { ...this.#view, ...changes };
    for (const listener of this.#listeners) listener();
  }
}
