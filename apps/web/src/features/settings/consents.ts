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

const AGREED_KEY = 'thinktrace.agreed-to-recording.';

/**
 * Whether this learner had agreed to recording when this browser last looked. It decides only how
 * the recorder is laid out until the answer is there, so that the page does not move under the
 * learner's pointer; it never starts a recording.
 */
export function hadAgreedToRecording(userId: string | undefined): boolean {
  try {
    return userId !== undefined && localStorage.getItem(AGREED_KEY + userId) !== null;
  } catch {
    return false; // Storage turned off for this site.
  }
}

export function noteAgreedToRecording(userId: string, agreed: boolean): void {
  try {
    if (agreed) localStorage.setItem(AGREED_KEY + userId, 'yes');
    else localStorage.removeItem(AGREED_KEY + userId);
  } catch {
    // The page may move once, when the answer is there.
  }
}
