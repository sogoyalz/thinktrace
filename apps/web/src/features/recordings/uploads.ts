/** The page's one uploader of recordings, and what it is doing. */
import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useSyncExternalStore } from 'react';
import { deviceRecordings } from '../../lib/recorder/store.ts';
import { RecordingUploader, type UploadSnapshot } from '../../lib/recorder/upload.ts';
import { useSession } from '../auth/session.ts';
import { recordingApi, showsRecordings } from './api.ts';

export const recordingUploads = new RecordingUploader({
  store: deviceRecordings,
  api: recordingApi,
});

export function useRecordingUploads(): UploadSnapshot {
  return useSyncExternalStore(recordingUploads.subscribe, recordingUploads.snapshot);
}

/** Sends the signed-in learner's recordings on every page (used once, by the layout). */
export function useSendRecordings(): void {
  const client = useQueryClient();
  const userId = useSession().user?.id ?? null;
  useEffect(() => {
    recordingUploads.setUser(userId);
  }, [userId]);
  useEffect(
    () =>
      recordingUploads.onDone(() => {
        void client.invalidateQueries({ predicate: ({ queryKey }) => showsRecordings(queryKey) });
      }),
    [client],
  );
}
