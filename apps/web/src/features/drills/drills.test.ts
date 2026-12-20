import { CHALLENGE, CLAIM, EXERCISE } from '../../test/drills.ts';
import { readDrill } from './content.ts';
import { readDraft, writeDraft } from './draft.ts';
import { drillPath, drillRef } from './drillPath.ts';
import { readEntry } from './findings.ts';
import { argumentNames, challengeRequest, pythonCall, pythonValue, treeNode } from './python.ts';

describe('writing values as Python does', () => {
  it.each([
    [null, 'None'],
    [[true, false], '[True, False]'],
    ['ab', "'ab'"],
    ["it's", '"it\'s"'],
    [{ val: 1, left: null }, "{'val': 1, 'left': None}"],
    [-1.5, '-1.5'],
  ])('%j', (value, expected) => {
    expect(pythonValue(value)).toBe(expected);
  });

  it('writes a call', () => {
    expect(pythonCall('f', [[1, 2], 'a'])).toBe("f([1, 2], 'a')");
  });
});

describe('running a challenge', () => {
  it('names the arguments as the code does', () => {
    expect(argumentNames('def f(nums: list[int], k=2):\n  pass', 'f')).toEqual(['nums', 'k']);
    expect(argumentNames('def g():\n  pass', 'g')).toEqual([]);
  });

  it('turns a written tree into nodes', () => {
    expect(treeNode([1, [2, null, null], null])).toEqual({
      value: 1,
      left: { value: 2, left: null, right: null },
      right: null,
    });
    expect(treeNode(null)).toBeNull();
  });

  it('sends every case, with the learner’s code', () => {
    const content = readDrill(CHALLENGE);
    if (content.kind !== 'debugging') throw new Error('not a challenge');
    expect(challengeRequest(content, 'mine', 'valid-pair')).toEqual({
      code: 'mine',
      function_name: 'pair_sum',
      check_mode: 'valid-pair',
      cases: [
        { case_id: '0', input: { nums: [2, 7], target: 9 }, expected: [0, 1] },
        { case_id: '1', input: { nums: [3, 2, 4], target: 6 }, expected: [1, 2] },
      ],
    });
    const trees = { ...content, trees: true, buggyCode: 'def pair_sum(root):' };
    const [first] = challengeRequest(
      { ...trees, cases: [{ args: [[1, null, null]], expected: 1 }] },
      '',
      'exact',
    ).cases;
    expect(first?.input).toEqual({ root: { value: 1, left: null, right: null } });
    const cycle = { ...content, buggyCode: 'def has_cycle(head):', functionName: 'has_cycle' };
    const [looped] = challengeRequest(
      { ...cycle, cases: [{ args: [[1, 2], 0], expected: true }] },
      '',
      'linked-cycle',
    ).cases;
    expect(looped?.input).toEqual({ values: [1, 2], pos: 0 });
  });
});

describe('addresses', () => {
  it('never shows a consistency drill’s id, which gives the answer away', () => {
    expect(drillRef('consistency', CLAIM)).toBe('1');
    expect(drillRef('exercises', EXERCISE)).toBe('ex-1');
    expect(drillPath('consistency', '1', ['1', '4'])).toBe('/drills/consistency/1?set=1,4');
  });
});

describe('a code review finding', () => {
  const entry = { kind: 'complexity', line: '', comment: ' Slow ' };
  it('needs words, and a line that exists if one is given', () => {
    expect(readEntry(entry, 3)).toEqual({
      finding: { kind: 'complexity', line: null, comment: 'Slow' },
    });
    expect(readEntry({ ...entry, line: '3' }, 3)).toHaveProperty('finding.line', 3);
    for (const line of ['0', '4', '1.5', 'two']) {
      expect(readEntry({ ...entry, line }, 3)).toHaveProperty('errors.line');
    }
    expect(readEntry({ ...entry, comment: ' ' }, 3)).toHaveProperty('errors.comment');
  });
});

describe('drafts', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('keeps a draft for each learner, and nothing once it is empty', () => {
    const draft = { text: 'a', choice: 'consistent', findings: [], code: null };
    expect(writeDraft('me', CLAIM, draft)).toBe(true);
    expect(readDraft('me', CLAIM)).toEqual(draft);
    expect(readDraft('you', CLAIM).text).toBe('');
    writeDraft('me', CLAIM, { text: '', choice: null, findings: [], code: null });
    expect(localStorage).toHaveLength(0);
  });

  it('ignores a draft it cannot read', () => {
    writeDraft('me', CLAIM, { text: 'a', choice: null, findings: [], code: null });
    const [key = ''] = Object.keys(localStorage);
    localStorage.setItem(key, '{not json');
    expect(readDraft('me', CLAIM).text).toBe('');
    localStorage.setItem(key, '{"text":1,"findings":[{"kind":2}],"code":[]}');
    expect(readDraft('me', CLAIM)).toEqual({ text: '', choice: null, findings: [], code: null });
  });
});
