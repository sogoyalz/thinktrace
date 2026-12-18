/**
 * The runner lab (/dev/runner): try the in-browser Python runner with any code and cases, or
 * start from a problem's examples. For development only: the route exists only in development
 * builds (app/routes.ts), so this page is not in production.
 */
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { CodeEditor } from '../../components/ui/CodeEditor.tsx';
import { Input, Select, Textarea } from '../../components/ui/FormField.tsx';
import { type TestResult, TestResults } from '../../components/ui/TestResults.tsx';
import { api, call } from '../../lib/api/client.ts';
import { messageFor } from '../../lib/api/errors.ts';
import {
  CHECK_MODES,
  type CaseResult,
  type CodeError,
  type RunCase,
  type RunResult,
  type RunnerOptions,
  type RunnerStatus,
  useRunner,
} from '../../lib/runner/index.ts';

const START = {
  function_name: 'solve',
  check_mode: 'exact',
  code: 'def solve(x):\n    return x + 1\n',
  cases: [
    { case_id: 'one', input: { x: 1 }, expected: 2 },
    { case_id: 'two', input: { x: 41 }, expected: 42 },
  ],
};

/** Code that tests one limit each. */
const LIMIT_SAMPLES: readonly { label: string; code: (fn: string) => string }[] = [
  { label: 'Loop forever', code: (fn) => `def ${fn}(**kwargs):\n    while True:\n        pass\n` },
  {
    label: 'Print a lot',
    code: (fn) => `def ${fn}(**kwargs):\n    for i in range(100_000):\n        print(i)\n`,
  },
  {
    label: 'Reach the network',
    code: (fn) =>
      `import urllib.request\n\ndef ${fn}(**kwargs):\n    return urllib.request.urlopen("https://example.com").status\n`,
  },
  { label: 'Recurse forever', code: (fn) => `def ${fn}(**kwargs):\n    return ${fn}(**kwargs)\n` },
  {
    label: 'Raise an error',
    code: (fn) => `def ${fn}(**kwargs):\n    values = []\n    return values[0]\n`,
  },
];

const STATUS_WORDS: Readonly<Record<RunResult['status'], string>> = {
  pass: 'Passed',
  fail: 'Failed',
  error: 'Error',
  timeout: 'Timed out',
};

const TEST_STATUS = {
  pass: 'passed',
  fail: 'failed',
  error: 'error',
  timeout: 'timeout',
  not_run: 'not_run',
} as const;

function describeError(error: CodeError): string {
  const where = error.line === null ? '' : ` (line ${String(error.line)})`;
  const head = `${error.type}: ${error.message}${where}`;
  return error.traceback ? `${head}\n\n${error.traceback}` : head;
}

function asTestResult(result: CaseResult): TestResult {
  const message = result.error ? describeError(result.error) : result.note;
  return {
    id: result.case_id,
    name: result.case_id,
    status: TEST_STATUS[result.status],
    ...(result.expected === null ? {} : { expected: result.expected }),
    ...(result.got === null ? {} : { actual: result.got }),
    ...(message === null ? {} : { message }),
    ...(result.stdout ? { output: result.stdout } : {}),
  };
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/** The cases box as RunCase[], or a message saying what is wrong with it. */
function parseCases(text: string): RunCase[] | string {
  let parsed: unknown;
  try {
    parsed = JSON.parse(text);
  } catch (error) {
    return `The cases are not valid JSON: ${error instanceof Error ? error.message : String(error)}`;
  }
  if (!Array.isArray(parsed)) return 'The cases must be a JSON list.';
  const cases: RunCase[] = [];
  for (const [index, item] of parsed.entries()) {
    if (!isObject(item) || typeof item.case_id !== 'string' || !isObject(item.input)) {
      return `Case ${String(index + 1)} needs a "case_id" (text), an "input" (an object) and an "expected" value.`;
    }
    cases.push({ case_id: item.case_id, input: item.input, expected: item.expected });
  }
  return cases;
}

function statusText(status: RunnerStatus): string {
  if (status === 'starting') return 'Starting Python. The first time, this downloads about 6 MB.';
  if (status === 'running') return 'Running…';
  return '';
}

interface RunnerLabPageProps {
  /** For tests: a fake worker in place of Python. */
  readonly createWorker?: RunnerOptions['createWorker'];
}

export function RunnerLabPage({ createWorker }: RunnerLabPageProps) {
  const client = useQueryClient();
  const { run, status } = useRunner(createWorker);
  const [problemId, setProblemId] = useState('');
  const [functionName, setFunctionName] = useState(START.function_name);
  const [checkMode, setCheckMode] = useState(START.check_mode);
  const [timeoutSeconds, setTimeoutSeconds] = useState('5');
  const [code, setCode] = useState(START.code);
  const [casesText, setCasesText] = useState(JSON.stringify(START.cases, null, 2));
  const [casesError, setCasesError] = useState<string | undefined>();
  const [loadError, setLoadError] = useState<string | null>(null);
  const [runError, setRunError] = useState<string | null>(null);
  const [result, setResult] = useState<RunResult | null>(null);
  const busy = status !== 'idle';

  const problems = useQuery({
    queryKey: ['dev', 'runner-lab', 'problems'],
    queryFn: () => call(api.GET('/api/v1/problems', { params: { query: { page_size: 50 } } })),
    retry: false,
  });

  function chooseProblem(id: string) {
    setProblemId(id);
    setLoadError(null);
    if (!id) return;
    client
      .query({
        queryKey: ['dev', 'runner-lab', 'problem', id],
        queryFn: () =>
          call(api.GET('/api/v1/problems/{problem_id}', { params: { path: { problem_id: id } } })),
      })
      .then((problem) => {
        setFunctionName(problem.function_name);
        setCheckMode(problem.check_mode);
        setCode(problem.starter_code);
        setCasesText(
          JSON.stringify(
            problem.examples.map(({ case_id, input, expected }) => ({ case_id, input, expected })),
            null,
            2,
          ),
        );
        setCasesError(undefined);
        setResult(null);
      })
      .catch((error: unknown) => {
        setLoadError(messageFor(error));
      });
  }

  function start() {
    const cases = parseCases(casesText);
    if (typeof cases === 'string') {
      setCasesError(cases);
      return;
    }
    setCasesError(undefined);
    setRunError(null);
    run({
      code,
      function_name: functionName.trim(),
      check_mode: checkMode,
      cases,
      limits: { timeout_ms: Number(timeoutSeconds) * 1000 },
    })
      .then(setResult)
      .catch((error: unknown) => {
        setResult(null);
        setRunError(error instanceof Error ? error.message : String(error));
      });
  }

  const problemOptions = [
    { value: '', label: 'Write my own' },
    ...(problems.data?.items ?? []).map((problem) => ({
      value: problem.id,
      label: `${problem.title} (${problem.difficulty})`,
    })),
  ];

  return (
    <div className="flex flex-col gap-6">
      <div className="flex max-w-prose flex-col gap-2">
        <h1 className="text-3xl">Runner lab</h1>
        <p>
          For development only: this page is not part of production builds. It runs Python in your
          browser with the same runner the practice room uses, and shows the full result.
        </p>
      </div>

      <form
        className="flex flex-col gap-6"
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          start();
        }}
      >
        <Card title="What to run" headingLevel={2}>
          <div className="flex flex-col gap-4">
            <Select
              label="Start from a problem"
              hint={
                problems.isError
                  ? `Problems could not be loaded: ${messageFor(problems.error)} To pick one, run the API with imported content (import-content --activate). You can still write your own below.`
                  : 'Fills in the function, the check and the problem’s example cases.'
              }
              error={loadError ?? undefined}
              optional
              options={problemOptions}
              value={problemId}
              onChange={(event) => {
                chooseProblem(event.target.value);
              }}
            />
            <div className="grid gap-4 sm:grid-cols-3">
              <Input
                label="Function name"
                value={functionName}
                autoComplete="off"
                spellCheck={false}
                onChange={(event) => {
                  setFunctionName(event.target.value);
                }}
              />
              <Select
                label="Check"
                options={CHECK_MODES.map((mode) => ({ value: mode, label: mode }))}
                value={checkMode}
                onChange={(event) => {
                  setCheckMode(event.target.value);
                }}
              />
              <Input
                label="Time limit (seconds)"
                type="number"
                inputMode="decimal"
                min={0.1}
                max={60}
                step={0.5}
                value={timeoutSeconds}
                onChange={(event) => {
                  setTimeoutSeconds(event.target.value);
                }}
              />
            </div>
            <CodeEditor label="Code" value={code} onChange={setCode} lines={12} />
            <div className="flex flex-col gap-2">
              <p className="font-semibold">Try a limit</p>
              <ul className="flex flex-wrap gap-2">
                {LIMIT_SAMPLES.map((sample) => (
                  <li key={sample.label}>
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      onClick={() => {
                        setCode(sample.code(functionName.trim() || 'solve'));
                      }}
                    >
                      {sample.label}
                    </Button>
                  </li>
                ))}
              </ul>
            </div>
            <Textarea
              label="Cases"
              hint='A JSON list of {"case_id", "input", "expected"}. The input’s keys are the function’s arguments.'
              error={casesError}
              rows={8}
              className="font-mono text-sm"
              spellCheck={false}
              value={casesText}
              onChange={(event) => {
                setCasesText(event.target.value);
              }}
            />
          </div>
        </Card>

        <div className="flex flex-wrap items-center gap-4">
          <Button type="submit" loading={busy}>
            Run the cases
          </Button>
          <p role="status" className="text-graphite">
            {statusText(status)}
          </p>
        </div>
      </form>

      {runError !== null && (
        <p role="alert" className="font-semibold text-bad">
          Python could not start: {runError}
        </p>
      )}

      {result !== null && <RunReport result={result} />}
    </div>
  );
}

function RunReport({ result }: { readonly result: RunResult }) {
  return (
    <section aria-labelledby="lab-result" className="flex flex-col gap-4">
      <h2 id="lab-result" className="text-xl">
        Result
      </h2>
      <p>
        <strong>{STATUS_WORDS[result.status]}</strong>: {result.passed} of {result.total} cases
        passed in {result.elapsed_ms} ms. Runner {result.runner_version}.
      </p>
      {result.error !== null && (
        <div className="flex flex-col gap-2 rounded-panel border border-bad p-4">
          <h3 className="text-lg">The run stopped early</h3>
          <pre className="font-mono text-sm break-all whitespace-pre-wrap">
            {describeError(result.error)}
          </pre>
        </div>
      )}
      {result.stdout !== '' && (
        <div className="flex flex-col gap-2">
          <h3 className="text-lg">Printed while the code loaded</h3>
          <pre className="font-mono text-sm break-all whitespace-pre-wrap">{result.stdout}</pre>
        </div>
      )}
      {result.output_truncated && (
        <p>The printed output was cut off: a run keeps only the first part of what it prints.</p>
      )}
      {result.cases.length > 0 && <TestResults results={result.cases.map(asTestResult)} />}
    </section>
  );
}
