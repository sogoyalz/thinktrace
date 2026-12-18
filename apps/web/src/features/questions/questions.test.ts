import type { RunResult } from '../../lib/runner/types.ts';
import { formatDay } from '../../lib/format.ts';
import {
  DUE,
  PROGRESS,
  PYTHON_QUESTION,
  QUESTION,
  RESUME_QUESTION,
  SQL_QUESTION,
  TOPIC_QUESTION,
} from '../../test/questions.ts';
import { readContent, sqlValue } from './content.ts';
import { exampleOutcome, exampleRequest } from './example.ts';
import { progressLabel, ratingLabel } from './labels.ts';
import { placeInSet, questionPath } from './questionSet.ts';

describe('readContent', () => {
  it('gives each kind of question its own lists to check against', () => {
    const lists = (question: typeof QUESTION) =>
      readContent(question).checklists.map((list) => [list.id, list.points.length]);
    expect(lists(QUESTION)).toEqual([['key_points', 2]]);
    expect(lists(RESUME_QUESTION)).toEqual([['include', 2]]);
    expect(lists(TOPIC_QUESTION)).toEqual([
      ['clarify', 1],
      ['components', 2],
      ['trade_offs', 1],
    ]);
  });

  it('reads the SQL and Python examples', () => {
    expect(readContent(PYTHON_QUESTION).python).toEqual({
      code: 'total = 1 + 1\n',
      check: 'assert total == 2',
    });
    expect(readContent(SQL_QUESTION).sql).toMatchObject({ params: ['x'], rows: [['x', null]] });
    expect(readContent(QUESTION)).toMatchObject({ python: null, sql: null });
  });

  it('never takes an answer from a question about the learner', () => {
    expect(JSON.stringify(readContent(RESUME_QUESTION))).not.toMatch(/payment|model answer/);
  });

  it('ignores fields of the wrong type', () => {
    const content = readContent({
      kind: 'question',
      body: { key_points: ['one', 2, null], follow_ups: 'text', example_query: 7 },
    });
    expect(content).toMatchObject({ followUps: [], sql: null });
    expect(content.checklists[0]?.points).toEqual(['one']);
  });

  it('writes values as SQL shows them', () => {
    expect([null, 'x', 3, true].map(sqlValue)).toEqual(['NULL', 'x', '3', 'true']);
  });
});

describe('labels', () => {
  const now = Date.parse('2026-12-18T12:00:00Z');

  it('puts a due review before everything else', () => {
    expect(progressLabel(DUE, now).name).toBe('Due for review');
    expect(progressLabel({ ...DUE, status: 'confident' }, now).name).toBe('Due for review');
    expect(progressLabel(PROGRESS, now).name).toBe('Practised');
    expect(progressLabel({ ...PROGRESS, status: 'confident' }, now).name).toBe('Confident');
    expect(progressLabel({ ...PROGRESS, status: 'seen' }, now).name).toBe('Needs work');
  });

  it('names ratings', () => {
    expect(ratingLabel(0)).toBe('I could not answer it');
    expect(ratingLabel(9)).toBe('');
  });

  it('gives a review day where the learner is', () => {
    expect(formatDay('2026-12-20T18:30:00Z', 'Asia/Kolkata')).toBe('Monday 21 December');
    expect(formatDay('2026-12-20T18:30:00Z', 'UTC')).toBe('Sunday 20 December');
    expect(formatDay('2026-12-20T12:00:00Z', 'Not/AZone')).toMatch(/December$/);
  });
});

describe('question sets', () => {
  it('finds a question’s place in the set', () => {
    expect(questionPath('a')).toBe('/questions/item/a');
    expect(questionPath('a', ['a', 'b'])).toBe('/questions/item/a?set=a,b');
    expect(placeInSet('a', 'a,b')).toEqual({ ids: ['a', 'b'], number: 1, next: 'b' });
    expect(placeInSet('b', 'a,b')).toEqual({ ids: ['a', 'b'], number: 2, next: null });
  });

  it('ignores a set that is missing, broken or about other questions', () => {
    expect(placeInSet('a', null)).toBeNull();
    expect(placeInSet('a', 'b,c')).toBeNull();
    expect(placeInSet('a', 'a,,a,../admin,b')).toEqual({ ids: ['a', 'b'], number: 1, next: 'b' });
  });
});

describe('Python examples', () => {
  const result: RunResult = {
    status: 'pass',
    passed: 1,
    total: 1,
    cases: [],
    stdout: '',
    error: null,
    output_truncated: false,
    elapsed_ms: 1,
    runner_version: '1',
  };

  it('makes the check a function, keeping its own indentation', () => {
    const request = exampleRequest({ code: 'x = 1\n', check: 'for i in [x]:\n    assert i\n' });
    expect(request.code).toBe(
      'x = 1\n\n\ndef _check_example():\n    for i in [x]:\n        assert i\n    return True\n',
    );
    expect(request.cases).toEqual([{ case_id: 'example', input: {}, expected: true }]);
  });

  it('says what happened', () => {
    const failed = (message: string): RunResult => ({
      ...result,
      status: 'error',
      error: { type: 'RuntimeError', message, line: null, traceback: '' },
    });
    expect(exampleOutcome({ ...result, stdout: 'hi\n' })).toEqual({ kind: 'pass', output: 'hi' });
    expect(exampleOutcome(failed("can't start new thread"))).toEqual({
      kind: 'cannot-run',
      needs: 'starts threads',
    });
    expect(exampleOutcome(failed('Cannot stack switch because'))).toMatchObject({
      needs: 'runs an event loop',
    });
    expect(exampleOutcome(failed("module 'os' has no attribute 'link'"))).toMatchObject({
      needs: 'makes links between files',
    });
    expect(exampleOutcome(failed('boom'))).toMatchObject({ message: 'RuntimeError: boom' });
    expect(exampleOutcome({ ...result, status: 'timeout' })).toMatchObject({ kind: 'fail' });
    expect(exampleOutcome({ ...result, status: 'fail' })).toMatchObject({
      message: 'The check at the end did not pass.',
    });
  });
});
