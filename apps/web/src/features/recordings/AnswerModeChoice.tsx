/**
 * How the learner answers, chosen when a session is set up: by speaking, by typing, or both. It
 * says of each what the feedback will be able to read. Choosing to speak opens no microphone and
 * records nothing: that takes Start recording, in the session.
 */
import { useState } from 'react';
import { RadioGroup } from '../../components/ui/RadioGroup.tsx';
import { canRecord } from '../../lib/recorder/formats.ts';
import { SpokenWordsNotice } from '../transcripts/SpokenWords.tsx';
import { type SpokenWords, useSpokenWords } from '../transcripts/useSpokenWords.ts';
import { type AnswerMode, speaksBest } from './answerMode.ts';

interface AnswerModeChoiceProps {
  readonly value: AnswerMode;
  readonly onChange: (value: AnswerMode) => void;
  /** The interviewer speaks, so the microphone could pick up their voice. */
  readonly speakerOn?: boolean;
  /** The session has no code editor. */
  readonly explainOnly?: boolean;
}

/** What the feedback gets of what is said, in the words of a choice. */
const HEARD: Readonly<Record<SpokenWords, string>> = {
  counts: 'Your words become text after the session, and the feedback reads them.',
  ask: 'Your words can become text that the feedback reads, if you agree below.',
  replay: 'You can listen to yourself afterwards, but the feedback cannot read your voice here.',
};

export function AnswerModeChoice({
  value,
  onChange,
  speakerOn = false,
  explainOnly = false,
}: AnswerModeChoiceProps) {
  const [able] = useState(canRecord);
  const spoken = useSpokenWords();
  if (!able) {
    return (
      <p>
        You answer by typing in the notes box, and the feedback reads your notes. This browser
        cannot record a microphone, so answering out loud is not kept.
      </p>
    );
  }
  const best = speaksBest(spoken);
  const heard = spoken === null ? '' : ` ${HEARD[spoken]}`;
  const name = (mode: AnswerMode, label: string) =>
    mode === best ? `${label} (recommended)` : label;
  return (
    <div className="flex flex-col gap-4">
      <RadioGroup
        legend="How you answer"
        name="answer-mode"
        hint={`Interviews are spoken, so speaking is the closest practice. Nothing is recorded until you press Start recording.${
          speakerOn ? ' Use headphones, so the interviewer’s voice is not recorded.' : ''
        }`}
        options={[
          {
            value: 'mic',
            label: name('mic', explainOnly ? 'Speak' : 'Speak and code'),
            hint: `Explain out loud, as in an interview.${heard}`,
          },
          {
            value: 'text',
            label: explainOnly ? 'Type' : 'Type and code',
            hint: 'Explain in the notes box. No microphone. The feedback reads your notes.',
          },
          {
            value: 'both',
            label: name('both', 'Speak and type'),
            hint: 'Explain out loud and write your main points in the notes. The feedback always reads the notes.',
          },
        ]}
        value={value}
        onChange={onChange}
      />
      {value !== 'text' && <SpokenWordsNotice />}
    </div>
  );
}
