/**
 * The code editor. Monaco loads on demand; until it is ready (or if it fails, or in tests) a
 * plain text area with the same value is shown, so typing never waits on the editor.
 *
 * Tab indents inside the editor. To move focus out with the keyboard, turn on "Tab moves focus"
 * with Ctrl+M (Ctrl+Shift+M on a Mac). The hint below the editor says so, and so does the
 * editor's accessible name.
 */
import { useEffect, useEffectEvent, useId, useRef, useState } from 'react';
import { cx } from '../../lib/cx.ts';
import type { MonacoApi } from '../../lib/monaco/load.ts';
import { useResolvedTheme } from '../../lib/theme.ts';
import { HINT, LABEL } from './styles.ts';

type Loader = () => Promise<MonacoApi>;

interface CodeEditorProps {
  readonly label: string;
  readonly value: string;
  readonly onChange: (value: string) => void;
  readonly language?: 'python' | 'plaintext';
  readonly readOnly?: boolean;
  /** Height in lines of code. */
  readonly lines?: number;
  /** Replaceable in tests; defaults to loading Monaco. */
  readonly loader?: Loader | null;
}

const LINE_HEIGHT = 22;
const TAB_HINT =
  'Tab indents. To leave the editor with the keyboard, press Ctrl+M (Ctrl+Shift+M on a Mac) so that Tab moves focus, then press Tab.';

const defaultLoader: Loader = () =>
  import('../../lib/monaco/load.ts').then((module) => module.loadMonaco());

/** Editor colours from the design tokens, so the editor matches the page in both themes. */
function defineThemes(monaco: MonacoApi) {
  const css = getComputedStyle(document.documentElement);
  const read = (name: string, fallback: string) => css.getPropertyValue(name).trim() || fallback;
  monaco.editor.defineTheme('thinktrace', {
    base: 'vs',
    inherit: true,
    rules: [],
    colors: {
      'editor.background': read('--tt-surface', '#FFFFFF'),
      'editor.foreground': read('--tt-ink', '#14213D'),
      'editorLineNumber.foreground': read('--tt-graphite', '#535C72'),
      'editorCursor.foreground': read('--tt-pen', '#2F45C8'),
      'editor.selectionBackground': read('--tt-pen-soft', '#E6EAFB'),
    },
  });
}

export function CodeEditor({
  label,
  value,
  onChange,
  language = 'python',
  readOnly = false,
  lines = 16,
  loader = defaultLoader,
}: CodeEditorProps) {
  const labelId = useId();
  const hintId = useId();
  const host = useRef<HTMLDivElement>(null);
  const editorRef = useRef<ReturnType<MonacoApi['editor']['create']> | null>(null);
  const [status, setStatus] = useState<'loading' | 'ready' | 'fallback'>(
    loader ? 'loading' : 'fallback',
  );
  const theme = useResolvedTheme();
  const currentValue = useEffectEvent(() => value);
  const emitChange = useEffectEvent((next: string) => {
    if (next !== value) onChange(next);
  });

  useEffect(() => {
    if (!loader) return;
    let disposed = false;
    loader()
      .then((monaco) => {
        if (disposed || host.current === null) return;
        defineThemes(monaco);
        const editor = monaco.editor.create(host.current, {
          value: currentValue(),
          language,
          readOnly,
          ariaLabel: `${label}. ${TAB_HINT}`,
          theme: theme === 'dark' ? 'vs-dark' : 'thinktrace',
          fontFamily: "'TT Code', ui-monospace, monospace",
          fontSize: 15,
          lineHeight: LINE_HEIGHT,
          minimap: { enabled: false },
          scrollBeyondLastLine: false,
          automaticLayout: true,
          tabSize: 4,
          insertSpaces: true,
          quickSuggestions: false,
          suggestOnTriggerCharacters: false,
          wordBasedSuggestions: 'off',
          accessibilitySupport: 'auto',
          padding: { top: 8, bottom: 8 },
        });
        editor.onDidChangeModelContent(() => {
          emitChange(editor.getValue());
        });
        editorRef.current = editor;
        setStatus('ready');
      })
      .catch(() => {
        if (!disposed) setStatus('fallback');
      });
    return () => {
      disposed = true;
      editorRef.current?.dispose();
      editorRef.current = null;
    };
    // The editor is created once; later prop changes are applied by the effects below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loader]);

  useEffect(() => {
    const editor = editorRef.current;
    if (editor && editor.getValue() !== value) editor.setValue(value);
  }, [value]);

  useEffect(() => {
    editorRef.current?.updateOptions({ readOnly });
  }, [readOnly]);

  useEffect(() => {
    if (status !== 'ready') return;
    void loader?.().then((monaco) => {
      monaco.editor.setTheme(theme === 'dark' ? 'vs-dark' : 'thinktrace');
    });
  }, [theme, status, loader]);

  const height = lines * LINE_HEIGHT + 16;
  return (
    <div className="flex flex-col gap-1.5">
      <span id={labelId} className={LABEL}>
        {label}
      </span>
      <div className="overflow-hidden rounded-control border border-edge bg-surface focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-pen">
        <div ref={host} hidden={status !== 'ready'} style={{ height }} />
        {status !== 'ready' && (
          <textarea
            aria-labelledby={labelId}
            aria-describedby={hintId}
            value={value}
            readOnly={readOnly}
            spellCheck={false}
            autoCapitalize="off"
            autoCorrect="off"
            onChange={(event) => {
              onChange(event.target.value);
            }}
            className={cx(
              'block w-full resize-y bg-surface p-2 font-mono text-[15px] leading-[22px] text-ink outline-none',
            )}
            style={{ height }}
          />
        )}
      </div>
      <p id={hintId} className={HINT}>
        {status === 'loading' && 'Loading the code editor. You can start typing now. '}
        {status === 'fallback' && 'Plain text editor. '}
        {status === 'ready' ? TAB_HINT : 'Use spaces to indent.'}
      </p>
    </div>
  );
}
