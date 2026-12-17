/**
 * Who is signed in. /auth/me is asked once per page load and kept until sign-in, sign-out or
 * a 401 from any request changes it.
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, call, forgetCsrfToken } from '../../lib/api/client.ts';
import { isApiError } from '../../lib/api/errors.ts';
import type { components } from '../../lib/api/schema.ts';

export type User = components['schemas']['UserOut'];

export const SESSION_KEY = ['auth', 'me'] as const;

/** The signed-in user, or null when nobody is signed in. Other failures are thrown. */
export async function fetchSessionUser(): Promise<User | null> {
  try {
    return await call(api.GET('/api/v1/auth/me'));
  } catch (error) {
    if (isApiError(error) && error.kind === 'not_signed_in') return null;
    throw error;
  }
}

export function useSession() {
  const query = useQuery({
    queryKey: SESSION_KEY,
    queryFn: fetchSessionUser,
    staleTime: Number.POSITIVE_INFINITY,
  });
  return {
    user: query.data ?? null,
    status: query.status,
    error: query.error,
    retry: () => void query.refetch(),
  };
}

export function useSignOut() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => call(api.POST('/api/v1/auth/logout')),
    onSettled: () => {
      forgetCsrfToken();
      client.removeQueries({ predicate: (query) => query.queryKey[0] !== SESSION_KEY[0] });
      client.setQueryData(SESSION_KEY, null);
    },
  });
}
