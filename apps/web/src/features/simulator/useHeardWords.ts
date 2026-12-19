/**
 * Lets the interviewer react to what the learner said, when there is text of it. There is only
 * text after a recording was stopped, and only for learners who agreed to it, so this comes late
 * or not at all; the interview never waits for it.
 */
import { useEffect } from 'react';
import { useSiteFlags } from '../auth/siteFlags.ts';
import { useSessionRecordings } from '../recordings/api.ts';
import { useTranscripts } from '../transcripts/api.ts';
import type { Interview } from './interview.ts';

export function useHeardWords(interview: Interview, sessionId: string) {
  const switchedOn = useSiteFlags().data?.transcription_enabled === true;
  const recordings = useSessionRecordings(sessionId).data ?? [];
  const { found } = useTranscripts(
    switchedOn ? recordings.filter(({ status }) => status === 'final').map(({ id }) => id) : [],
  );
  const signals = [...new Set(found.flatMap((transcript) => transcript.signals))].join(' ');
  useEffect(() => {
    for (const signal of signals.split(' ')) if (signal !== '') interview.heard(signal);
  }, [interview, signals]);
}
