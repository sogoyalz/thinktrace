/** The page's one uploader of recordings, and what it is doing. */
import { useSyncExternalStore } from 'react';
import { deviceRecordings } from '../../lib/recorder/store.ts';
import { RecordingUploader, type UploadSnapshot } from '../../lib/recorder/upload.ts';
import { recordingApi } from './api.ts';

export const recordingUploads = new RecordingUploader({
  store: deviceRecordings,
  api: recordingApi,
});

export function useRecordingUploads(): UploadSnapshot {
  return useSyncExternalStore(recordingUploads.subscribe, recordingUploads.snapshot);
}
