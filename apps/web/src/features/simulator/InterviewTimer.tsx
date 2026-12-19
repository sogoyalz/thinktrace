/** The interview's clock. It starts when the learner starts the interview, not before. */
import { useCallback } from 'react';
import { SessionTimer } from '../practice/room/SessionTimer.tsx';
import type { SessionRecorder } from '../practice/recorder/recorder.ts';
import type { Interview } from './interview.ts';
import { useInterviewView } from './useInterview.ts';

interface InterviewTimerProps {
  readonly interview: Interview;
  readonly recorder: SessionRecorder;
}

export function InterviewTimer({ interview, recorder }: InterviewTimerProps) {
  const { startedAt, stage } = useInterviewView(interview);
  const time = useCallback(() => recorder.time() - (startedAt ?? 0), [recorder, startedAt]);
  if (startedAt === null || stage === 'done') return null;
  return (
    <SessionTimer
      key={startedAt}
      time={time}
      limitMinutes={interview.limitMs === null ? null : interview.limitMs / 60_000}
    />
  );
}
