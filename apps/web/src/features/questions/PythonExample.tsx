/** A question's Python example, which runs in this browser. */
import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import type { RunnerOptions } from '../../lib/runner/runner.ts';
import { useRunner } from '../../lib/runner/useRunner.ts';
import { CodeBlock } from './CodeBlock.tsx';
import type { PythonExampleContent } from './content.ts';
import { type ExampleOutcome, exampleOutcome, exampleRequest } from './example.ts';

interface PythonExampleProps {
  readonly example: PythonExampleContent;
  readonly createWorker?: RunnerOptions['createWorker'];
}

function Outcome({ outcome }: { readonly outcome: ExampleOutcome }) {
  if (outcome.kind === 'cannot-run') {
    return (
      <p className="rounded-control bg-warn-soft px-3 py-2">
        This example {outcome.needs}, which Python cannot do inside a browser. Read it here, or copy
        it and run it on your own computer.
      </p>
    );
  }
  return (
    <div className="flex flex-col gap-2">
      {outcome.kind === 'pass' ? (
        <p className="flex items-center gap-2 font-semibold text-ok">
          <Icon name="check" size={18} /> It ran, and every check held.
        </p>
      ) : (
        <p className="flex items-start gap-2 font-semibold text-bad">
          <Icon name="alert" size={18} className="mt-1 shrink-0" /> {outcome.message}
        </p>
      )}
      {outcome.output !== '' && <CodeBlock label="Printed output" code={outcome.output} />}
    </div>
  );
}

export function PythonExample({ example, createWorker }: PythonExampleProps) {
  const runner = useRunner(createWorker);
  const [outcome, setOutcome] = useState<ExampleOutcome | null>(null);
  const [running, setRunning] = useState(false);

  async function run() {
    setRunning(true);
    setOutcome(null);
    try {
      setOutcome(exampleOutcome(await runner.run(exampleRequest(example))));
    } catch {
      setOutcome({
        kind: 'fail',
        message: 'Python could not start in this browser. Check your connection and try again.',
        output: '',
      });
    } finally {
      setRunning(false);
    }
  }

  return (
    <section aria-labelledby="example-heading" className="flex flex-col gap-3">
      <h3 id="example-heading" className="text-lg">
        See it in code
      </h3>
      <CodeBlock
        label="Example, in Python"
        code={`${example.code.trimEnd()}\n\n${example.check.trim()}`}
      />
      <Button
        variant="secondary"
        className="self-start"
        loading={running}
        onClick={() => {
          void run();
        }}
      >
        {running && runner.status === 'starting' ? 'Starting Python' : 'Run the example'}
      </Button>
      <div role="status">{outcome && <Outcome outcome={outcome} />}</div>
    </section>
  );
}
