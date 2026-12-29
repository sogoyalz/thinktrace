import { defined } from '../../test/defined.ts';
import { interviewScript } from '../../test/interview.ts';
import type { Basis, Step, TimedStep } from './engine.ts';
import {
  CODING_QUIET_MS,
  type HeardWords,
  Interview,
  type InterviewRecorder,
  LISTEN_MS,
  type Listening,
  QUIET_MS,
} from './interview.ts';
import { PROMPTS, saysExplained } from './labels.ts';
import type { Speaker } from './speaker.ts';

const MINUTE = 60_000;

/** The recorder's clock and a list of what was written, in order. */
class FakeRecorder implements InterviewRecorder {
  now = 1000;
  readonly steps: TimedStep[] = [];
  readonly written: string[] = [];
  fail = false;
  time = () => this.now;
  #write(text: string): Promise<void> {
    if (this.fail) return Promise.reject(new Error('full'));
    this.written.push(text);
    return Promise.resolve();
  }
  recordStep(step: Step, basis: Basis) {
    this.steps.push({ ...step, t_ms: this.now, basis });
    return this.#write(`step ${step.signal}`);
  }
  revealHint(id: string, level: number) {
    return this.#write(`hint ${id} ${String(level)}`);
  }
  promptStarted(prompt: { prompt_id: string; clip_id: string | null; reason: string }) {
    return this.#write(
      `started ${prompt.prompt_id} ${prompt.clip_id === null ? 'text' : 'audio'} (${prompt.reason})`,
    );
  }
  promptEnded(prompt: { prompt_id: string; outcome: string }) {
    return this.#write(`ended ${prompt.prompt_id} ${prompt.outcome}`);
  }
  signals = () => this.steps.map((step) => step.signal);
}

class FakeSpeaker implements Speaker {
  readonly played: string[] = [];
  done: { ended: () => void; failed: () => void } | null = null;
  stops = 0;
  play(clipId: string, done: { ended: () => void; failed: () => void }) {
    this.played.push(clipId);
    this.done = done;
  }
  stop() {
    this.stops += 1;
    this.done = null;
  }
  setRate() {
    // Not used here.
  }
}

interface Options {
  readonly limitMs?: number | null;
  readonly steps?: TimedStep[];
  readonly code?: string;
  readonly notes?: string;
  readonly listen?: (to: Listening, stop: AbortSignal) => Promise<HeardWords>;
}

function setup(options: Options = {}) {
  const recorder = new FakeRecorder();
  const speaker = new FakeSpeaker();
  const onSaveError = vi.fn();
  const interview = new Interview({
    script: interviewScript((id) => id !== 'ivb-open-05'),
    recorder,
    speaker,
    steps: options.steps ?? [],
    code: options.code ?? 'pass',
    limitMs: options.limitMs ?? null,
    onSaveError,
    ...(options.notes === undefined ? {} : { notes: options.notes }),
    ...(options.listen === undefined ? {} : { listen: options.listen }),
  });
  const tell = (...signals: string[]) => {
    for (const signal of signals) interview.tell(signal);
  };
  const passTime = (ms: number, visible = true) => {
    for (let left = ms; left > 0; left -= 1000) {
      recorder.now += 1000;
      interview.tick(visible);
    }
  };
  return { interview, recorder, speaker, tell, passTime, onSaveError };
}

const CODE = 'def pair_sum(nums, target):\n    seen = {}\n';

describe('Interview', () => {
  it('shows the conversation and records each step before its lines', () => {
    const { interview, recorder, tell } = setup();
    expect(interview.getView()).toMatchObject({ stage: 'opening', startedAt: null });
    tell('start', 'proposes_brute');
    expect(interview.getView()).toMatchObject({ stage: 'optimization', startedAt: 1000 });
    expect(interview.getView().conversation.map((item) => item.text)).toEqual([
      'Line ivb-open-01.',
      'Line ivb-open-03.',
      'Line ivb-open-05.',
      'I described a simple, slower approach',
      'Line ivb-optimize-03.',
    ]);
    expect(recorder.written.slice(0, 3)).toEqual([
      'step start',
      'started ivb-open-01 text (start)',
      'ended ivb-open-01 shown',
    ]);
  });

  it('plays lines one after another, and only shows those without a recording', () => {
    const { interview, recorder, speaker, tell } = setup();
    interview.setAudible(true);
    tell('start');
    expect(interview.getView().speaking).toBe(true);
    defined(speaker.done).ended();
    defined(speaker.done).ended();
    expect(speaker.played).toEqual(['ivb-open-01', 'ivb-open-03']);
    expect(interview.getView().speaking).toBe(false);
    expect(recorder.written).toEqual([
      'step start',
      'started ivb-open-01 audio (start)',
      'ended ivb-open-01 played',
      'started ivb-open-03 audio (start)',
      'ended ivb-open-03 played',
      'started ivb-open-05 text (start)',
      'ended ivb-open-05 shown',
    ]);
  });

  it('stops when the learner goes on, and can say the last turn again', () => {
    const { interview, recorder, speaker, tell } = setup();
    interview.setAudible(true);
    tell('start', 'proposes_brute');
    expect(recorder.written).toContain('ended ivb-open-01 stopped');
    expect(recorder.written).toContain('ended ivb-open-03 shown');
    defined(speaker.done).ended();
    interview.hearAgain();
    expect(speaker.played).toEqual(['ivb-open-01', 'ivb-optimize-03', 'ivb-optimize-03']);
    expect(recorder.written.at(-1)).toBe('started ivb-optimize-03 audio (heard_again)');
    interview.setAudible(false);
    expect(recorder.written.at(-1)).toBe('ended ivb-optimize-03 stopped');
    expect(interview.getView().speaking).toBe(false);
  });

  it('carries on as text when a recording cannot be played', () => {
    const { interview, recorder, speaker, tell } = setup();
    interview.setAudible(true);
    tell('start');
    defined(speaker.done).failed();
    expect(interview.getView().audioFailed).toBe(true);
    expect(recorder.written).toContain('ended ivb-open-01 failed');
    expect(speaker.played).toEqual(['ivb-open-01', 'ivb-open-03']);
  });

  it('gives hints in order, records each, and shows the key idea last', () => {
    const { interview, recorder, tell } = setup();
    tell('start', 'proposes_brute', 'asks_for_hint', 'stuck', 'asks_for_hint');
    expect(interview.getView().keyIdeaShown).toBe(false);
    tell('stuck');
    expect(interview.getView().keyIdeaShown).toBe(true);
    expect(recorder.written.filter((text) => text.startsWith('hint'))).toEqual([
      'hint ivb-support-02 1',
      'hint hint-pair-sum-1 2',
      'hint hint-pair-sum-2 3',
      'hint sim-hint-direct 4',
    ]);
  });

  it('says so when a button has no answer left, and still records it', () => {
    const { interview, recorder, tell } = setup();
    tell('start', 'restates_problem');
    expect(interview.getView().unanswered).toBe(false);
    tell('restates_problem');
    expect(interview.getView().unanswered).toBe(true);
    expect(recorder.signals()).toEqual(['start', 'restates_problem', 'restates_problem']);
  });

  it('notices coding before an approach once, and coding after one', () => {
    const { interview, recorder, tell } = setup();
    interview.codeChanged(CODE);
    expect(recorder.signals()).toEqual([]);
    tell('start');
    interview.codeChanged(`${CODE} `);
    expect(recorder.signals()).toEqual(['start']);
    interview.codeChanged(CODE + CODE);
    interview.codeChanged(CODE + CODE + CODE);
    expect(recorder.signals()).toEqual(['start', 'rushes_to_code']);
    tell('proposes_optimal');
    interview.codeChanged(CODE + CODE + CODE + CODE);
    expect(recorder.signals().at(-1)).toBe('starts_coding');
    expect(interview.getView().stage).toBe('implementation');
  });

  it('counts many small edits as coding', () => {
    const { interview, recorder, tell } = setup();
    tell('start', 'proposes_optimal');
    for (let n = 0; n < 20; n += 1) interview.codeChanged(n % 2 === 0 ? 'x' : 'y');
    expect(recorder.signals().at(-1)).toBe('starts_coding');
  });

  it('responds to a failure, its fix, then a pass while testing', () => {
    const { interview, recorder, tell } = setup();
    tell('start', 'proposes_optimal', 'answers', 'code_done', 'answers');
    expect(interview.getView().stage).toBe('testing');
    interview.ran(false, 2);
    interview.ran(true, 3);
    interview.ran(true, 3);
    expect(recorder.signals().slice(-3)).toEqual(['test_fails', 'fixes_bug', 'tests_pass']);
  });

  it('asks why the code is right when the tests pass before it heard an approach', () => {
    const { interview, recorder, tell } = setup();
    tell('start');
    interview.ran(false, 1);
    expect(recorder.signals()).toEqual(['start']);
    interview.ran(true, 2);
    expect(recorder.signals()).toEqual(['start', 'tests_pass']);
    expect(recorder.steps.at(-1)?.say).toEqual(['ivb-reason-07']);
    expect(interview.getView().stage).toBe('implementation');
    interview.ran(true, 2);
    expect(recorder.steps.at(-1)?.say).toEqual(['ivb-test-01']);
    expect(interview.getView().stage).toBe('testing');
  });

  it('asks about repeated work when a run is too slow, and sees the faster version as a fix', () => {
    const { interview, recorder, tell } = setup();
    tell('start', 'proposes_optimal', 'answers', 'code_done', 'answers');
    interview.ran(false, 2, true);
    expect(recorder.steps.at(-1)?.say).toEqual(['ivb-optimize-02']);
    interview.ran(true, 3);
    expect(recorder.signals().slice(-2)).toEqual(['too_slow', 'fixes_bug']);
  });

  it('does not call a pass a fix when the code is the same', () => {
    const { interview, recorder, tell } = setup();
    tell('start', 'proposes_optimal', 'answers', 'code_done', 'answers');
    interview.ran(false, 2);
    interview.ran(true, 2);
    expect(recorder.signals().slice(-2)).toEqual(['test_fails', 'tests_pass']);
  });

  it('checks in on quiet spells twice at most, and never with a hint', () => {
    const { interview, recorder, tell, passTime } = setup();
    passTime(QUIET_MS * 2);
    expect(recorder.signals()).toEqual([]);
    tell('start');
    passTime(QUIET_MS * 5);
    expect(recorder.signals()).toEqual(['start', 'silent_long', 'silent_long']);
    expect(recorder.steps.every((step) => step.hint_level === 0)).toBe(true);
    expect(interview.getView().stage).toBe('understanding');
  });

  it('says nothing about the quiet while the page is hidden or the learner types', () => {
    const { interview, recorder, tell, passTime } = setup();
    tell('start');
    passTime(QUIET_MS * 2, false);
    passTime(QUIET_MS - 1000);
    interview.noteChanged('x');
    passTime(QUIET_MS - 1000);
    expect(recorder.signals()).toEqual(['start']);
  });

  it('asks about the code when it is written without a word', () => {
    const { interview, recorder, tell, passTime } = setup();
    tell('start', 'proposes_optimal', 'answers');
    for (let ms = 0; ms <= CODING_QUIET_MS; ms += 10_000) {
      interview.codeChanged(`x${String(ms)}`);
      passTime(10_000);
    }
    expect(recorder.signals().at(-1)).toBe('coding_silent');
  });

  it('moves to testing when time is short, and closes when it is up', () => {
    const { interview, recorder, tell, passTime } = setup({ limitMs: 40 * MINUTE });
    passTime(10 * MINUTE);
    tell('start', 'proposes_brute');
    passTime(35 * MINUTE - 1000);
    expect(recorder.signals()).not.toContain('time_low');
    passTime(1000);
    expect(interview.getView().stage).toBe('testing');
    passTime(5 * MINUTE);
    expect(interview.getView().stage).toBe('done');
    const count = recorder.steps.length;
    passTime(10 * MINUTE);
    interview.codeChanged(CODE + CODE);
    expect(recorder.steps).toHaveLength(count);
  });

  it('does not interrupt testing to say that time is short', () => {
    const { recorder, tell, passTime } = setup({ limitMs: 40 * MINUTE });
    tell('start', 'proposes_optimal', 'answers', 'code_done', 'answers');
    passTime(36 * MINUTE);
    expect(recorder.signals()).not.toContain('time_low');
  });

  it('carries on from the recorded steps without saying anything again', () => {
    const first = setup();
    first.tell('start', 'proposes_brute', 'asks_for_hint');
    const again = setup({ steps: first.recorder.steps });
    expect(again.interview.getView()).toMatchObject({
      stage: 'optimization',
      startedAt: 1000,
      conversation: first.interview.getView().conversation,
    });
    expect(again.recorder.written).toEqual([]);
    again.tell('asks_for_hint');
    expect(again.recorder.written).toContain('hint hint-pair-sum-1 2');
  });

  it('reports a step that could not be saved', async () => {
    const { recorder, tell, onSaveError } = setup();
    recorder.fail = true;
    tell('start');
    await vi.waitFor(() => {
      expect(onSaveError).toHaveBeenCalled();
    });
  });
});

describe('what stands behind a button', () => {
  const basis = (recorder: FakeRecorder) => recorder.steps.map((step) => step.basis);

  it('says when there is only the button, and carries on all the same', () => {
    const { interview, recorder, tell } = setup();
    tell('start', 'proposes_optimal', 'answers');
    expect(basis(recorder)).toEqual(['button', 'button', 'button']);
    const { stage, backedStages, conversation } = interview.getView();
    expect([stage, backedStages.size]).toEqual(['implementation', 0]);
    expect(
      conversation.filter((item) => item.who === 'learner').map((item) => item.onlyTold),
    ).toEqual([true, true]);
  });

  it('sees new notes since the stage began, and an answer only after its question', () => {
    const { interview, recorder, tell } = setup();
    tell('start');
    interview.noteChanged('Keep earlier values in a map.');
    tell('proposes_optimal', 'answers');
    interview.noteChanged('Keep earlier values in a map. Each lookup is O(1).');
    tell('states_complexity');
    expect(basis(recorder)).toEqual(['button', 'notes', 'button', 'notes']);
    // Nothing in the approach stage: its only step was an answer that nobody saw.
    expect(interview.getView().backedStages).toEqual(new Set(['understanding', 'implementation']));
  });

  it('counts a recording that ran for a few seconds, not one that has just begun', () => {
    const { interview, recorder, tell } = setup();
    tell('start');
    interview.recordingChanged(true);
    recorder.now += 1000;
    tell('restates_problem');
    recorder.now += 5000;
    interview.recordingChanged(false);
    tell('proposes_optimal');
    expect(basis(recorder)).toEqual(['button', 'button', 'recording']);
    // The recording ended before this stage began.
    recorder.now += 60_000;
    tell('states_complexity');
    expect(recorder.steps.at(-1)?.basis).toBe('button');
  });

  it('marks what the room saw, and thinking in silence is never held against anyone', () => {
    const { interview, recorder, tell, passTime } = setup();
    tell('start', 'proposes_optimal');
    passTime(3 * MINUTE);
    expect(recorder.steps.at(-1)).toMatchObject({
      signal: 'silent_long',
      basis: 'room',
      hint_level: 0,
    });
    expect(interview.getView().stage).toBe('approach');
    interview.codeChanged(CODE);
    expect(recorder.steps.at(-1)).toMatchObject({ signal: 'starts_coding', basis: 'room' });
    expect(interview.getView().backedStages).toEqual(new Set(['approach']));
  });

  it('keeps it after a reload', () => {
    const first = setup();
    first.tell('start');
    first.interview.noteChanged('Return the two positions.');
    first.tell('proposes_brute');
    const again = setup({ steps: first.recorder.steps });
    expect(again.interview.getView().backedStages).toEqual(new Set(['understanding']));
  });
});

describe('the question that may be left', () => {
  it('comes once in a stage, and only when there is nothing but the button', () => {
    const { interview, recorder, tell } = setup();
    const prompt = () => interview.getView().prompt;
    tell('start');
    expect(prompt()).toBeNull();
    tell('restates_problem');
    expect(prompt()).toBe('What comes in, and what must come out?');
    const written = recorder.written.length;
    interview.skipPrompt();
    expect(prompt()).toBeNull();
    // Leaving it is not recorded, and nothing asks again in this stage.
    expect(recorder.written).toHaveLength(written);
    tell('asks_clarification', 'states_assumption');
    expect(prompt()).toBeNull();
    // The room's own signals neither bring it nor take it away.
    tell('proposes_optimal', 'answers');
    expect(prompt()).toBe('What was the main point of your answer?');
    interview.codeChanged(CODE);
    expect(prompt()).not.toBeNull();
    tell('stuck');
    expect(prompt()).toBeNull();
  });

  it('goes when something is written, and does not come after notes or a recording', () => {
    const { interview, tell } = setup();
    tell('start', 'proposes_optimal');
    interview.noteChanged('ab');
    expect(interview.getView().prompt).not.toBeNull();
    interview.noteChanged('A map holds every earlier value.');
    expect(interview.getView().prompt).toBeNull();

    const spoken = setup();
    spoken.interview.recordingChanged(true);
    spoken.tell('start');
    spoken.recorder.now += 5000;
    spoken.tell('proposes_optimal');
    expect(spoken.recorder.steps.at(-1)?.basis).toBe('recording');
    expect(spoken.interview.getView().prompt).toBeNull();
  });

  it('does not come back after a reload', () => {
    const first = setup();
    first.tell('start', 'restates_problem');
    const again = setup({ steps: first.recorder.steps });
    expect(again.interview.getView().prompt).toBeNull();
    again.tell('states_assumption');
    expect(again.interview.getView().prompt).toBeNull();
  });

  it('changes nothing in the interview: the same buttons give the same steps', () => {
    const signals = ['start', 'proposes_optimal', 'answers', 'code_done', 'answers', 'answers'];
    const quiet = setup();
    const leaving = setup();
    quiet.tell(...signals);
    for (const signal of signals) {
      leaving.tell(signal);
      leaving.interview.skipPrompt();
    }
    expect(leaving.recorder.steps).toEqual(quiet.recorder.steps);
    // To the end on buttons alone: every stage is shown as the learner's word only.
    quiet.tell('finishes');
    const { stage, backedStages } = quiet.interview.getView();
    expect([stage, backedStages.size]).toEqual(['done', 0]);
  });
});

it('never praises an answer, whatever button is pressed', () => {
  const said = /\b(right|correct|great|good job|well done|perfect|excellent|exactly)\b/i;
  expect(Object.keys(PROMPTS).every(saysExplained)).toBe(true);
  expect(Object.values(PROMPTS).filter((text) => said.test(text))).toEqual([]);
});

it('reacts to words it hears from a recording, once, and only while the interview runs', () => {
  const { interview, recorder, tell } = setup();
  interview.heard('apologizes_for_pause');
  expect(recorder.signals()).toEqual([]);
  tell('start');
  interview.heard('apologizes_for_pause');
  interview.heard('apologizes_for_pause');
  expect(recorder.signals()).toEqual(['start', 'apologizes_for_pause']);
  expect(interview.getView().conversation.at(-1)?.who).toBe('interviewer');
});

describe('An interviewer who reads the notes', () => {
  const SLIP = 'I store each number first and then look for its partner.';
  const asking = (id: string, about: string | null = null, aboutIsNote = true): HeardWords => ({
    follow_up: { id, why: 'second_look', about },
    aboutIsNote,
    covered: [],
  });
  /** Answers that the test gives when it wants to, and what was asked. */
  function listener() {
    const asked: Listening[] = [];
    const answers: ((heard: HeardWords) => void)[] = [];
    const listen = (to: Listening) => {
      asked.push(to);
      return new Promise<HeardWords>((resolve) => {
        answers.push(resolve);
      });
    };
    const answer = async (heard: HeardWords) => {
      defined(answers.shift())(heard);
      await vi.advanceTimersByTimeAsync(0);
    };
    return { asked, listen, answer };
  }

  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('asks about a sentence in place of the usual line, and shows which one', async () => {
    const { asked, listen, answer } = listener();
    const { interview, recorder, tell } = setup({ listen, code: 'x = 1' });
    tell('start');
    interview.noteChanged(SLIP);
    tell('proposes_optimal');
    expect(interview.getView()).toMatchObject({ listening: true, stage: 'understanding' });
    expect(asked).toEqual([
      {
        stage: 'understanding',
        signal: 'proposes_optimal',
        notes: SLIP,
        code: 'x = 1',
        said: ['ivb-open-01', 'ivb-open-03', 'ivb-open-05'],
      },
    ]);
    await answer(asking('probe-a', SLIP));
    expect(interview.getView()).toMatchObject({
      listening: false,
      stage: 'approach',
      prompt: null,
    });
    expect(interview.getView().conversation.at(-1)).toMatchObject({ key: 'probe-a', about: SLIP });
    expect(recorder.steps.at(-1)).toMatchObject({
      say: ['probe-a'],
      basis: 'notes',
      follow_up: { id: 'probe-a', why: 'second_look', about: SLIP },
    });
  });

  it('waits for the answer to its question before the next stage', async () => {
    const { listen, answer } = listener();
    const { interview, tell } = setup({ listen, notes: SLIP });
    tell('start', 'proposes_optimal');
    await answer(asking('probe-a'));
    tell('answers');
    await answer(asking('probe-b'));
    expect(interview.getView().stage).toBe('approach');
    tell('answers');
    // Two are enough for one stage.
    await answer(asking('probe-c'));
    expect(interview.getView().stage).toBe('implementation');
  });

  it('goes on by the rules when no answer comes in time, or it fails', async () => {
    const { listen } = listener();
    const late = setup({ listen, notes: SLIP });
    late.tell('start', 'proposes_optimal');
    await vi.advanceTimersByTimeAsync(LISTEN_MS - 1);
    expect(late.interview.getView().listening).toBe(true);
    await vi.advanceTimersByTimeAsync(1);
    expect(late.interview.getView()).toMatchObject({ listening: false, stage: 'approach' });
    expect(late.recorder.steps.at(-1)?.say).toEqual(['ivb-reason-03']);

    const broken = setup({ listen: () => Promise.reject(new Error('offline')), notes: SLIP });
    broken.tell('start', 'proposes_optimal');
    await vi.advanceTimersByTimeAsync(0);
    expect(broken.recorder.steps.at(-1)?.say).toEqual(['ivb-reason-03']);
  });

  it('keeps what happens meanwhile in order, and takes a double press as one', async () => {
    const { listen, answer } = listener();
    const { interview, recorder, tell } = setup({ listen, notes: SLIP });
    tell('start', 'proposes_optimal', 'proposes_optimal');
    interview.codeChanged(`${CODE}${CODE}`);
    tell('asks_for_hint');
    expect(recorder.signals()).toEqual(['start']);
    await answer({});
    expect(recorder.signals()).toEqual(['start', 'proposes_optimal', 'asks_for_hint']);
  });

  it('does not ask for words when there are none', () => {
    const { asked, listen } = listener();
    const { interview, recorder, tell } = setup({ listen });
    tell('start', 'proposes_optimal', 'answers', 'code_done');
    interview.ran(false, 1);
    expect(asked).toEqual([]);
    expect(recorder.signals()).toEqual(['start', 'proposes_optimal', 'answers', 'code_done']);
  });

  it('looks for another way in once it has nothing left to say about failing tests', async () => {
    const { asked, listen, answer } = listener();
    const { interview, recorder, tell } = setup({ listen });
    tell('start', 'proposes_optimal', 'answers', 'answers');
    interview.ran(false, 1);
    interview.ran(false, 2);
    expect(asked).toEqual([]);
    interview.ran(false, 3);
    expect(asked.map(({ signal }) => signal)).toEqual(['test_fails']);
    await answer(asking('probe-failing'));
    expect(recorder.steps.at(-1)?.say).toEqual(['probe-failing']);
    // The fourth failure has nothing new, and nothing is recorded for it.
    const before = recorder.steps.length;
    interview.ran(false, 4);
    await answer({});
    expect(recorder.steps).toHaveLength(before);
  });

  it('never saves words from a recording with the question', async () => {
    const { listen, answer } = listener();
    const { interview, recorder, tell } = setup({ listen });
    tell('start');
    interview.recordingChanged(true);
    tell('proposes_optimal');
    await answer(asking('probe-a', SLIP, false));
    expect(interview.getView().conversation.at(-1)?.about).toBe(SLIP);
    expect(recorder.steps.at(-1)?.follow_up).toEqual({
      id: 'probe-a',
      why: 'second_look',
      about: null,
    });
  });

  it('says nothing more once the room is closed', async () => {
    const { listen, answer } = listener();
    const { interview, recorder, tell } = setup({ listen, notes: SLIP });
    tell('start', 'proposes_optimal');
    interview.stopListening();
    await answer(asking('probe-a'));
    expect(recorder.signals()).toEqual(['start']);
    expect(interview.getView().listening).toBe(false);
  });
});
