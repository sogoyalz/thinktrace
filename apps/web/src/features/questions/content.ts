/**
 * Reads a question's content. The API passes the content file's own fields through in `body`,
 * so everything here is checked before it is used.
 */
import type { Question } from './api.ts';

export type Body = Question['body'];

export function text(body: Body, name: string): string | null {
  const value = body[name];
  return typeof value === 'string' && value.trim() !== '' ? value : null;
}

export function texts(body: Body, name: string): readonly string[] {
  const value = body[name];
  return Array.isArray(value) ? value.filter((item) => typeof item === 'string') : [];
}

/** A list the learner checks their answer against. `id` is its name in the content. */
export interface Checklist {
  readonly id: string;
  readonly title: string;
  readonly points: readonly string[];
}

export interface PythonExampleContent {
  readonly code: string;
  readonly check: string;
}

export interface SqlExampleContent {
  readonly setup: string;
  readonly transaction: readonly string[];
  readonly query: string;
  readonly params: readonly unknown[];
  readonly rows: readonly (readonly unknown[])[] | null;
  readonly contains: string | null;
  readonly note: string | null;
}

export interface QuestionContent {
  /** More about the question, shown with it. */
  readonly intro: string | null;
  readonly assesses: string | null;
  readonly checklists: readonly Checklist[];
  readonly avoid: readonly string[];
  readonly mistakes: readonly string[];
  readonly followUps: readonly string[];
  readonly worthSaying: readonly string[];
  readonly walkthrough: string | null;
  readonly python: PythonExampleContent | null;
  readonly sql: SqlExampleContent | null;
}

const CHECKLISTS: Readonly<Record<string, readonly (readonly [string, string])[]>> = {
  question: [['key_points', 'Key points']],
  prompt: [['include', 'What a strong answer includes']],
  topic: [
    ['clarify', 'Questions to ask first'],
    ['components', 'The main parts'],
    ['trade_offs', 'Trade-offs to say out loud'],
  ],
};

function python(body: Body): PythonExampleContent | null {
  const code = text(body, 'example_code');
  return code === null ? null : { code, check: text(body, 'example_check') ?? '' };
}

function sql(body: Body): SqlExampleContent | null {
  const query = text(body, 'example_query');
  if (query === null) return null;
  const rows = body.example_expect_rows;
  const params = body.example_params;
  return {
    setup: text(body, 'example_sql') ?? '',
    transaction: texts(body, 'example_transaction'),
    query,
    params: Array.isArray(params) ? (params as unknown[]) : [],
    rows: Array.isArray(rows) ? rows.filter((row): row is unknown[] => Array.isArray(row)) : null,
    contains: text(body, 'example_expect_contains'),
    note: text(body, 'example_note'),
  };
}

export function readContent({ kind, body }: Pick<Question, 'kind' | 'body'>): QuestionContent {
  return {
    intro: text(body, 'intro'),
    assesses: text(body, 'assesses'),
    checklists: (CHECKLISTS[kind] ?? [])
      .map(([id, title]) => ({ id, title, points: texts(body, id) }))
      .filter((list) => list.points.length > 0),
    avoid: texts(body, 'avoid'),
    mistakes: texts(body, 'common_mistakes'),
    followUps: texts(body, 'follow_ups'),
    worthSaying: texts(body, 'links_to_practice'),
    // Only a design question has one. A question about the learner never shows an answer.
    walkthrough: kind === 'topic' ? text(body, 'walkthrough') : null,
    python: python(body),
    sql: sql(body),
  };
}

/** A value from an expected row, as SQL shows it. */
export function sqlValue(value: unknown): string {
  if (value === null) return 'NULL';
  return typeof value === 'string' ? value : JSON.stringify(value);
}

/** The points ticked, by list: positions from 0. */
export type Covered = Readonly<Record<string, readonly number[]>>;

/** As the API takes it. */
export function coveredInput(covered: Covered): Record<string, number[]> {
  return Object.fromEntries(Object.entries(covered).map(([id, points]) => [id, [...points]]));
}
