import { QueryClient } from '@tanstack/react-query';
import { isApiError } from '../lib/api/errors.ts';

const MAX_RETRIES = 2;

/** Retry only what might work a second time: network trouble, 5xx and rate limits. */
export function shouldRetry(failureCount: number, error: unknown): boolean {
  if (failureCount >= MAX_RETRIES) return false;
  if (!isApiError(error)) return false;
  return error.retryable;
}

export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: shouldRetry, staleTime: 30_000, refetchOnWindowFocus: false },
      mutations: { retry: false },
    },
  });
}
