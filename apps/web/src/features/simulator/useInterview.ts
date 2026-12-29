/** Hooks for an interview while the practice room is open: its clock, its view, and silence when
 * the room closes. */
import { useEffect, useState, useSyncExternalStore } from 'react';
import { toast } from '../../stores/toasts.ts';
import type { SessionDetail } from '../practice/api.ts';
import type { Restored, SessionRecorder } from '../practice/recorder/recorder.ts';
import { type InterviewScript, listenTo } from './api.ts';
import { Interview, type InterviewView } from './interview.ts';
import { ClipSpeaker } from './speaker.ts';

export function useInterviewView(interview: Interview): InterviewView {
  return useSyncExternalStore(interview.subscribe, interview.getView);
}

export function useInterview(
  script: InterviewScript,
  detail: SessionDetail,
  recorder: SessionRecorder,
  restored: Restored,
): Interview {
  const [interview] = useState(() => {
    const minutes = detail.settings.timer_minutes ?? null;
    return new Interview({
      script,
      recorder,
      speaker: new ClipSpeaker(),
      steps: restored.interviewSteps,
      code: restored.code,
      notes: Object.values(restored.notes).join('\n'),
      listen: (to, stop) => listenTo(detail.id, to, stop),
      limitMs: minutes === null ? null : minutes * 60_000,
      onSaveError: () => {
        toast.error('Part of this interview could not be saved to your session.');
      },
    });
  });
  useEffect(() => {
    const id = setInterval(() => {
      interview.tick(document.visibilityState === 'visible');
    }, 1000);
    return () => {
      clearInterval(id);
      interview.stopListening();
      interview.stopSpeaking();
    };
  }, [interview]);
  return interview;
}
