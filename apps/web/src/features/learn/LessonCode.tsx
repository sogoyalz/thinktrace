/** The code in an interview: what is on screen at the current turn, and the recorded test run. */
import { Badge } from '../../components/ui/Badge.tsx';
import type { Lesson } from './api.ts';

interface LessonCodeProps {
  readonly lesson: Pick<Lesson, 'code' | 'runs' | 'turns'>;
  readonly index: number;
}

/** The latest of these at or before the current turn, and the turn the first one belongs to. */
function upTo<T extends { readonly turn_id: string }>(
  items: readonly T[],
  order: ReadonlyMap<string, number>,
  index: number,
) {
  const placed = items.map((item) => ({ item, at: order.get(item.turn_id) ?? 0 }));
  return {
    shown: placed.filter(({ at }) => at <= index).at(-1)?.item,
    firstAt: placed[0]?.at ?? 0,
  };
}

export function LessonCode({ lesson, index }: LessonCodeProps) {
  const order = new Map(lesson.turns.map((turn, at) => [turn.id, at]));
  const code = upTo(lesson.code, order, index);
  const run = upTo(lesson.runs, order, index).shown;
  return (
    <section aria-labelledby="lesson-code" className="flex min-w-0 flex-col gap-3">
      <h2 id="lesson-code" className="text-xl">
        The code
      </h2>
      {code.shown === undefined ? (
        <p className="rounded-control bg-sunken p-4 text-graphite">
          No code yet. The candidate starts writing at turn {code.firstAt + 1}.
        </p>
      ) : (
        <>
          <pre
            // Long lines scroll sideways, so the keyboard must be able to reach this.
            // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
            tabIndex={0}
            aria-label="Code, in Python"
            role="group"
            className="overflow-x-auto rounded-control bg-sunken p-4 text-sm leading-relaxed"
          >
            <code>{code.shown.code}</code>
          </pre>
          {run && (
            <p className="flex flex-wrap items-center gap-2 text-sm">
              <Badge tone={run.passed === run.total ? 'success' : 'danger'}>
                {run.passed} of {run.total} tests pass
              </Badge>
              <span className="text-graphite">Recorded from a real run of this code.</span>
            </p>
          )}
          <p className="text-sm text-graphite">
            This is the finished code for the approach the interview ends with, not what the
            candidate typed along the way.
          </p>
        </>
      )}
    </section>
  );
}
