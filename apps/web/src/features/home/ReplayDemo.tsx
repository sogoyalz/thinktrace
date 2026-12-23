/**
 * The front page's example replay: the same idea as the review page, in miniature. The
 * timeline, the words and the code move together. It never starts by itself; Play steps
 * through it, and the timeline, Previous and Next move by hand.
 */
import { useEffect, useState } from 'react';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { Timeline } from '../../components/ui/Timeline.tsx';
import { formatClock } from '../../lib/format.ts';
import { EXAMPLE_DURATION_MS, EXAMPLE_STEPS, type ExampleStep } from './exampleSession.ts';

const STEP_MS = 2_400;

/** The latest step at or before `upTo` that has code (or a test run), and where it is. */
function lastWith(steps: readonly ExampleStep[], key: 'code' | 'run', upTo: number) {
  for (let index = upTo; index >= 0; index--) {
    const step = steps[index];
    if (step?.[key] !== undefined) return { step, index };
  }
  return null;
}

/** Line numbers (from 0) that differ from the code before this edit. */
function changedLines(code: string, before: string | undefined): Set<number> {
  if (before === undefined) return new Set();
  const old = before.split('\n');
  return new Set(
    code.split('\n').flatMap((line, number) => (old[number] === line ? [] : [number])),
  );
}

interface ReplayDemoProps {
  readonly steps?: readonly ExampleStep[];
  readonly durationMs?: number;
  /** How long Play stays on each moment. */
  readonly stepMs?: number;
  /** The moment shown before Play, so that the page opens on something to look at. */
  readonly startAt?: string;
}

export function ReplayDemo({
  steps = EXAMPLE_STEPS,
  durationMs = EXAMPLE_DURATION_MS,
  stepMs = STEP_MS,
  startAt,
}: ReplayDemoProps) {
  const [index, setIndex] = useState(() =>
    Math.max(
      0,
      steps.findIndex((step) => step.id === startAt),
    ),
  );
  const [playing, setPlaying] = useState(false);
  const last = steps.length - 1;
  const current = steps[index];

  useEffect(() => {
    if (!playing) return;
    const timer = window.setTimeout(() => {
      if (index >= last) setPlaying(false);
      else setIndex(index + 1);
    }, stepMs);
    return () => {
      window.clearTimeout(timer);
    };
  }, [playing, index, last, stepMs]);

  if (current === undefined) return null;

  const said = steps.slice(0, index + 1).filter((step) => step.said !== undefined);
  const codeAt = lastWith(steps, 'code', index);
  const previousCode = codeAt ? lastWith(steps, 'code', codeAt.index - 1)?.step.code : undefined;
  const code = codeAt?.step.code ?? '';
  const changed = codeAt?.index === index ? changedLines(code, previousCode) : new Set<number>();
  const run = lastWith(steps, 'run', index)?.step.run;

  function select(id: string) {
    setPlaying(false);
    const found = steps.findIndex((step) => step.id === id);
    if (found >= 0) setIndex(found);
  }

  return (
    <div className="studio flex flex-col gap-5 rounded-dialog border border-rule bg-surface p-4 shadow-lift sm:p-6">
      <Timeline
        label="Moments in the example session"
        events={steps}
        durationMs={durationMs}
        selectedId={current.id}
        onSelect={select}
      />

      <div className="flex flex-wrap items-center gap-2">
        <Button
          variant="primary"
          size="sm"
          onClick={() => {
            if (!playing && index >= last) setIndex(0);
            setPlaying(!playing);
          }}
        >
          <Icon name={playing ? 'pause' : 'play'} size={16} />
          {playing ? 'Pause' : index >= last ? 'Play again' : 'Play'}
        </Button>
        <Button
          variant="secondary"
          size="sm"
          aria-disabled={index === 0}
          onClick={() => {
            if (index > 0) select(steps[index - 1]?.id ?? current.id);
          }}
        >
          <Icon name="chevron-left" size={16} />
          Previous
        </Button>
        <Button
          variant="secondary"
          size="sm"
          aria-disabled={index >= last}
          onClick={() => {
            if (index < last) select(steps[index + 1]?.id ?? current.id);
          }}
        >
          Next
          <Icon name="chevron-right" size={16} />
        </Button>
        <p role="status" className="text-sm text-graphite">
          {`Moment ${String(index + 1)} of ${String(steps.length)}, ${formatClock(current.atMs)}: ${current.label}`}
        </p>
      </div>

      <div className="grid gap-6 border-t border-rule pt-5 lg:min-h-[27rem] lg:grid-cols-2">
        <section aria-labelledby="replay-said" className="flex min-w-0 flex-col gap-2">
          <h3 id="replay-said" className="text-base">
            What was said
          </h3>
          <ol className="flex flex-col gap-2">
            {said.map((step) => (
              <li
                key={step.id}
                className={
                  step.id === current.id
                    ? 'rounded-control border-l-4 border-voice bg-pen-soft px-3 py-2'
                    : 'border-l-4 border-transparent px-3 py-2 text-graphite'
                }
              >
                <span className="text-sm font-semibold text-ink">
                  {step.speaker}{' '}
                  <span className="font-normal text-graphite">{formatClock(step.atMs)}</span>
                </span>
                <p>{step.said}</p>
              </li>
            ))}
          </ol>
        </section>

        <section aria-labelledby="replay-code" className="flex min-w-0 flex-col gap-2">
          <h3 id="replay-code" className="text-base">
            The code at {formatClock(current.atMs)}
          </h3>
          {code === '' ? (
            <p className="rounded-control bg-sunken p-3 text-graphite">No code yet.</p>
          ) : (
            <pre
              // Long lines scroll sideways, so the keyboard must reach this box (WCAG 2.1.1).
              // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
              tabIndex={0}
              role="group"
              aria-label="Code, in Python"
              className="relative overflow-x-auto rounded-control bg-sunken py-3 font-mono text-sm leading-relaxed"
            >
              <code>
                {code.split('\n').map((line, number) => (
                  // Lines are positional: a line's number is its identity here.
                  <span
                    key={number}
                    className={
                      changed.has(number) ? 'block bg-mark px-3 text-on-mark' : 'block px-3'
                    }
                  >
                    {line || ' '}
                    {changed.has(number) && (
                      <>
                        {' '}
                        <span className="sr-only">(changed)</span>
                      </>
                    )}
                  </span>
                ))}
              </code>
            </pre>
          )}
          {run !== undefined && (
            <p className="flex flex-wrap items-center gap-2 text-sm">
              <Badge tone={run.passed === run.total ? 'success' : 'danger'}>
                {String(run.passed)} of {String(run.total)} tests pass
              </Badge>
              <span className="text-graphite">{run.note}</span>
            </p>
          )}
        </section>
      </div>
    </div>
  );
}
