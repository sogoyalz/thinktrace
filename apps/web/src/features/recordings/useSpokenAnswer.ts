/** The state behind recording an answer: the recording in progress, or the one kept so far. */
import { useEffect, useState } from 'react';
import { isLive } from '../../lib/recorder/locks.ts';
import { deviceRecordings } from '../../lib/recorder/store.ts';
import { RecorderControl, type RecordingPlan } from './recorderControl.ts';
import { recordingUploads } from './uploads.ts';
import { useRecorderPhase } from './useRecorderPhase.ts';

/** The unsaved recording made on this page before it was last closed, if there is one. */
async function findDraft(userId: string, draftKey: string): Promise<string | null> {
  const store = await deviceRecordings();
  const drafts = (await store.list(userId)).filter(
    (recording) =>
      recording.draft_key === draftKey &&
      recording.session_id === null &&
      recording.attempt_id === null &&
      recording.chunks > 0,
  );
  for (const draft of drafts.reverse()) {
    if (draft.closed) return draft.id;
    if (!(await isLive(draft))) {
      await store.update(draft.id, { closed: true });
      return draft.id;
    }
  }
  return null;
}

export interface SpokenAnswerState {
  readonly control: RecorderControl;
  /** The next recording, replacing the one kept so far. */
  readonly plan: () => RecordingPlan;
  /** The finished recording, if there is one. */
  readonly recordingId: string | null;
  readonly discard: () => Promise<void>;
  /** Stop recording, if it is, and wait until it is kept. */
  readonly finish: () => Promise<void>;
  /** The answer was saved: the recording belongs to it from now on, and can be sent. */
  readonly attach: (attemptId: string) => Promise<void>;
}

export function useSpokenAnswer(userId: string, draftKey: string): SpokenAnswerState {
  const [control] = useState(() => new RecorderControl());
  const phase = useRecorderPhase(control);
  const [kept, setKept] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    findDraft(userId, draftKey).then(
      (id) => {
        if (live) setKept((now) => now ?? id);
      },
      () => undefined,
    );
    return () => {
      live = false;
      void control.stop('stopped');
    };
  }, [control, userId, draftKey]);

  const recordingId = phase.kind === 'recording' || phase.kind === 'saving' ? null : kept;
  return {
    control,
    recordingId,
    discard: async () => {
      if (recordingId !== null) await recordingUploads.discard(recordingId);
      setKept(null);
      control.reset();
    },
    plan: () => {
      const id = crypto.randomUUID();
      return {
        id,
        user_id: userId,
        segment_no: 1,
        session_id: null,
        attempt_id: null,
        draft_key: draftKey,
        onStart: () => {
          // Only now that the new one has started can the old one go.
          if (kept !== null) void recordingUploads.discard(kept);
          setKept(null);
        },
        onKept: () => {
          setKept(id);
        },
      };
    },
    finish: () => control.stop('stopped'),
    attach: async (attemptId) => {
      if (kept === null) return;
      await (await deviceRecordings()).update(kept, { attempt_id: attemptId, draft_key: '' });
      recordingUploads.wake();
    },
  };
}
