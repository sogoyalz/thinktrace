import { renderHook } from '@testing-library/react';
import { useFirstAnswers } from './useFirstAnswers.ts';

const asked = { isPending: true, fetchStatus: 'fetching', failureCount: 0 } as const;
const answered = { isPending: false, fetchStatus: 'idle', failureCount: 0 } as const;

it('waits for every first answer, and never again', () => {
  const { result, rerender } = renderHook(({ query }) => useFirstAnswers(answered, query), {
    initialProps: { query: asked as typeof asked | typeof answered },
  });
  expect(result.current.waiting).toBe(true);
  rerender({ query: answered });
  expect(result.current.waiting).toBe(false);
  // Asked once more, as after "Try again".
  rerender({ query: asked });
  expect(result.current.waiting).toBe(false);
});

it.each([
  ['that failed once', { ...asked, failureCount: 1 }],
  ['without a connection', { ...asked, fetchStatus: 'paused' as const }],
])('does not wait for an answer %s', (_name, query) => {
  expect(renderHook(() => useFirstAnswers(query)).result.current.waiting).toBe(false);
});
