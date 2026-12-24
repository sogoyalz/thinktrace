/** How a learner answers in a session, and which way to suggest to whom. */
import { useState } from 'react';
import type { components } from '../../lib/api/schema.ts';
import { canRecord } from '../../lib/recorder/formats.ts';
import { useSettings } from '../settings/settings.ts';
import { type SpokenWords, useSpokenWords } from '../transcripts/useSpokenWords.ts';

/** mic: out loud. text: in the notes. both: out loud, and the main points in the notes. */
export type AnswerMode = components['schemas']['SessionSettings']['answer_mode'];

/** The best way to speak: with notes too where the voice cannot be read for the feedback. */
export function speaksBest(spoken: SpokenWords | null): AnswerMode {
  return spoken === 'replay' || spoken === null ? 'both' : 'mic';
}

/**
 * The choice when a session is set up. It starts from what the learner said when they joined, or
 * later in Settings. Nobody who was never asked is put in front of a microphone.
 */
export function useAnswerMode(): readonly [AnswerMode, (mode: AnswerMode) => void] {
  const [chosen, choose] = useState<AnswerMode | null>(null);
  const [able] = useState(canRecord);
  const settings = useSettings().data;
  const spoken = useSpokenWords();
  const speaks = able && settings?.onboarded_at != null && !settings.text_only_mode;
  return [chosen ?? (speaks ? speaksBest(spoken) : 'text'), choose];
}
