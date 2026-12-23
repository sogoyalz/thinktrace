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
  /** Height in lines of code (ignored with `fill`). */
  readonly lines?: number;
  /** Take the height of the container (a flex column), e.g. a resizable pane. */
  readonly fill?: boolean;
  /** Text size in pixels: the learner's editor font size setting. */
  readonly fontSize?: number;
  /** Focus left the editor. */
  readonly onBlur?: () => void;
  /** Replaceable in tests; defaults to loading Monaco. */
  readonly loader?: Loader | null;
}

const LINE_HEIGHT = 22;
const DEFAULT_FONT_SIZE = 15;
/** Edits remembered while the page catches up; far more than one render ever falls behind. */
const MAX_ECHOES = 200;

function lineHeightFor(fontSize: number): number {
  return Math.round((fontSize * LINE_HEIGHT) / DEFAULT_FONT_SIZE);
}
const TAB_HINT =
  'Tab indents. To leave the editor with the keyboard, press Ctrl+M (Ctrl+Shift+M on a Mac) so that Tab moves focus, then press Tab.';

const defaultLoader: Loader = () =>
  import('../../lib/monaco/load.ts').then((module) => module.loadMonaco());

/** "#fff" as "#ffffff". The build shortens colours, and the editor refuses short ones. */
function fullHex(colour: string): string {
  return colour.replace(/^#([0-9a-f])([0-9a-f])([0-9a-f])$/i, '#$1$1$2$2$3$3');
}

/** The dark one is the editor's own dark theme with the page's colours put into it. */
const EDITOR_THEMES = { light: 'thinktrace', dark: 'vs-dark' } as const;

/**
 * Editor colours from the design tokens, so the editor matches the page. Only the theme the page
 * has now can be read from it.
 */
function defineTheme(monaco: MonacoApi, theme: 'light' | 'dark') {
  const css = getComputedStyle(document.documentElement);
  const read = (name: string, fallback: string) =>
    fullHex(css.getPropertyValue(name).trim() || fallback);
  const dark = theme === 'dark';
  monaco.editor.defineTheme(EDITOR_THEMES[theme], {
    base: dark ? 'vs-dark' : 'vs',
    inherit: true,
    rules: [],
    colors: {
      'editor.background': dark ? read('--tt-sunken', '#070A1C') : read('--tt-surface', '#FFFFFF'),
      'editor.foreground': read('--tt-ink', dark ? '#F0F2FF' : '#0D1230'),
      'editorLineNumber.foreground': read('--tt-graphite', dark ? '#AEB7DE' : '#4A5378'),
      'editorCursor.foreground': read('--tt-pen', dark ? '#A9B8FF' : '#2036D6'),
      'editor.selectionBackground': read('--tt-pen-soft', dark ? '#222B66' : '#E3E8FF'),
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
  fill = false,
  fontSize = DEFAULT_FONT_SIZE,
  onBlur,
  loader = defaultLoader,
}: CodeEditorProps) {
  const labelId = useId();
  const hintId = useId();
  const host = useRef<HTMLDivElement>(null);
  const editorRef = useRef<ReturnType<MonacoApi['editor']['create']> | null>(null);
  // Edits passed up to the page that it has not shown back yet, oldest first. React applies a
  // new value after the screen updates, so by then the learner may have typed more: a value
  // equal to one of these is the page catching up, and setting it would drop the keys typed
  // since and move the cursor to the start.
  const echoes = useRef<string[]>([]);
  const applying = useRef(false);
  const fallback = useRef<HTMLTextAreaElement>(null);
  // Where the learner was typing in the plain text box when the editor took its place.
  const carryOn = useRef<number | null>(null);
  const [status, setStatus] = useState<'loading' | 'ready' | 'fallback'>(
    loader ? 'loading' : 'fallback',
  );
  const theme = useResolvedTheme();
  const currentValue = useEffectEvent(() => value);
  const emitChange = useEffectEvent((next: string) => {
    if (next !== value) onChange(next);
  });
  const emitBlur = useEffectEvent(() => {
    onBlur?.();
  });
  const currentFontSize = useEffectEvent(() => fontSize);

  useEffect(() => {
    if (!loader) return;
    let disposed = false;
    loader()
      .then((monaco) => {
        if (disposed || host.current === null) return;
        defineTheme(monaco, theme);
        const editor = monaco.editor.create(host.current, {
          value: currentValue(),
          language,
          readOnly,
          ariaLabel: `${label}. ${TAB_HINT}`,
          theme: EDITOR_THEMES[theme],
          fontFamily: "'TT Code', ui-monospace, monospace",
          // Recursive draws letters of different widths unless its MONO axis is on.
          fontVariations: "'MONO' 1",
          fontSize: currentFontSize(),
          lineHeight: lineHeightFor(currentFontSize()),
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
          if (applying.current) return;
          const next = editor.getValue();
          echoes.current.push(next);
          if (echoes.current.length > MAX_ECHOES) echoes.current.shift();
          emitChange(next);
        });
        editor.onDidBlurEditorText(() => {
          emitBlur();
        });
        editorRef.current = editor;
        const box = fallback.current;
        if (box !== null && document.activeElement === box) carryOn.current = box.selectionEnd;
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
    if (!editor) return;
    const echo = echoes.current.indexOf(value);
    if (echo !== -1) {
      echoes.current.splice(0, echo + 1);
      return;
    }
    echoes.current = [];
    if (editor.getValue() === value) return;
    applying.current = true;
    try {
      editor.setValue(value);
    } finally {
      applying.current = false;
    }
  }, [value]);

  // Someone typing while the editor loaded keeps typing in it, at the same place.
  useEffect(() => {
    const offset = carryOn.current;
    const editor = editorRef.current;
    if (status !== 'ready' || offset === null || editor === null) return;
    carryOn.current = null;
    const model = editor.getModel();
    if (model) editor.setPosition(model.getPositionAt(offset));
    editor.focus();
  }, [status]);

  useEffect(() => {
    editorRef.current?.updateOptions({ readOnly });
  }, [readOnly]);

  useEffect(() => {
    editorRef.current?.updateOptions({ fontSize, lineHeight: lineHeightFor(fontSize) });
  }, [fontSize]);

  useEffect(() => {
    if (status !== 'ready') return;
    void loader?.().then((monaco) => {
      // Its colours are read from the page, which may have had the other theme until now.
      defineTheme(monaco, theme);
      monaco.editor.setTheme(EDITOR_THEMES[theme]);
    });
  }, [theme, status, loader]);

  const lineHeight = lineHeightFor(fontSize);
  const height = fill ? '100%' : lines * lineHeight + 16;
  return (
    <div className={cx('flex flex-col gap-1.5', fill && 'min-h-0 flex-1')}>
      <span id={labelId} className={LABEL}>
        {label}
      </span>
      <div
        className={cx(
          'overflow-hidden rounded-control border border-edge bg-surface focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-pen',
          fill && 'min-h-0 flex-1',
        )}
      >
        <div ref={host} hidden={status !== 'ready'} style={{ height }} />
        {status !== 'ready' && (
          <textarea
            ref={fallback}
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
            onBlur={() => {
              onBlur?.();
            }}
            className={cx(
              'block w-full bg-surface p-2 font-mono text-ink outline-none',
              fill ? 'resize-none' : 'resize-y',
            )}
            style={{ height, fontSize, lineHeight: `${String(lineHeight)}px` }}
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
