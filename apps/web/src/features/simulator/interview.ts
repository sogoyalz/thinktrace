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
 * Every step is saved as a `simulator.step` event, and each line as interviewer.prompt.started
 * and .ended, so a reload carries on from the same place and a replay can show the interview.
 */
import { advance, type InterviewState, stateAfter, type Step, type TimedStep } from './engine.ts';
import type { InterviewScript } from './api.ts';
import { signalLabel } from './labels.ts';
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
const KEY_IDEA_LINE = 'sim-hint-direct';

export type PromptOutcome = 'played' | 'shown' | 'stopped' | 'failed';

/** The part of the session recorder an interview writes to. */
export interface InterviewRecorder {
  time(): number;
  recordStep(step: Step): Promise<void>;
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
}

export interface InterviewView {
  readonly stage: string;
  /** Session time when the interview started, in ms; null before that. */
  readonly startedAt: number | null;
  readonly conversation: readonly Remark[];
  readonly speaking: boolean;
  readonly keyIdeaShown: boolean;
  /** The learner's last button got no answer, because everything there has been said. */
  readonly unanswered: boolean;
  readonly audioFailed: boolean;
  /** The interviewer's last turn has a recording. */
  readonly lastHasAudio: boolean;
}

interface InterviewOptions {
  readonly script: InterviewScript;
  readonly recorder: InterviewRecorder;
  readonly speaker: Speaker;
  readonly steps: readonly TimedStep[];
  readonly code: string;
  readonly limitMs: number | null;
  readonly onSaveError?: () => void;
  readonly newId?: () => string;
}

interface Waiting {
  readonly id: string;
  readonly reason: string;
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
    this.#view = {
      stage: this.#state.stage,
      startedAt: steps[0]?.t_ms ?? null,
      conversation: steps.flatMap((step, index) => this.#remarks(step, index)),
      speaking: false,
      keyIdeaShown: this.#state.said.has(KEY_IDEA_LINE),
      unanswered: false,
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
  noteChanged(): void {
    this.#lastActivity = this.#options.recorder.time();
    this.#codingSince = null;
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
    if (!this.#running) return;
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

  /** Run one signal through the rules. Returns whether it changed or said anything. */
  #act(signal: string, fromRoom: boolean): boolean {
    const before = this.#state;
    const { state, step } = advance(before, signal, this.script.policy, this.script.problem);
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
    }
    this.#save(recorder.recordStep(step));
    const hint = step.say.at(-1);
    if (hint !== undefined && step.hint_level > before.hintLevel) {
      this.#save(recorder.revealHint(hint, step.hint_level));
    }
    this.#update({
      stage: state.stage,
      startedAt: this.#view.startedAt ?? now,
      conversation: [...this.#view.conversation, ...this.#remarks(step, this.#steps)],
      keyIdeaShown: state.said.has(KEY_IDEA_LINE),
      unanswered: !answered,
    });
    this.#steps += 1;
    if (step.say.length > 0) {
      this.#lastSay = step.say;
      this.#update({ lastHasAudio: step.say.some((id) => this.#lines.get(id)?.has_audio) });
      this.#say(step.say, signal);
    }
    return true;
  }

  #remarks(step: Step, index: number): Remark[] {
    const told = signalLabel(step.signal);
    return [
      ...(told === null
        ? []
        : [{ key: `${String(index)}-you`, who: 'learner' as const, text: told }]),
      ...step.say.map((id) => ({
        key: id,
        who: 'interviewer' as const,
        text: this.#text(id),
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
