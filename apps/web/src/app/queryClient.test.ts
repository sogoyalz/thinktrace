import { ApiError, networkError } from '../lib/api/errors.ts';
import { shouldRetry } from './queryClient.ts';

const error = (retryable: boolean) =>
  new ApiError({
    kind: retryable ? 'unavailable' : 'not_found',
    status: retryable ? 503 : 404,
    code: 'x',
    message: 'x',
    retryable,
  });

describe('shouldRetry', () => {
  it('retries what might work next time, at most twice', () => {
    expect(shouldRetry(0, networkError(null))).toBe(true);
    expect(shouldRetry(1, error(true))).toBe(true);
    expect(shouldRetry(2, error(true))).toBe(false);
  });

  it('does not retry mistakes or unknown errors', () => {
    expect(shouldRetry(0, error(false))).toBe(false);
    expect(shouldRetry(0, new Error('bug'))).toBe(false);
  });
});
