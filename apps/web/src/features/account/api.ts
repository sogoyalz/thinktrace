/** The signed-in learner's data and sign-ins: /me/export(s), /me/sessions and DELETE /me. */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import { isApiError } from '../../lib/api/errors.ts';
import type { components } from '../../lib/api/schema.ts';
import { API_BASE_URL } from '../../lib/config.ts';
import { SESSION_KEY } from '../auth/session.ts';

export type DataExport = components['schemas']['ExportOut'];
export type SignIn = components['schemas']['SignInOut'];

const EXPORTS_KEY = ['me', 'exports'] as const;
const SIGN_INS_KEY = ['me', 'sessions'] as const;
const CHECK_AGAIN_MS = 2_000;

export function isBeingMade(item: DataExport | undefined): boolean {
  return item?.status === 'queued' || item?.status === 'running';
}

export function useExports() {
  return useQuery({
    queryKey: EXPORTS_KEY,
    queryFn: () => call(api.GET('/api/v1/me/exports')),
    refetchInterval: ({ state }) => (state.data?.some(isBeingMade) ? CHECK_AGAIN_MS : false),
  });
}

export function useStartExport() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (includeAudio: boolean) =>
      call(api.POST('/api/v1/me/export', { body: { include_audio: includeAudio } })),
    onSuccess: () => client.invalidateQueries({ queryKey: EXPORTS_KEY }),
  });
}

/** The address of the file: it sends the browser on to a link that soon expires. */
export function exportUrl(id: string): string {
  return `${API_BASE_URL}/api/v1/me/exports/${encodeURIComponent(id)}/download`;
}

export function useSignIns() {
  return useQuery({
    queryKey: SIGN_INS_KEY,
    queryFn: () => call(api.GET('/api/v1/me/sessions')),
  });
}

export function useEndSignIn() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      call(
        api.DELETE('/api/v1/me/sessions/{session_id}', { params: { path: { session_id: id } } }),
      ),
    // Also after a failure: it may have ended already.
    onSettled: () => client.invalidateQueries({ queryKey: SIGN_INS_KEY }),
  });
}

/** Sign out in every other place, and stay signed in here. */
export function useEndOtherSignIns() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () =>
      call(api.POST('/api/v1/me/sessions/sign-out', { body: { keep_this_one: true } })),
    onSettled: () => client.invalidateQueries({ queryKey: SIGN_INS_KEY }),
  });
}

export function useChangeName() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (displayName: string) =>
      call(api.PATCH('/api/v1/me/profile', { body: { display_name: displayName } })),
    onSuccess: (user) => {
      client.setQueryData(SESSION_KEY, user);
    },
  });
}

/** Ask for a link to a new address. The address changes when the link is opened. */
export function useRequestEmailChange() {
  return useMutation({
    mutationFn: (details: { email: string; password?: string }) =>
      call(api.POST('/api/v1/me/email', { body: details })),
  });
}

/** An account without a password asks for a fresh sign-in with Google instead (SignInAgain.tsx). */
export function asksToSignInAgain(error: unknown): boolean {
  return isApiError(error) && error.code === 'sign_in_again';
}

export function useDeleteAccount() {
  return useMutation({
    mutationFn: (details: { password?: string }) =>
      call(api.DELETE('/api/v1/me', { body: details })),
  });
}
