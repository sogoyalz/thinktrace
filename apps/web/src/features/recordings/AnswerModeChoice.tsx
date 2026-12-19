/** Typing only, or also talking with the microphone: chosen when a session is set up. */
import { useState } from 'react';
import { RadioGroup } from '../../components/ui/RadioGroup.tsx';
import { canRecord } from '../../lib/recorder/formats.ts';

export type AnswerMode = 'text' | 'mic';

interface AnswerModeChoiceProps {
  readonly value: AnswerMode;
  readonly onChange: (value: AnswerMode) => void;
  /** The interviewer speaks, so the microphone could pick up their voice. */
  readonly speakerOn?: boolean;
}

export function AnswerModeChoice({ value, onChange, speakerOn = false }: AnswerModeChoiceProps) {
  const [able] = useState(canRecord);
  if (!able) {
    return (
      <p>
        You answer by typing in the notes box. This browser cannot record a microphone, so answering
        out loud is not kept.
      </p>
    );
  }
  return (
    <RadioGroup
      legend="How you answer"
      name="answer-mode"
      options={[
        {
          value: 'text',
          label: 'By typing',
          hint: 'Explain your thinking in the notes box. Nothing is recorded.',
        },
        {
          value: 'mic',
          label: 'Out loud, with your microphone',
          hint:
            'You start and stop the recording yourself, and can listen to it afterwards. You can still type notes.' +
            (speakerOn ? ' Use headphones, so the interviewer’s voice is not recorded.' : ''),
        },
      ]}
      value={value}
      onChange={onChange}
    />
  );
}
