import { MutationCache, QueryCache, QueryClient } from '@tanstack/react-query';
import { DASHBOARD } from '../features/dashboard/key.ts';
import { SESSION_KEY, noticeSignedOut } from '../features/auth/session.ts';
import { isApiError } from '../lib/api/errors.ts';

const MAX_RETRIES = 2;

/** Retry only what might work a second time: network trouble, 5xx and rate limits. */
export function shouldRetry(failureCount: number, error: unknown): boolean {
  if (failureCount >= MAX_RETRIES) return false;
  if (!isApiError(error)) return false;
  return error.retryable;
}

export function createQueryClient(): QueryClient {
  const client: QueryClient = new QueryClient({
    queryCache: new QueryCache({
      // The sign-in ran out or was ended elsewhere. Only for a page that has nothing to show:
      // one that a learner is working on stays, with what they typed.
      onError: (error, query) => {
        if (!isApiError(error) || error.kind !== 'not_signed_in') return;
        if (query.state.data !== undefined || !client.getQueryData(SESSION_KEY)) return;
        void noticeSignedOut(client);
      },
    }),
    mutationCache: new MutationCache({
      // Almost anything a learner saves shows on the dashboard, so it is read again next time.
      onSuccess: () => client.invalidateQueries({ queryKey: [DASHBOARD], refetchType: 'none' }),
    }),
    defaultOptions: {
      queries: { retry: shouldRetry, staleTime: 30_000, refetchOnWindowFocus: false },
      mutations: { retry: false },
    },
  });
  return client;
}
