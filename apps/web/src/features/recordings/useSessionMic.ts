/** The practice room's microphone: one recording per press of Start, noted on the timeline. */
import { useCallback, useEffect, useState } from 'react';
import type { StopReason } from '../../lib/recorder/capture.ts';
import type { RecordingMime } from '../../lib/recorder/formats.ts';
import type { SessionRecorder } from '../practice/recorder/recorder.ts';
import { RecorderControl, type RecordingPlan } from './recorderControl.ts';
import { recordingUploads } from './uploads.ts';

export interface SessionMicState {
  readonly control: RecorderControl;
  /** Stop because the session is ending, and wait until it is all on this device. */
  readonly end: () => Promise<void>;
  /** How many recordings were made in this session. */
  readonly made: number;
  readonly nextPlan: () => RecordingPlan;
}

export function useSessionMic(
  recorder: SessionRecorder,
  sessionId: string,
  userId: string,
): SessionMicState {
  const [control] = useState(() => new RecorderControl());
  const [made, setMade] = useState(recorder.lastSegmentNo);

  useEffect(
    () => () => {
      void control.stop('page_closed');
    },
    [control],
  );

  // Note on the timeline when the server has each part.
  useEffect(
    () =>
      recordingUploads.onChunk((recording, chunk) => {
        if (recording.session_id !== sessionId) return;
        recorder.micChunkStored({ recording_id: recording.id, ...chunk }).catch(() => undefined);
      }),
    [recorder, sessionId],
  );

  const nextPlan = useCallback(() => {
    const id = crypto.randomUUID();
    const segment = { recording_id: id, segment_no: recorder.lastSegmentNo + 1 };
    return {
      id,
      user_id: userId,
      segment_no: segment.segment_no,
      session_id: sessionId,
      attempt_id: null,
      draft_key: '',
      onStart: (mime: RecordingMime) => {
        setMade(segment.segment_no);
        recorder.micStarted({ ...segment, mime }).catch(() => undefined);
      },
      onStop: (reason: StopReason) => {
        recorder.micEnded({ ...segment, reason }).catch(() => undefined);
      },
    };
  }, [recorder, sessionId, userId]);

  return { control, end: () => control.stop('session_ended'), made, nextPlan };
}
