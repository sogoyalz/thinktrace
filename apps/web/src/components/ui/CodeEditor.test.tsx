import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import type { MonacoApi } from '../../lib/monaco/load.ts';
import { usePreferences } from '../../stores/preferences.ts';
import { axeViolations } from '../../test/axe.ts';
import { CodeEditor } from './CodeEditor.tsx';

function Editor({
  loader,
  onBlur,
}: {
  readonly loader: (() => Promise<MonacoApi>) | null;
  readonly onBlur?: () => void;
}) {
  const [code, setCode] = useState('def solve():\n    pass\n');
  return (
    <div>
      <CodeEditor
        label="Your solution"
        value={code}
        onChange={setCode}
        loader={loader}
        {...(onBlur ? { onBlur } : {})}
      />
      <output aria-label="Saved code">{code}</output>
    </div>
  );
}

/** Just enough of Monaco to see what the wrapper asks of it. */
function fakeMonaco() {
  let listener: () => void = () => undefined;
  let blurListener: () => void = () => undefined;
  let value = '';
  const editor = {
    getValue: () => value,
    setValue: vi.fn((next: string) => {
      value = next;
    }),
    onDidChangeModelContent: (callback: () => void) => {
      listener = callback;
    },
    onDidBlurEditorText: (callback: () => void) => {
      blurListener = callback;
    },
    updateOptions: vi.fn(),
    dispose: vi.fn(),
    getModel: () => ({ getPositionAt: (offset: number) => ({ offset }) }),
    setPosition: vi.fn(),
    focus: vi.fn(),
  };
  const create = vi.fn((_host: HTMLElement, options: { value: string }) => {
    value = options.value;
    return editor;
  });
  const defineTheme = vi.fn();
  const setTheme = vi.fn();
  const api = {
    editor: { create, defineTheme, setTheme },
  } as unknown as MonacoApi;
  const typeInEditor = (next: string) => {
    value = next;
    listener();
  };
  const leaveEditor = () => {
    blurListener();
  };
  return { api, create, defineTheme, setTheme, editor, typeInEditor, leaveEditor };
}

describe('CodeEditor', () => {
  it('reads the light colours again when the page was dark at first', async () => {
    usePreferences.setState({ theme: 'dark' });
    try {
      const monaco = fakeMonaco();
      render(<Editor loader={() => Promise.resolve(monaco.api)} />);
      await waitFor(() => {
        expect(monaco.setTheme).toHaveBeenLastCalledWith('vs-dark');
      });
      monaco.defineTheme.mockClear();
      act(() => {
        usePreferences.setState({ theme: 'light' });
      });
      await waitFor(() => {
        expect(monaco.setTheme).toHaveBeenLastCalledWith('thinktrace');
      });
      expect(monaco.defineTheme).toHaveBeenCalledWith('thinktrace', expect.anything());
    } finally {
      usePreferences.setState({ theme: 'system' });
    }
  });

  it('falls back to a labelled text area', async () => {
    const user = userEvent.setup();
    const { container } = render(<Editor loader={null} />);
    const box = screen.getByRole('textbox', { name: 'Your solution' });
    expect(box).toHaveAccessibleDescription(/Plain text editor/);
    await user.clear(box);
    await user.type(box, 'x = 1');
    expect(screen.getByRole('status', { name: 'Saved code' })).toHaveTextContent('x = 1');
    expect(await axeViolations(container)).toEqual([]);
  });

  it('lets people type while the editor loads, and if it fails to load', async () => {
    let fail: (reason: unknown) => void = () => undefined;
    render(<Editor loader={() => new Promise<MonacoApi>((_resolve, reject) => (fail = reject))} />);
    expect(screen.getByRole('textbox', { name: 'Your solution' })).toHaveAccessibleDescription(
      /Loading the code editor/,
    );
    fail(new Error('chunk failed'));
    await waitFor(() => {
      expect(screen.getByRole('textbox')).toHaveAccessibleDescription(/Plain text editor/);
    });
  });

  it('creates the editor with the label, value and a keyboard hint, and passes edits back', async () => {
    const monaco = fakeMonaco();
    const onBlur = vi.fn();
    const { unmount } = render(
      <Editor loader={() => Promise.resolve(monaco.api)} onBlur={onBlur} />,
    );
    await waitFor(() => {
      expect(monaco.create).toHaveBeenCalledOnce();
    });
    const options = monaco.create.mock.calls[0]?.[1] as Record<string, unknown>;
    expect(options).toMatchObject({
      value: 'def solve():\n    pass\n',
      language: 'python',
      readOnly: false,
      quickSuggestions: false,
      fontSize: 15,
      lineHeight: 22,
    });
    expect(options.ariaLabel).toMatch(/^Your solution\. Tab indents\..*Ctrl\+M/);
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
    expect(screen.getByText(/press Ctrl\+M/)).toBeInTheDocument();

    monaco.typeInEditor('print("hi")');
    await waitFor(() => {
      expect(screen.getByRole('status', { name: 'Saved code' })).toHaveTextContent('print("hi")');
    });
    monaco.leaveEditor();
    expect(onBlur).toHaveBeenCalledOnce();
    unmount();
    expect(monaco.editor.dispose).toHaveBeenCalled();
  });

  it('gives the editor whole colours, which the build shortens', async () => {
    document.documentElement.style.setProperty('--tt-surface', '#fff');
    document.documentElement.style.setProperty('--tt-ink', '#14213d');
    const monaco = fakeMonaco();
    render(<Editor loader={() => Promise.resolve(monaco.api)} />);
    await waitFor(() => {
      expect(monaco.defineTheme).toHaveBeenCalled();
    });
    const [, theme] = monaco.defineTheme.mock.calls[0] as [string, { colors: object }];
    expect(theme.colors).toMatchObject({
      'editor.background': '#ffffff',
      'editor.foreground': '#14213d',
    });
    for (const colour of Object.values(theme.colors)) expect(colour).toMatch(/^#[0-9a-f]{6}$/i);
    document.documentElement.removeAttribute('style');
  });

  it('moves someone typing while the editor loads into the editor, at the same place', async () => {
    const monaco = fakeMonaco();
    let ready: (api: MonacoApi) => void = () => undefined;
    const user = userEvent.setup();
    render(<Editor loader={() => new Promise<MonacoApi>((resolve) => (ready = resolve))} />);
    const box = screen.getByRole('textbox', { name: 'Your solution' });
    await user.click(box);
    await user.keyboard('{Control>}{End}{/Control}x');
    expect(box).toHaveFocus();
    ready(monaco.api);
    await waitFor(() => {
      expect(monaco.editor.focus).toHaveBeenCalledOnce();
    });
    expect(monaco.create.mock.calls[0]?.[1]).toMatchObject({ value: 'def solve():\n    pass\nx' });
    expect(monaco.editor.setPosition).toHaveBeenCalledExactlyOnceWith({ offset: 23 });
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
  });

  it('leaves the focus alone when nobody was typing while the editor loaded', async () => {
    const monaco = fakeMonaco();
    render(<Editor loader={() => Promise.resolve(monaco.api)} />);
    await waitFor(() => {
      expect(monaco.create).toHaveBeenCalledOnce();
    });
    expect(monaco.editor.focus).not.toHaveBeenCalled();
  });

  it('keeps keys typed while the page catches up, and still takes code from the page', async () => {
    const monaco = fakeMonaco();
    const onChange = vi.fn();
    const loader = () => Promise.resolve(monaco.api);
    const show = (value: string) => (
      <CodeEditor label="Your solution" value={value} onChange={onChange} loader={loader} />
    );
    const { rerender } = render(show('a'));
    await waitFor(() => {
      expect(monaco.create).toHaveBeenCalledOnce();
    });

    // Two keys, and the page shows the first only after the second was typed.
    monaco.typeInEditor('ab');
    monaco.typeInEditor('abc');
    expect(onChange.mock.calls).toEqual([['ab'], ['abc']]);
    rerender(show('ab'));
    rerender(show('abc'));
    expect(monaco.editor.setValue).not.toHaveBeenCalled();
    expect(monaco.editor.getValue()).toBe('abc');

    // New code from the page (another problem, a reset) replaces what is there.
    rerender(show('x = 1'));
    expect(monaco.editor.setValue).toHaveBeenCalledExactlyOnceWith('x = 1');
    expect(monaco.editor.getValue()).toBe('x = 1');
    expect(onChange).toHaveBeenCalledTimes(2);
  });
});
