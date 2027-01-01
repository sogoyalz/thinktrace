import { act, renderHook } from '@testing-library/react';
import { useSearchText } from './useSearchText.ts';

it('follows the search in the address, and leaves typing alone until that changes', () => {
  const { result, rerender } = renderHook(({ asked }) => useSearchText(asked), {
    initialProps: { asked: 'pair' },
  });
  expect(result.current[0]).toBe('pair');

  act(() => {
    result.current[1]('pair su');
  });
  rerender({ asked: 'pair' }); // Another filter changed, not the search.
  expect(result.current[0]).toBe('pair su');

  rerender({ asked: '' }); // Back.
  expect(result.current[0]).toBe('');
});
