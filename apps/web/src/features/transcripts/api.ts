/** The text made from a learner's recordings: reading it, asking for it, and correcting it. */
import { type QueryClient, useMutation, useQueries, useQueryClient } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';

export type Transcript = components['schemas']['TranscriptOut'];
export type Segment = components['schemas']['SegmentOut'];

const CHECK_AGAIN_MS = 3000;

const transcriptKey = (recordingId: string) => ['transcripts', recordingId] as const;

/** The words that count: the learner's own correction, or else what was heard. */
export function wordsOf(segment: Segment): string {
  return segment.corrected_text ?? segment.text;
}

/** New words mean new feedback. */
function feedbackChanges(client: QueryClient) {
  return client.invalidateQueries({ queryKey: ['review'], type: 'all' });
}

interface SomeTranscripts {
  readonly found: readonly Transcript[];
  readonly isPending: boolean;
  readonly error: Error | null;
}

/** The transcripts of these recordings, asked for again while any is being made. */
export function useTranscripts(recordingIds: readonly string[]): SomeTranscripts {
  const client = useQueryClient();
  return useQueries({
    queries: recordingIds.map((id) => ({
      queryKey: transcriptKey(id),
      queryFn: async () => {
        const before = client.getQueryData<Transcript>(transcriptKey(id));
        const now = await call(
          api.GET('/api/v1/recordings/{recording_id}/transcript', {
            params: { path: { recording_id: id } },
          }),
        );
        if (before?.status === 'working' && now.status === 'ready') void feedbackChanges(client);
        return now;
      },
      refetchInterval: ({ state }: { state: { data: Transcript | undefined } }) =>
        state.data?.status === 'working' ? CHECK_AGAIN_MS : (false as const),
    })),
    combine: (results) => ({
      found: results.flatMap(({ data }) => (data === undefined ? [] : [data])),
      isPending: results.some((result) => result.isPending),
      error: results.find((result) => result.error !== null)?.error ?? null,
    }),
  });
}

export function useAskForTranscripts() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (recordingIds: readonly string[]) => {
      // One after another: when the day's minutes run out, the earlier ones still count.
      for (const id of recordingIds) {
        const asked = await call(
          api.POST('/api/v1/recordings/{recording_id}/transcribe', {
            params: { path: { recording_id: id } },
          }),
        );
        client.setQueryData(transcriptKey(id), asked);
      }
    },
  });
}

export function useCorrectSegment() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, text }: { readonly id: string; readonly text: string | null }) =>
      call(
        api.PATCH('/api/v1/transcript-segments/{segment_id}', {
          params: { path: { segment_id: id } },
          body: { corrected_text: text },
        }),
      ),
    onSuccess: (transcript) => {
      client.setQueryData(transcriptKey(transcript.recording_id), transcript);
      void feedbackChanges(client);
    },
  });
}
