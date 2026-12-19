/** Fixtures for the question pages. */
import type {
  Attempt,
  AttemptSaved,
  ItemProgress,
  ModuleDetail,
  ModuleSummary,
  Question,
  QuestionSummary,
} from '../features/questions/api.ts';

export const PROGRESS: ItemProgress = {
  status: 'practised',
  attempts_count: 2,
  best_rating: 2,
  last_attempt_at: '2026-12-10T10:00:00Z',
  next_review_at: '2099-12-21T00:00:00Z',
};

export const DUE: ItemProgress = { ...PROGRESS, next_review_at: '2026-01-01T00:00:00Z' };

export const QUESTION: Question = {
  id: 'db-index',
  module_id: 'databases',
  module_title: 'Databases',
  module_kind: 'knowledge',
  kind: 'question',
  position: 0,
  level: 'core',
  title: 'What does an index do?',
  problem_id: null,
  has_audio: true,
  progress: null,
  bookmarked: false,
  audio_group_id: null,
  structure: [],
  framing: null,
  question_clip: 'know-db-index-question',
  walkthrough_clip: null,
  body: {
    id: 'db-index',
    question: 'What does an index do?',
    key_points: ['Finds rows without a full scan', 'Costs writes and space'],
    common_mistakes: ['Indexing every column'],
    follow_ups: ['When is an index ignored?'],
  },
};

export const PYTHON_QUESTION: Question = {
  ...QUESTION,
  body: { ...QUESTION.body, example_code: 'total = 1 + 1\n', example_check: 'assert total == 2' },
};

export const SQL_QUESTION: Question = {
  ...QUESTION,
  body: {
    ...QUESTION.body,
    example_sql: 'CREATE TABLE t (a, b);',
    example_transaction: ['BEGIN', 'COMMIT'],
    example_query: 'SELECT a, b FROM t WHERE a = ?',
    example_params: ['x'],
    example_expect_rows: [['x', null]],
    example_note: 'NULL is not zero.',
  },
};

/** A question about the learner's own work, with a field the website must never show. */
export const RESUME_QUESTION: Question = {
  ...QUESTION,
  id: 'resume-hardest-bug',
  module_id: 'resume',
  module_title: 'Resume and projects',
  module_kind: 'resume',
  kind: 'prompt',
  level: null,
  title: 'Tell me about your hardest bug.',
  structure: ['goal: what the project was for', 'result: what happened'],
  question_clip: null,
  body: {
    id: 'resume-hardest-bug',
    prompt: 'Tell me about your hardest bug.',
    assesses: 'how you find a cause',
    include: ['what you saw first', 'how you proved the cause'],
    avoid: ['blaming a colleague'],
    example_answer: 'I once fixed a race in the payment service.',
    walkthrough: 'A model answer that must not be here.',
  },
};

export const TOPIC_QUESTION: Question = {
  ...QUESTION,
  id: 'sd-links',
  module_id: 'system-design',
  module_title: 'System design',
  module_kind: 'system_design',
  kind: 'topic',
  level: null,
  title: 'Design a link shortener',
  framing: 'Start with the requirements.',
  question_clip: null,
  walkthrough_clip: 'sd-links-walkthrough',
  body: {
    intro: 'Turn long links into short ones.',
    clarify: ['How many links a day?'],
    components: ['A key generator', 'A store'],
    trade_offs: ['Random keys or a counter'],
    links_to_practice: ['Hash maps'],
    walkthrough: 'I would first ask how many links we expect.',
  },
};

export function summaryOf(question: Question, changes: Partial<QuestionSummary> = {}) {
  return {
    id: question.id,
    module_id: question.module_id,
    kind: question.kind,
    position: question.position,
    level: question.level,
    title: question.title,
    problem_id: question.problem_id,
    has_audio: question.has_audio,
    progress: question.progress ?? null,
    bookmarked: question.bookmarked,
    ...changes,
  } satisfies QuestionSummary;
}

function module(id: string, kind: string, title: string, count: number): ModuleSummary {
  return { id, kind, title, about: null, item_count: count, position: 0 };
}

export const MODULES: readonly ModuleSummary[] = [
  module('problems', 'problems', 'Problems', 30),
  module('databases', 'knowledge', 'Databases', 50),
  module('resume', 'resume', 'Resume and projects', 40),
  module('behavioral', 'behavioral', 'Behavioural questions', 32),
  module('system-design', 'system_design', 'System design', 20),
];

export const MODULE = {
  ...module('databases', 'knowledge', 'Databases', 50),
  levels: [
    { level: 'intro', count: 20 },
    { level: 'core', count: 30 },
  ],
} as ModuleDetail;

export function attempt(changes: Partial<Attempt> = {}): Attempt {
  return {
    id: '0193b3a0-0000-7000-8000-000000000001',
    module_id: 'databases',
    item_id: 'db-index',
    answer_mode: 'typed',
    answer_text: 'It finds rows faster.',
    duration_ms: 60_000,
    response: null,
    auto_check: null,
    self_check: { covered: { key_points: [0] }, total: 2 },
    rating: 2,
    recording: null,
    created_at: '2026-12-10T10:00:00Z',
    ...changes,
  };
}

export const SAVED: AttemptSaved = {
  attempt: attempt(),
  progress: { ...PROGRESS, attempts_count: 1, next_review_at: '2026-12-19T00:00:00Z' },
};
