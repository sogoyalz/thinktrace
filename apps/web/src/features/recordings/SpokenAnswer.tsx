/**
 * Recording an answer to a question or drill: record, listen to it, record it again, or throw it
 * away. It stays on this device until the answer is saved; then it is sent with it. A reload
 * before that does not lose it.
 */
import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { canRecord } from '../../lib/recorder/formats.ts';
import { PendingNotice } from './PendingNotice.tsx';
import { DevicePlayback } from './Playback.tsx';
import { RecorderPanel } from './RecorderPanel.tsx';
import type { SpokenAnswerState } from './useSpokenAnswer.ts';

export function SpokenAnswer({ answer }: { readonly answer: SpokenAnswerState }) {
  const { control, recordingId } = answer;
  const [able] = useState(canRecord);
  if (!able) return null;
  return (
    <div className="flex w-full max-w-prose flex-col gap-3 rounded-panel border border-rule bg-surface p-4">
      <RecorderPanel
        control={control}
        plain
        startLabel={recordingId === null ? 'Record my answer' : 'Record it again'}
        note={
          recordingId === null
            ? 'Optional. You can listen to it before you save your answer.'
            : 'Kept on this device until you save your answer. Recording it again replaces it.'
        }
        plan={answer.plan}
      />
      {recordingId !== null && (
        <div className="flex flex-col items-start gap-2">
          <DevicePlayback key={recordingId} id={recordingId} label="Your recorded answer" />
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              void answer.discard();
            }}
          >
            Delete this recording
          </Button>
        </div>
      )}
    </div>
  );
}

/** What stands where the written answer would be, when nothing was written. */
export function NothingWritten({ answer }: { readonly answer: SpokenAnswerState }) {
  return (
    <p className="text-graphite">
      {answer.recordingId === null
        ? 'Nothing is written or recorded. If you said it out loud, think back to what you said.'
        : 'You answered out loud.'}
    </p>
  );
}

/** The finished recording, while the learner checks their answer against the points. */
export function RecordedAnswer({ answer }: { readonly answer: SpokenAnswerState }) {
  const { recordingId } = answer;
  if (recordingId === null) return null;
  return (
    <div className="flex w-full flex-col gap-3">
      <DevicePlayback key={recordingId} id={recordingId} label="Your recorded answer" />
      <PendingNotice recordingId={recordingId} />
    </div>
  );
}
