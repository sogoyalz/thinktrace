/**
 * The results of running a solution against test cases. Each result says passed or failed in
 * words and with an icon (never colour alone); failures open to show expected and actual
 * values. Hidden tests show only whether they passed. A test can open to show what the code
 * printed, even when it passed.
 */
import { useId } from 'react';
import { Badge } from './Badge.tsx';
import { Icon } from './Icon.tsx';

export type TestStatus = 'passed' | 'failed' | 'error' | 'timeout' | 'not_run';

export interface TestResult {
  readonly id: string;
  readonly name: string;
  readonly status: TestStatus;
  readonly hidden?: boolean;
  readonly input?: string;
  readonly expected?: string;
  readonly actual?: string;
  /** An error message or the reason it timed out. */
  readonly message?: string;
  /** What the code printed while running this test. */
  readonly output?: string;
}

const STATUS = {
  passed: { word: 'Passed', tone: 'success', icon: 'check' },
  failed: { word: 'Failed', tone: 'danger', icon: 'cross' },
  error: { word: 'Error', tone: 'danger', icon: 'alert' },
  timeout: { word: 'Took too long', tone: 'warning', icon: 'clock' },
  not_run: { word: 'Not run', tone: 'neutral', icon: 'info' },
} as const;

interface TestResultsProps {
  readonly results: readonly TestResult[];
  readonly headingLevel?: 2 | 3;
}

export function TestResults({ results, headingLevel = 3 }: TestResultsProps) {
  const Heading = headingLevel === 2 ? 'h2' : 'h3';
  const headingId = useId();
  const passed = results.filter((result) => result.status === 'passed').length;
  return (
    <section aria-labelledby={headingId} className="flex flex-col gap-3">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <Heading id={headingId} className="text-lg">
          Test results
        </Heading>
        <p role="status" className="font-semibold">
          {passed} of {results.length} tests passed
        </p>
      </div>
      <ul className="flex flex-col divide-y divide-rule rounded-panel border border-rule bg-surface">
        {results.map((result) => {
          const status = STATUS[result.status];
          const showDetail =
            result.hidden !== true &&
            (result.output !== undefined && result.output !== ''
              ? true
              : result.status !== 'passed' &&
                (result.expected ?? result.actual ?? result.message) !== undefined);
          return (
            <li key={result.id} className="flex flex-col gap-2 p-3">
              <div className="flex items-center gap-3">
                <Icon
                  name={status.icon}
                  className={
                    result.status === 'passed'
                      ? 'text-ok'
                      : result.status === 'not_run'
                        ? 'text-graphite'
                        : 'text-bad'
                  }
                />
                <span className="flex-1 font-mono text-sm">
                  {result.hidden ? `Hidden test: ${result.name}` : result.name}
                </span>
                <Badge tone={status.tone}>{status.word}</Badge>
              </div>
              {showDetail && (
                <details className="ml-8">
                  <summary className="cursor-pointer text-sm font-semibold text-pen">
                    Show details
                  </summary>
                  <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
                    {result.input !== undefined && (
                      <>
                        <dt className="text-graphite">Input</dt>
                        <dd className="font-mono break-all">{result.input}</dd>
                      </>
                    )}
                    {result.expected !== undefined && (
                      <>
                        <dt className="text-graphite">Expected</dt>
                        <dd className="font-mono break-all">{result.expected}</dd>
                      </>
                    )}
                    {result.actual !== undefined && (
                      <>
                        <dt className="text-graphite">Got</dt>
                        <dd className="font-mono break-all">{result.actual}</dd>
                      </>
                    )}
                    {result.message !== undefined && (
                      <>
                        <dt className="text-graphite">Message</dt>
                        <dd className="font-mono break-all whitespace-pre-wrap">
                          {result.message}
                        </dd>
                      </>
                    )}
                    {result.output !== undefined && result.output !== '' && (
                      <>
                        <dt className="text-graphite">Printed</dt>
                        <dd className="font-mono break-all whitespace-pre-wrap">{result.output}</dd>
                      </>
                    )}
                  </dl>
                </details>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
