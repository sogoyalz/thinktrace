import { ApiError, networkError } from '../lib/api/errors.ts';
import { createQueryClient, shouldRetry } from './queryClient.ts';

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

it('reads the dashboard again after anything is saved', async () => {
  const client = createQueryClient();
  client.setQueryData(['dashboard', 'summary'], {});
  client.setQueryData(['problems'], {});
  await client
    .getMutationCache()
    .build(client, { mutationFn: () => Promise.resolve(1) })
    .execute(undefined);
  expect(client.getQueryState(['dashboard', 'summary'])?.isInvalidated).toBe(true);
  expect(client.getQueryState(['problems'])?.isInvalidated).toBe(false);
});
