/** The exercise at the end of a course chapter, with a place to write an answer. */
import { useState } from 'react';
import { Textarea } from '../../components/ui/FormField.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { CHAPTER_DRILLS } from './chapterDrills.ts';
import { MAX_NOTE_LENGTH, readNote, writeNote } from './exerciseNotes.ts';

interface LessonExerciseProps {
  readonly lessonId: string;
  readonly exercise: string;
  /** The signed-in learner's id; null when signed out. */
  readonly owner: string | null;
}

export function LessonExercise({ lessonId, exercise, owner }: LessonExerciseProps) {
  const [text, setText] = useState(() => readNote(owner, lessonId));
  const [kept, setKept] = useState(true);
  const drill = CHAPTER_DRILLS[lessonId];
  return (
    <section
      aria-labelledby="lesson-exercise"
      className="flex max-w-prose flex-col gap-4 rounded-panel border border-rule bg-surface p-5"
    >
      <h2 id="lesson-exercise" className="text-xl">
        Try it
      </h2>
      <p>{exercise}</p>
      <Textarea
        label="Your answer"
        optional
        rows={6}
        maxLength={MAX_NOTE_LENGTH}
        hint="Say it out loud first if you can, then write down what you said. It is kept in this browser only."
        error={kept ? undefined : 'This browser would not keep your answer. Copy it before you go.'}
        value={text}
        onChange={(event) => {
          setText(event.target.value);
          setKept(writeNote(owner, lessonId, event.target.value));
        }}
      />
      {drill && (
        <p>
          Practise it with a drill: <TextLink to={drill.path}>{drill.name}</TextLink>.
        </p>
      )}
    </section>
  );
}
