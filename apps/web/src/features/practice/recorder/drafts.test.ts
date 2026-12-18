import { browserDrafts, parseDraft } from './drafts.ts';

describe('drafts', () => {
  it('reads back what was written, and nothing after it is cleared', () => {
    const draft = {
      t_ms: 1200,
      code: { source: 'print(1)', base: 3 },
      notes: { notes: { text: 'plan', base: '' } },
    };
    browserDrafts.write('session-a', draft);
    expect(browserDrafts.read('session-a')).toEqual(draft);
    expect(browserDrafts.read('session-b')).toBeNull();
    browserDrafts.clear('session-a');
    expect(browserDrafts.read('session-a')).toBeNull();
  });

  it('ignores stored text that is not a draft, and keeps only the valid parts', () => {
    expect(parseDraft(null)).toBeNull();
    expect(parseDraft('not json')).toBeNull();
    expect(parseDraft('[1, 2]')).toBeNull();
    expect(parseDraft('{"code": {"source": 1, "base": 2}}')).toBeNull();
    expect(parseDraft('{"t_ms": -5}')).toBeNull();
    expect(
      parseDraft(
        JSON.stringify({
          code: { source: 'x', base: 'one' },
          notes: { good: { text: 'kept', base: '' }, bad: { text: 7, base: '' } },
        }),
      ),
    ).toEqual({ notes: { good: { text: 'kept', base: '' } } });
  });

  it('keeps working when storage refuses to save', () => {
    const setItem = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new DOMException('Full', 'QuotaExceededError');
    });
    expect(() => {
      browserDrafts.write('session-c', { t_ms: 1 });
    }).not.toThrow();
    expect(browserDrafts.read('session-c')).toBeNull();
    setItem.mockRestore();
  });
});
