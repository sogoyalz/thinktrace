/** Every turn of a lesson, in order, with the current one marked. Always the full words. */
import { useEffect, useRef } from 'react';
import { Badge } from '../../components/ui/Badge.tsx';
import { cx } from '../../lib/cx.ts';
import { prefersReducedMotion } from '../../stores/preferences.ts';
import type { LessonTurn } from './api.ts';
import { speakerName, turnLabel } from './labels.ts';

interface TranscriptProps {
  readonly turns: readonly LessonTurn[];
  readonly index: number;
  readonly playing: boolean;
  /** False only while the learner listens with captions turned off. */
  readonly showWords: boolean;
  readonly onSelect: (index: number) => void;
}

export function Transcript({ turns, index, playing, showWords, onSelect }: TranscriptProps) {
  const current = useRef<HTMLLIElement>(null);
  const opened = useRef(true);

  // Keep the current turn in view as the lesson moves, but leave the page alone on opening.
  useEffect(() => {
    if (opened.current) {
      opened.current = false;
      return;
    }
    current.current?.scrollIntoView({
      block: 'nearest',
      behavior: prefersReducedMotion() ? 'auto' : 'smooth',
    });
  }, [index, playing]);

  return (
    <ol aria-label="Turns" className="flex flex-col gap-1">
      {turns.map((turn, at) => {
        const label = turnLabel(turn);
        const speaker = speakerName(turn.speaker_role);
        const isCurrent = at === index;
        return (
          <li
            key={turn.id}
            ref={isCurrent ? current : undefined}
            aria-current={isCurrent ? 'step' : undefined}
            className={cx(
              'grid scroll-mt-44 scroll-mb-4 sm:scroll-mt-32 grid-cols-[2.75rem_minmax(0,1fr)] gap-x-2 rounded-control border-l-4 py-2 pr-3',
              isCurrent ? 'border-pen bg-pen-soft' : 'border-transparent',
            )}
          >
            <button
              type="button"
              onClick={() => {
                onSelect(at);
              }}
              className="inline-flex min-h-9 scroll-mt-44 sm:scroll-mt-32 items-center justify-center self-start rounded-control font-mono text-sm text-pen underline underline-offset-2 hover:bg-pen-soft"
            >
              <span className="sr-only">Go to turn</span> {at + 1}
            </button>
            <div className="flex min-w-0 flex-col gap-0.5 pt-1.5">
              <p className="flex flex-wrap items-center gap-2 text-sm font-semibold">
                {speaker}
                {label && <Badge tone={label.tone}>{label.text}</Badge>}
              </p>
              {showWords && <p>{turn.text}</p>}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
