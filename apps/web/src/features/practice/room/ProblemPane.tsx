/**
 * The problem in the practice room: statement, function, inputs and output, examples,
 * constraints and the hints. Hints open one at a time, up to the level set for the session;
 * each one opened is recorded, and focus moves to it so screen-reader users hear it.
 * ProblemStatement is all of it but the hints, for reading a problem before starting.
 */
import { useRef, useState } from 'react';
import { Button } from '../../../components/ui/Button.tsx';
import { HINT } from '../../../components/ui/styles.ts';
import type { ProblemDetail } from '../api.ts';
import { type Hint, inputSpec, showValue, textList } from '../problem.ts';

interface ProblemPaneProps {
  readonly problem: ProblemDetail;
  readonly headingId: string;
  /** The hints this session may open, in order. Null in an interview: the interviewer gives them. */
  readonly hints: readonly Hint[] | null;
  readonly revealed: ReadonlySet<string>;
  readonly onReveal: (hint: Hint) => Promise<void>;
}

function Paragraphs({ text }: { readonly text: string }) {
  return (
    <>
      {text
        .split(/\n\s*\n/)
        .filter((part) => part.trim() !== '')
        .map((part, index) => (
          <p key={index} className="whitespace-pre-line">
            {part}
          </p>
        ))}
    </>
  );
}

/** The items once each; the same words in another case count as the same item. */
function distinct(items: readonly string[]): string[] {
  const seen = new Set<string>();
  return items.filter((item) => {
    const key = item.trim().toLowerCase();
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

function callText(input: Readonly<Record<string, unknown>>): string {
  return Object.entries(input)
    .map(([name, value]) => `${name} = ${showValue(value)}`)
    .join(', ');
}

function Hints({
  hints,
  revealed,
  onReveal,
}: Pick<ProblemPaneProps, 'revealed' | 'onReveal'> & { readonly hints: readonly Hint[] }) {
  const [opening, setOpening] = useState(false);
  /** The hint being opened: it takes focus as soon as it appears. */
  const focusNext = useRef<string | null>(null);
  const shown = hints.filter((hint) => revealed.has(hint.id));
  const next = hints.find((hint) => !revealed.has(hint.id));

  if (hints.length === 0) {
    return <p className={HINT}>Hints are turned off for this session.</p>;
  }

  return (
    <div className="flex flex-col gap-3">
      {shown.length > 0 && (
        <ol className="flex flex-col gap-2">
          {shown.map((hint, index) => (
            <li key={hint.id} className="rounded-control border border-rule bg-sunken p-3">
              <p
                tabIndex={-1}
                ref={(element) => {
                  if (element !== null && focusNext.current === hint.id) {
                    focusNext.current = null;
                    element.focus();
                  }
                }}
                className="focus:outline-3 focus:outline-offset-2 focus:outline-pen"
              >
                <span className="font-semibold">Hint {index + 1}: </span>
                {hint.text}
              </p>
            </li>
          ))}
        </ol>
      )}
      {next ? (
        <div className="flex flex-col items-start gap-1">
          <Button
            variant="secondary"
            size="sm"
            loading={opening}
            onClick={() => {
              setOpening(true);
              focusNext.current = next.id;
              onReveal(next)
                .catch(() => {
                  focusNext.current = null;
                })
                .finally(() => {
                  setOpening(false);
                });
            }}
          >
            Show hint {shown.length + 1} of {hints.length}
          </Button>
          <p className={HINT}>Opening a hint is noted in your session.</p>
        </div>
      ) : (
        <p className={HINT}>You have opened every hint for this session.</p>
      )}
    </div>
  );
}

export function ProblemStatement({
  problem,
  headingId,
}: Pick<ProblemPaneProps, 'problem' | 'headingId'>) {
  const inputs = inputSpec(problem.input_spec);
  const constraints = textList(problem.constraints);
  const assumptions = textList(problem.assumptions);
  return (
    <>
      <h2 id={headingId} className="text-lg">
        Problem
      </h2>
      <div className="flex max-w-prose flex-col gap-3">
        <Paragraphs text={problem.statement} />
      </div>

      <section className="flex flex-col gap-2" aria-labelledby={`${headingId}-function`}>
        <h3 id={`${headingId}-function`} className="text-base">
          Function to write
        </h3>
        <pre className="rounded-control bg-sunken p-3 font-mono text-sm wrap-anywhere whitespace-pre-wrap">
          <code>{problem.signature}</code>
        </pre>
        {inputs.length > 0 && (
          <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
            {inputs.map(([name, about]) => (
              <div key={name} className="contents">
                <dt className="font-mono font-semibold">{name}</dt>
                <dd>{about}</dd>
              </div>
            ))}
          </dl>
        )}
        {problem.output_spec && (
          <p className="text-sm">
            <span className="font-semibold">Returns: </span>
            {problem.output_spec}
          </p>
        )}
      </section>

      {problem.examples.length > 0 && (
        <section className="flex flex-col gap-2" aria-labelledby={`${headingId}-examples`}>
          <h3 id={`${headingId}-examples`} className="text-base">
            Examples
          </h3>
          <ol className="flex flex-col gap-2">
            {problem.examples.map((example, index) => (
              <li
                key={example.case_id}
                className="flex flex-col gap-1 rounded-control border border-rule p-3 text-sm"
              >
                <span className="font-semibold">Example {index + 1}</span>
                <span>
                  Input: <code className="font-mono wrap-anywhere">{callText(example.input)}</code>
                </span>
                <span>
                  Returns:{' '}
                  <code className="font-mono wrap-anywhere">{showValue(example.expected)}</code>
                </span>
              </li>
            ))}
          </ol>
          {problem.hidden_test_count > 0 && (
            <p className={HINT}>
              Submitting also runs {problem.hidden_test_count} hidden test
              {problem.hidden_test_count === 1 ? '' : 's'}.
            </p>
          )}
        </section>
      )}

      {(constraints.length > 0 || assumptions.length > 0) && (
        <section className="flex flex-col gap-2" aria-labelledby={`${headingId}-limits`}>
          <h3 id={`${headingId}-limits`} className="text-base">
            Constraints
          </h3>
          <ul className="flex list-disc flex-col gap-1 pl-5 text-sm">
            {distinct([...constraints, ...assumptions]).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}

export function ProblemPane({ problem, headingId, hints, revealed, onReveal }: ProblemPaneProps) {
  return (
    <div className="flex flex-col gap-5">
      <ProblemStatement problem={problem} headingId={headingId} />
      {hints !== null && (
        <section className="flex flex-col gap-2" aria-labelledby={`${headingId}-hints`}>
          <h3 id={`${headingId}-hints`} className="text-base">
            Hints
          </h3>
          <Hints hints={hints} revealed={revealed} onReveal={onReveal} />
        </section>
      )}
    </div>
  );
}
