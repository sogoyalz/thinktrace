/**
 * A runner for one page: created on first use (Python loads only when needed), stopped when
 * the page goes away.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { createRunner, type Runner, type RunnerOptions } from './runner.ts';
import type { RunRequest, RunResult, RunnerStatus } from './types.ts';

export function useRunner(createWorker?: RunnerOptions['createWorker']) {
  const runner = useRef<Runner | null>(null);
  const [status, setStatus] = useState<RunnerStatus>('idle');

  useEffect(
    () => () => {
      runner.current?.dispose();
      runner.current = null;
    },
    [],
  );

  const get = useCallback(() => {
    runner.current ??= createRunner({
      onStatus: setStatus,
      ...(createWorker === undefined ? {} : { createWorker }),
    });
    return runner.current;
  }, [createWorker]);

  const run = useCallback((request: RunRequest): Promise<RunResult> => get().run(request), [get]);
  const prepare = useCallback(() => get().prepare(), [get]);

  const stop = useCallback(() => {
    runner.current?.stop();
  }, []);

  return { run, prepare, stop, status };
}
