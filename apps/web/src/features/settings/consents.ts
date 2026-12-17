/** The consents in force for the signed-in learner (/me/consents), and giving or withdrawing one. */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';

export type Consent = components['schemas']['ConsentOut'];
export type ConsentChange = components['schemas']['ConsentIn'];

export const CONSENTS_KEY = ['me', 'consents'] as const;

export function useConsents() {
  return useQuery({
    queryKey: CONSENTS_KEY,
    queryFn: () => call(api.GET('/api/v1/me/consents')),
  });
}

export function useChangeConsent() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (change: ConsentChange) => call(api.POST('/api/v1/me/consents', { body: change })),
    onSuccess: (inForce) => {
      client.setQueryData(CONSENTS_KEY, inForce);
    },
  });
}
