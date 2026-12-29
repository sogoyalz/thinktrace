/** The second step for administrators (docs/SECURITY.md): a code from an app on their phone. */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';
import { SECOND_STEP_KEY } from './key.ts';

export type SecondStep = components['schemas']['SecondStepOut'];
export type AppSetUp = components['schemas']['SetUpOut'];

export function useSecondStep() {
  return useQuery({
    queryKey: SECOND_STEP_KEY,
    queryFn: () => call(api.GET('/api/v1/me/second-step')),
    staleTime: Number.POSITIVE_INFINITY, // Read again when the API says so (app/queryClient.ts).
  });
}

/** Read the state again. The pages wait for it before they show what the state allows. */
export function useReadAgain() {
  const client = useQueryClient();
  return () => client.invalidateQueries({ queryKey: SECOND_STEP_KEY });
}

export function useSetUpApp() {
  return useMutation({
    mutationFn: (password: string | null) =>
      call(api.POST('/api/v1/me/second-step/set-up', { body: { password } })),
    gcTime: 0, // The key is for the phone: it is not kept here.
  });
}

export function useTurnOn() {
  return useMutation({
    mutationFn: (code: string) =>
      call(api.POST('/api/v1/me/second-step/turn-on', { body: { code } })),
    gcTime: 0,
  });
}

export function useGiveCode() {
  return useMutation({
    mutationFn: (code: string) => call(api.POST('/api/v1/me/second-step/give', { body: { code } })),
  });
}

export function useNewRecoveryCodes() {
  return useMutation({
    mutationFn: (code: string) =>
      call(api.POST('/api/v1/me/second-step/recovery-codes', { body: { code } })),
    gcTime: 0,
  });
}

export function useTurnOff() {
  return useMutation({
    mutationFn: (code: string) =>
      call(api.POST('/api/v1/me/second-step/turn-off', { body: { code } })),
  });
}
