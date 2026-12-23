/** The tests pane: what the last run or submission found, or how to get started. */
import { Icon } from '../../../components/ui/Icon.tsx';
import { type TestResult, TestResults } from '../../../components/ui/TestResults.tsx';
import { HINT } from '../../../components/ui/styles.ts';
import type { RunKind } from '../../../lib/contracts/sessionEvents.ts';
import type { RunResult } from '../../../lib/runner/types.ts';
import { describeError } from '../results.ts';

export interface Outcome {
  readonly kind: RunKind;
  /** The code that was run. */
  readonly source: string;
  readonly result: RunResult;
  readonly rows: readonly TestResult[];
}

interface ResultsPaneProps {
  readonly headingId: string;
  readonly outcome: Outcome | null;
  /** The code in the editor is not the code that gave this outcome. */
  readonly changed: boolean;
  readonly error: string | null;
  readonly exampleCount: number;
  readonly hiddenCount: number;
}

/** A line above the results; the results list already counts what passed in a run. */
function summary({ kind, result }: Outcome): string | null {
  const { passed, total } = result;
  if (kind === 'run') return total === 0 ? 'There are no examples to run.' : null;
  return passed === total
    ? `Submitted. Your solution passed all ${String(total)} tests.`
    : `Submitted. Your solution passed ${String(passed)} of ${String(total)} tests. You can keep working and submit again.`;
}

export function ResultsPane({
  headingId,
  outcome,
  changed,
  error,
  exampleCount,
  hiddenCount,
}: ResultsPaneProps) {
  return (
    <div className="flex flex-col gap-4">
      <h2 id={headingId} className="text-lg">
        Tests
      </h2>
      {error !== null && (
        <p role="alert" className="flex items-start gap-2 font-semibold text-bad">
          <Icon name="alert" className="mt-0.5 shrink-0" />
          {error}
        </p>
      )}
      {outcome === null ? (
        <p className={HINT}>
          Run the examples to check your code as you go. Submitting runs all{' '}
          {exampleCount + hiddenCount} tests, {hiddenCount} of them hidden.
        </p>
      ) : (
        <div className="flex flex-col gap-3">
          {changed && (
            <p className="flex items-start gap-2 text-sm">
              <Icon name="alert" className="mt-0.5 shrink-0 text-warn" />
              You have changed your code since. These are the results of the code as it was then.
            </p>
          )}
          {summary(outcome) !== null && <p className="font-semibold">{summary(outcome)}</p>}
          {outcome.result.error !== null && (
            <pre className="overflow-x-auto rounded-control bg-bad-soft p-3 font-mono text-sm whitespace-pre-wrap">
              {describeError(outcome.result.error)}
            </pre>
          )}
          {outcome.rows.length > 0 && <TestResults results={outcome.rows} headingLevel={3} />}
          {outcome.result.stdout !== '' && (
            <details className="rounded-control border border-rule p-3">
              <summary className="cursor-pointer font-semibold">What your code printed</summary>
              <pre className="mt-2 overflow-x-auto font-mono text-sm whitespace-pre-wrap">
                {outcome.result.stdout}
              </pre>
            </details>
          )}
          {outcome.result.output_truncated && (
            <p className={HINT}>Some output was too long, so it was cut short.</p>
          )}
        </div>
      )}
    </div>
  );
}
