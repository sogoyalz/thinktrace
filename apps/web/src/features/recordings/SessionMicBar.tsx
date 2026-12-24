/**
 * The microphone in the practice room. Each press of Start makes one recording ("segment") of
 * the session; where it starts and ends is noted on the session's timeline, so that a later
 * replay can line the sound up with the code. Recordings are sent in the background, also after
 * the session has ended.
 */
import { cx } from '../../lib/cx.ts';
import { SpokenWordsLine } from '../transcripts/SpokenWords.tsx';
import { PendingNotice } from './PendingNotice.tsx';
import { RecorderPanel } from './RecorderPanel.tsx';
import { useRecorderPhase } from './useRecorderPhase.ts';
import type { SessionMicState } from './useSessionMic.ts';

function stoppedNote(reason: string, made: number): string {
  if (reason === 'limit') {
    return 'A recording can be 30 minutes long, so this one stopped. Start another to carry on.';
  }
  if (reason === 'interrupted') {
    return 'The microphone stopped, or this device ran out of space. What was recorded until then is kept.';
  }
  return made === 1
    ? 'One recording is kept with this session. You can record more.'
    : `${String(made)} recordings are kept with this session. You can record more.`;
}

export function SessionMicBar({
  mic,
  sessionId,
  resumed,
}: {
  readonly mic: SessionMicState;
  readonly sessionId: string;
  /** The page was reloaded or reopened during the session. */
  readonly resumed: boolean;
}) {
  const phase = useRecorderPhase(mic.control);
  let note: string | undefined;
  if (phase.kind === 'stopped') note = stoppedNote(phase.reason, mic.made);
  else if (phase.kind === 'idle' && mic.made > 0 && resumed) {
    note = 'Recording does not start again by itself. What you recorded before is kept.';
  } else if (phase.kind === 'idle') {
    note = 'Press Start recording when you are ready to talk. You can stop at any time.';
  }
  return (
    // Stays in view while recording, so it is always plain that the microphone is on.
    <div className={cx('flex flex-col gap-2', phase.kind === 'recording' && 'sticky top-2 z-10')}>
      <RecorderPanel
        control={mic.control}
        plan={mic.nextPlan}
        {...(note === undefined ? {} : { note })}
        {...(mic.made > 0 ? { startLabel: 'Record more' } : {})}
      />
      <SpokenWordsLine />
      <PendingNotice sessionId={sessionId} />
    </div>
  );
}
