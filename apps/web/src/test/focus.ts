import { waitFor } from '@testing-library/react';
import { expect } from 'vitest';

/**
 * The page moves the focus in an effect, which React runs after it has drawn. A test that has
 * just been told that something is drawn can be a moment early, so this waits for the focus
 * itself.
 */
export async function expectFocused(element: Element | null): Promise<void> {
  await waitFor(() => {
    expect(element).toHaveFocus();
  });
}
