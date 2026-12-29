/**
 * One question to think about after a session, about the learner's own words where there are any.
 * The rules cannot judge reasoning: wrong statements use the same words as right ones
 * (docs/FEEDBACK_REPORT.md). So this asks for the check that nobody made, and says nothing
 * about whether the words were right.
 */
import type { Finding } from './api.ts';

type Evidence = Finding['evidence'][number];

export interface Question {
  readonly text: string;
  /** What it is about, in the order it happened. Empty when there is nothing to show. */
  readonly about: readonly Evidence[];
  /** It asks for an input, so one that breaks well-known wrong ideas helps to answer it. */
  readonly wantsInput: boolean;
}

/** What the question may use besides the findings. */
interface Session {
  readonly problemId: string;
  /** When a test run last failed, in session time, also if a later one passed. */
  readonly failedAtMs: number | null;
}

/** The parts in order: where a wrong idea does most harm comes first. */
const ABOUT_WORDS: readonly (readonly [criterion: string, question: string])[] = [
  ['correctness', 'Is this true for every input? Try to find one where it is not.'],
  ['approach', 'Take the smallest example. Does each step do what you say here?'],
  [
    'complexity',
    'Count how often the innermost step of your code runs for 10 items, then for 20. Does that grow the way you say here?',
  ],
  ['assumptions', 'Where does the problem say this? If it does not, what would you ask?'],
  ['testing', 'What should your code give here? Work it out by hand before you run it.'],
  ['communication', 'Would someone who cannot see your screen know why you did this?'],
];

/**
 * For a reason in which the rules found nothing missing. It is still tested, because they praise
 * wrong ones too, but in words that do not tell a learner who is right that they are not.
 */
const TEST_IT = 'Which input would test this hardest? Say what your code should give, then try it.';

const FAILED_RUN =
  'Follow the first test that did not pass through your code by hand. Where does it first do something you did not expect?';

const ANY = 'Which input would be most likely to break your solution, and what should it give?';

/**
 * A question of its own for one mistake that Pair Sum is known for: a value paired with itself.
 * It is asked only when a run failed and the learner wrote or said something about using an
 * index twice. Whether that is why the run failed is not known, so it is not said.
 */
const PAIR_SUM = 'pair-sum';
const INDEX_REUSE =
  /\b(?:same|twice|distinct|different|reus\w+|earlier)\b.*\b(?:index|indices|position|positions|element)\b|\b(?:index|indices|position|positions|element)\b.*\b(?:same|twice|distinct|different|reus\w+|earlier)\b/i;
const WHICH_INDICES =
  'If your code keeps a map: which indices were already in it when you looked up the first value?';

function aboutIndices(usable: readonly Finding[], failedAtMs: number): Question | null {
  const words = usable
    .flatMap(({ evidence }) => evidence)
    .find(({ quote }) => quote !== null && INDEX_REUSE.test(quote));
  if (words === undefined) return null;
  const run: Evidence = {
    kind: 'run',
    t_ms: failedAtMs,
    quote: null,
    revision: null,
    run_id: null,
    concept: null,
    source_id: null,
  };
  return {
    text: WHICH_INDICES,
    about: [words, run].sort((a, b) => a.t_ms - b.t_ms),
    wantsInput: false,
  };
}

export function oneQuestion(
  findings: readonly Finding[],
  { problemId, failedAtMs }: Session,
): Question {
  // What the learner called wrong is not used against them.
  const usable = findings.filter(({ dispute_status: status }) =>
    ['none', 'rejected'].includes(status),
  );
  // "I check each value once, so it is O(n)" reads as a reason to the rules. It is about the cost.
  const costs = new Set(
    usable
      .filter(({ criterion_id: criterion }) => criterion === 'complexity')
      .flatMap(({ evidence }) => evidence.map(({ quote }) => quote)),
  );
  const quoted = (level: (finding: Finding) => boolean): Question | null => {
    for (const [criterion, text] of ABOUT_WORDS) {
      const finding = usable.find((one) => one.criterion_id === criterion && level(one));
      const isCost = criterion === 'complexity';
      const quotes =
        finding?.evidence.filter(({ quote }) => quote !== null && (isCost || !costs.has(quote))) ??
        [];
      // The first cost is often that of a plan that was dropped; the last is that of the code. What
      // does not go together is named by its first quote.
      const about = quotes.at(isCost && finding?.level !== 'conflict' ? -1 : 0);
      if (about !== undefined) {
        const isReason = criterion === 'correctness';
        const asked = isReason && finding?.level === 'found' ? TEST_IT : text;
        return { text: asked, about: [about], wantsInput: isReason };
      }
    }
    return null;
  };
  const indices =
    problemId === PAIR_SUM && failedAtMs !== null ? aboutIndices(usable, failedAtMs) : null;
  if (indices !== null) return indices;
  const failed = usable
    .find((one) => one.criterion_id === 'correctness' && one.level === 'conflict')
    ?.evidence.find(({ kind }) => kind === 'run');
  if (failed !== undefined) return { text: FAILED_RUN, about: [failed], wantsInput: false };
  return (
    quoted(({ level }) => level === 'conflict') ??
    // What could not be checked or is not complete comes before what was found.
    quoted(({ level }) => level === 'unchecked' || level === 'partly') ??
    quoted(({ level }) => level === 'found') ?? { text: ANY, about: [], wantsInput: true }
  );
}
