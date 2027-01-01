/**
 * Who is signed in, and the actions that change it. /auth/me is asked once per page load and
 * kept until sign-in or sign-out changes it, or until a page cannot be read because the sign-in is
 * over (app/queryClient.ts). Signing in or out drops every other cached answer, so nothing from
 * one account shows for the next.
 */
import { type QueryClient, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, call, forgetCsrfToken } from '../../lib/api/client.ts';
import { isApiError } from '../../lib/api/errors.ts';
import type { components } from '../../lib/api/schema.ts';

export type User = components['schemas']['UserOut'];
export type RegisterDetails = components['schemas']['RegisterIn'];
export type SignInDetails = components['schemas']['LoginIn'];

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

/** Replace whoever was signed in (or nobody) and forget everything cached for them. */
export function switchUser(client: QueryClient, user: User | null): void {
  client.removeQueries({ predicate: (query) => query.queryKey[0] !== SESSION_KEY[0] });
  client.setQueryData(SESSION_KEY, user);
}

/**
 * After a 401: ask whether the sign-in is really over, and if so let the pages know, which lead to
 * sign in and back. True when it is over.
 */
export async function noticeSignedOut(client: QueryClient): Promise<boolean> {
  try {
    const user = await client.query({
      queryKey: ['auth', 'still-signed-in'], // Its own key: if this fails, the page stays.
      queryFn: fetchSessionUser,
      staleTime: 0,
    });
    if (user !== null) return false;
  } catch {
    return false;
  }
  forgetCsrfToken();
  switchUser(client, null);
  return true;
}

/**
 * Ends the sign-in. features/account/useLeave.tsx also looks after what is in this browser. Only the
 * server can take the sign-in cookie back, so when it was not reached the learner is still signed
 * in, and the pages go on saying so.
 */
export function useSignOut() {
  const client = useQueryClient();
  const over = () => {
    forgetCsrfToken();
    switchUser(client, null);
  };
  return useMutation({
    mutationFn: async ({ everywhere }: { everywhere: boolean }) => {
      if (everywhere) {
        await call(api.POST('/api/v1/me/sessions/sign-out', { body: { keep_this_one: false } }));
      } else await call(api.POST('/api/v1/auth/logout'));
    },
    onSuccess: over,
    onError: (error) => {
      if (isApiError(error) && error.kind === 'not_signed_in') over();
    },
  });
}

export function useSignIn() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (details: SignInDetails) => call(api.POST('/api/v1/auth/login', { body: details })),
    onSuccess: (user) => {
      switchUser(client, user);
    },
  });
}

export function useRegister() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (details: RegisterDetails) =>
      call(api.POST('/api/v1/auth/register', { body: details })),
    onSuccess: (user) => {
      switchUser(client, user);
    },
  });
}

/** Ask for a new link to confirm the signed-in learner's e-mail address. */
export function useRequestVerification() {
  return useMutation({
    mutationFn: () => call(api.POST('/api/v1/auth/request-verification')),
  });
}

export function useRequestReset() {
  return useMutation({
    mutationFn: (email: string) =>
      call(api.POST('/api/v1/auth/request-reset', { body: { email } })),
  });
}

/** Set a new password from an e-mailed link. The API signs the account out everywhere. */
export function useResetPassword() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (details: { token: string; password: string }) =>
      call(api.POST('/api/v1/auth/reset-password', { body: details })),
    onSuccess: () => {
      forgetCsrfToken();
      switchUser(client, null);
    },
  });
}

/** Confirm an address with the token from an e-mailed link. Asked once per token. */
export function useVerifyEmail(token: string | null) {
  const client = useQueryClient();
  return useQuery({
    queryKey: ['auth', 'verify-email', token],
    queryFn: async () => {
      const result = await call(
        api.POST('/api/v1/auth/verify-email', { body: { token: token ?? '' } }),
      );
      await client.invalidateQueries({ queryKey: SESSION_KEY });
      return result;
    },
    enabled: token !== null,
    retry: false,
    staleTime: Number.POSITIVE_INFINITY,
    gcTime: Number.POSITIVE_INFINITY,
    refetchOnMount: false,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
}

/** Move the account to a new address with the token from an e-mailed link. Asked once per token. */
export function useConfirmEmailChange(token: string | null) {
  const client = useQueryClient();
  return useQuery({
    queryKey: ['auth', 'confirm-email-change', token],
    queryFn: async () => {
      const result = await call(
        api.POST('/api/v1/auth/confirm-email-change', { body: { token: token ?? '' } }),
      );
      await client.invalidateQueries({ queryKey: SESSION_KEY });
      return result;
    },
    enabled: token !== null,
    retry: false,
    staleTime: Number.POSITIVE_INFINITY,
    gcTime: Number.POSITIVE_INFINITY,
    refetchOnMount: false,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
}

/** The token in an e-mailed link ("#token=…"). Links put it after # so it never reaches a server log. */
export function tokenFromHash(hash: string): string | null {
  const token = new URLSearchParams(hash.replace(/^#/, '')).get('token');
  return token !== null && /^[A-Za-z0-9_-]{1,128}$/.test(token) ? token : null;
}
