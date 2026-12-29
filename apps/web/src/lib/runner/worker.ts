/**
 * The Python worker: loads Pyodide from this site (/pyodide/, see vite-plugins/pyodide.ts),
 * then runs one solution through the judge (harness.py) and reports as it goes. The runner
 * (runner.ts) throws the worker away after each run, so every run starts with a fresh
 * interpreter, and it terminates the worker if a run takes too long.
 *
 * Learner code gets no way out of Python:
 * - its `js` module holds only the timers (no fetch, XMLHttpRequest or eval);
 * - the judge refuses imports of js, pyodide and micropip;
 * - once Python has loaded, the worker's own network functions are removed.
 * These are guard rails for honest use. The site's Content Security Policy is what holds at
 * the browser level.
 */
import type { loadPyodide as LoadPyodide } from 'pyodide';
import harnessSource from './harness.py?raw';
import type { RunMessage, WorkerReply } from './protocol.ts';

interface WorkerScope {
  postMessage(message: WorkerReply): void;
  onmessage: ((event: MessageEvent<RunMessage>) => void) | null;
  readonly location: { readonly origin: string };
}

const scope = globalThis as unknown as WorkerScope;

/**
 * The most memory Python may take. Without a limit it grows to 4 GB, and a browser that is short
 * of memory ends the whole tab, not only the run. Python meets a refusal with a MemoryError.
 */
const MEMORY_LIMIT = 512 * 1024 * 1024;
const WASM_PAGE = 65_536;

/** Network functions taken away from the worker after Python has loaded. */
const NETWORK_APIS = [
  'fetch',
  'XMLHttpRequest',
  'WebSocket',
  'WebSocketStream',
  'EventSource',
  'WebTransport',
  'importScripts',
  // A nested worker would start with its own fetch.
  'Worker',
  'SharedWorker',
] as const;

type HarnessRun = (requestJson: string, report: (eventJson: string) => void) => string;

function reply(message: WorkerReply) {
  scope.postMessage(message);
}

function removeNetwork() {
  for (const name of NETWORK_APIS) {
    // Remove it wherever it is defined, then shadow it so nothing can put it back.
    for (
      let target: object | null = globalThis;
      target !== null;
      target = Object.getPrototypeOf(target) as object | null
    ) {
      if (Object.prototype.hasOwnProperty.call(target, name)) Reflect.deleteProperty(target, name);
    }
    Object.defineProperty(globalThis, name, {
      value: undefined,
      writable: false,
      configurable: false,
    });
  }
}

function limitMemory() {
  // eslint-disable-next-line @typescript-eslint/unbound-method -- called below with its memory
  const { grow } = WebAssembly.Memory.prototype;
  WebAssembly.Memory.prototype.grow = function limited(this: WebAssembly.Memory, pages: number) {
    if (this.buffer.byteLength + pages * WASM_PAGE > MEMORY_LIMIT) {
      throw new RangeError('The run has reached its memory limit.');
    }
    return grow.call(this, pages);
  };
}

async function start(): Promise<{ run: HarnessRun }> {
  limitMemory();
  const base = new URL(`${import.meta.env.BASE_URL}pyodide/`, scope.location.origin).href;
  const { loadPyodide } = (await import(/* @vite-ignore */ `${base}pyodide.mjs`)) as {
    loadPyodide: typeof LoadPyodide;
  };
  const pyodide = await loadPyodide({
    indexURL: base,
    jsglobals: {
      setTimeout: globalThis.setTimeout.bind(globalThis),
      clearTimeout: globalThis.clearTimeout.bind(globalThis),
      setInterval: globalThis.setInterval.bind(globalThis),
      clearInterval: globalThis.clearInterval.bind(globalThis),
    },
    // Only what the judge captures reaches the learner; anything else Python prints is dropped.
    stdout: () => undefined,
    stderr: () => undefined,
    stdin: () => null,
  });
  // The judge's names live in Python's main module; each solution gets its own namespace.
  pyodide.runPython(harnessSource, { filename: 'harness.py' });
  const main = pyodide.globals as unknown as { get(name: string): unknown };
  const run = main.get('run') as HarnessRun;
  const harnessVersion = main.get('VERSION') as string;
  removeNetwork();
  reply({ type: 'ready', harness_version: harnessVersion, pyodide_version: pyodide.version });
  return { run };
}

const started = start();
started.catch((error: unknown) => {
  reply({ type: 'load-failed', message: error instanceof Error ? error.message : String(error) });
});

scope.onmessage = (event) => {
  const request = JSON.stringify(event.data.request);
  void started.then(({ run }) => {
    try {
      const result = run(request, (eventJson) => {
        const parsed = JSON.parse(eventJson) as
          | { event: 'loaded'; stdout: string }
          | { event: 'case'; case: Extract<WorkerReply, { type: 'case' }>['case'] };
        reply(
          parsed.event === 'loaded'
            ? { type: 'loaded', stdout: parsed.stdout }
            : { type: 'case', case: parsed.case },
        );
      });
      reply({
        type: 'done',
        result: JSON.parse(result) as Extract<WorkerReply, { type: 'done' }>['result'],
      });
    } catch (error) {
      reply({ type: 'failed', message: error instanceof Error ? error.message : String(error) });
    }
  });
};
