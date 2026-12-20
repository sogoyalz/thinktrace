/** The learner's copy of the buggy code, and the challenge's cases to run it against. */
import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { CodeEditor } from '../../components/ui/CodeEditor.tsx';
import { TestResults } from '../../components/ui/TestResults.tsx';
import { HINT } from '../../components/ui/styles.ts';
import type { RunnerOptions } from '../../lib/runner/runner.ts';
import type { RunResult } from '../../lib/runner/types.ts';
import { useRunner } from '../../lib/runner/useRunner.ts';
import { asTestResult, describeError } from '../practice/results.ts';
import { useSettings } from '../settings/settings.ts';
import type { DrillContent } from './content.ts';
import { challengeRequest, pythonCall } from './python.ts';

export interface TestedCode {
  readonly code: string;
  readonly passed: number;
  readonly total: number;
}

interface DebugWorkProps {
  readonly challenge: Extract<DrillContent, { kind: 'debugging' }>;
  readonly checkMode: string;
  readonly code: string;
  readonly onCode: (code: string) => void;
  readonly onTested: (tested: TestedCode) => void;
  readonly createWorker?: RunnerOptions['createWorker'];
}

export function DebugWork({
  challenge,
  checkMode,
  code,
  onCode,
  onTested,
  createWorker,
}: DebugWorkProps) {
  const runner = useRunner(createWorker);
  const settings = useSettings().data;
  const [result, setResult] = useState<RunResult | null>(null);
  const [running, setRunning] = useState(false);
  const [failed, setFailed] = useState(false);

  async function run() {
    setRunning(true);
    setFailed(false);
    setResult(null);
    try {
      const outcome = await runner.run(challengeRequest(challenge, code, checkMode));
      setResult(outcome);
      onTested({ code, passed: outcome.passed, total: challenge.cases.length });
    } catch {
      setFailed(true);
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <h2 className="text-xl">Fix it</h2>
      <CodeEditor
        label="Your copy"
        value={code}
        onChange={onCode}
        lines={Math.max(10, challenge.buggyCode.split('\n').length + 2)}
        {...(settings === undefined ? {} : { fontSize: settings.editor_font_size })}
      />
      <div className="flex flex-wrap items-center gap-3">
        <Button
          variant="secondary"
          loading={running}
          onClick={() => {
            void run();
          }}
        >
          {running && runner.status === 'starting' ? 'Starting Python' : 'Run the cases'}
        </Button>
        {code !== challenge.buggyCode && (
          <Button
            variant="ghost"
            disabled={running}
            onClick={() => {
              onCode(challenge.buggyCode);
            }}
          >
            Start again from the buggy code
          </Button>
        )}
      </div>
      {failed && (
        <p role="alert" className="font-semibold text-bad">
          Python could not start in this browser. Check your connection and try again.
        </p>
      )}
      {result !== null && (
        <>
          {result.error !== null && (
            <pre
              role="alert"
              className="overflow-x-auto rounded-control bg-bad-soft p-3 font-mono text-sm whitespace-pre-wrap"
            >
              {describeError(result.error)}
            </pre>
          )}
          {result.cases.length > 0 && (
            <TestResults
              results={result.cases.map((item) =>
                asTestResult(item, {
                  name: pythonCall(
                    challenge.functionName,
                    challenge.cases[Number(item.case_id)]?.args ?? [],
                  ),
                }),
              )}
            />
          )}
          {challenge.trees && (
            <p className={HINT}>A tree is written here as [value, left, right].</p>
          )}
          {checkMode.startsWith('linked-') && (
            <p className={HINT}>A linked list is written here as its values, from head to tail.</p>
          )}
        </>
      )}
    </div>
  );
}
