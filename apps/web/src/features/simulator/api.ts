/** The interviewer's rules and lines for one simulator session, and what they hear in its words. */
import { useQuery } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';
import type { HeardWords, Listening } from './interview.ts';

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

/** As the API takes them: more than this is far more than anyone says in an interview. */
const MAX_CODE = 60_000;
const MAX_NOTES = 20_000;

/** Ask the API whether the learner's words call for a question. */
export async function listenTo(
  sessionId: string,
  to: Listening,
  stop: AbortSignal,
): Promise<HeardWords> {
  const { follow_up: found, covered } = await call(
    api.POST('/api/v1/sessions/{session_id}/interview/listen', {
      params: { path: { session_id: sessionId } },
      body: {
        stage: to.stage,
        signal: to.signal,
        notes: to.notes.slice(0, MAX_NOTES),
        code: to.code.length > MAX_CODE ? null : to.code,
        said: [...to.said],
      },
      signal: stop,
    }),
  );
  if (found === null) return { covered };
  const { id, why, about, about_is_note: aboutIsNote } = found;
  return { follow_up: { id, why, about }, aboutIsNote, covered };
}
