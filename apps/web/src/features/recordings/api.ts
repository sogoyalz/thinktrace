/** The learner's recordings: sending them, listing a session's, and deleting one. */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, call, patience } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';
import { API_BASE_URL } from '../../lib/config.ts';
import type { RecordingApi } from '../../lib/recorder/upload.ts';

export type Recording = components['schemas']['RecordingOut'];

const CHECK_AGAIN_MS = 2000;

export const recordingKeys = {
  all: ['recordings'] as const,
  session: (id: string) => ['recordings', 'session', id] as const,
  usage: ['recordings', 'usage'] as const,
};

export const recordingApi: RecordingApi = {
  start: (recording) =>
    call(api.POST('/api/v1/recordings', { body: recording, signal: patience() })),
  putChunk: (id, idx, data, sha256) =>
    call(
      api.PUT('/api/v1/recordings/{recording_id}/chunks/{idx}', {
        params: { path: { recording_id: id, idx }, header: { 'X-Chunk-SHA256': sha256 } },
        headers: { 'Content-Type': 'application/octet-stream' },
        // The schema can only call bytes a string.
        body: data as unknown as string,
        bodySerializer: (body) => body as unknown as ArrayBuffer,
        signal: patience(data.byteLength),
      }),
    ),
  finalize: (id, chunks) =>
    call(
      api.POST('/api/v1/recordings/{recording_id}/finalize', {
        params: { path: { recording_id: id } },
        body: { chunks },
        signal: patience(),
      }),
    ),
};

/** The address that plays a recording: it sends the player on to a link that soon expires. */
export function recordingUrl(id: string): string {
  return `${API_BASE_URL}/api/v1/recordings/${encodeURIComponent(id)}/audio`;
}

/** Not ready to play yet, but on its way. */
export function isOnItsWay(recording: Recording): boolean {
  return recording.status === 'uploading' || recording.status === 'processing';
}

export function useSessionRecordings(sessionId: string) {
  return useQuery({
    queryKey: recordingKeys.session(sessionId),
    queryFn: () =>
      call(
        api.GET('/api/v1/sessions/{session_id}/recordings', {
          params: { path: { session_id: sessionId } },
        }),
      ),
    // The server joins and checks a recording in a few seconds.
    refetchInterval: ({ state }) =>
      state.data?.some((recording) => recording.status === 'processing') ? CHECK_AGAIN_MS : false,
  });
}

/** One recording, asked for again until the server is done with it. */
export function useRecording(recording: Recording) {
  return useQuery({
    queryKey: [...recordingKeys.all, 'one', recording.id],
    queryFn: () =>
      call(
        api.GET('/api/v1/recordings/{recording_id}', {
          params: { path: { recording_id: recording.id } },
        }),
      ),
    initialData: recording,
    enabled: recording.status === 'processing',
    refetchInterval: ({ state }) => (state.data?.status === 'processing' ? CHECK_AGAIN_MS : false),
  });
}

export function useRecordingUsage() {
  return useQuery({
    queryKey: recordingKeys.usage,
    queryFn: () => call(api.GET('/api/v1/recordings/usage')),
  });
}

/** What shows or uses recordings: a session and its review, and earlier answers to a question or
 * drill. */
export function showsRecordings(queryKey: readonly unknown[]): boolean {
  return (
    queryKey[0] === recordingKeys.all[0] ||
    queryKey[0] === 'sessions' ||
    queryKey[0] === 'review' ||
    (queryKey[0] === 'questions' && queryKey[1] === 'attempts')
  );
}

export function useDeleteRecording() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      call(
        api.DELETE('/api/v1/recordings/{recording_id}', {
          params: { path: { recording_id: id } },
        }),
      ),
    onSuccess: () =>
      client.invalidateQueries({ predicate: ({ queryKey }) => showsRecordings(queryKey) }),
  });
}
