/** The interviewer's rules and lines for one simulator session. */
import { useQuery } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';

export type InterviewScript = components['schemas']['InterviewScript'];
export type KeyIdea = NonNullable<InterviewScript['key_idea']>;

export function useInterviewScript(sessionId: string) {
  return useQuery({
    queryKey: ['interview', sessionId],
    queryFn: () =>
      call(
        api.GET('/api/v1/sessions/{session_id}/interview', {
          params: { path: { session_id: sessionId } },
        }),
      ),
    // It belongs to the release the session started with, so it never changes.
    staleTime: Number.POSITIVE_INFINITY,
    refetchOnWindowFocus: false,
  });
}
