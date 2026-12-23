/**
 * Continue with Google (the API's routers/google.py). The browser goes to Google and comes back
 * through the API, which either signs the learner in or leaves one step for /google.
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';
import { leaveTo } from '../../lib/leaveTo.ts';
import { switchUser } from './session.ts';

type GoogleSignup = components['schemas']['GoogleSignupIn'];

export function useStartGoogle() {
  return useMutation({
    mutationFn: async (next: string) => {
      const { url } = await call(api.POST('/api/v1/auth/google/start', { body: { next } }));
      leaveTo(url);
    },
  });
}

/** What is left to do for somebody who just came back from Google. */
export function useGooglePending(enabled: boolean) {
  return useQuery({
    queryKey: ['auth', 'google', 'pending'],
    queryFn: () => call(api.GET('/api/v1/auth/google/pending')),
    enabled,
    staleTime: Number.POSITIVE_INFINITY,
    gcTime: 0,
  });
}

export function useGoogleSignup() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (details: GoogleSignup) =>
      call(api.POST('/api/v1/auth/google/signup', { body: details })),
    onSuccess: (user) => {
      switchUser(client, user);
    },
  });
}

export function useGoogleLink() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (password: string) =>
      call(api.POST('/api/v1/auth/google/link', { body: { password } })),
    onSuccess: (user) => {
      switchUser(client, user);
    },
  });
}

const PROBLEMS: Readonly<Record<string, string>> = {
  cancelled: 'You stopped before Google was done. Try again, or sign in with your e-mail address.',
  expired: 'That took too long, or was started in another window. Continue with Google again.',
  busy: 'Too many tries. Wait a minute, then continue with Google again.',
  unverified:
    'Google has not confirmed that this e-mail address is yours. Confirm it with Google first, or create an account with a password.',
  closed: 'New accounts cannot be made at the moment, and none uses this Google account.',
  suspended: 'This account is suspended. Contact the site owner.',
};

/** What to say about /login?google=<reason>, or null when Google has nothing to do with it. */
export function googleProblem(reason: string | null): string | null {
  if (reason === null) return null;
  const known = Object.hasOwn(PROBLEMS, reason) ? PROBLEMS[reason] : undefined;
  return (
    known ??
    'Signing in with Google did not work. Try again in a moment, or sign in with your e-mail address.'
  );
}
