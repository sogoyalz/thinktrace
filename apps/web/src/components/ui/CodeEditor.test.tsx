import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import type { MonacoApi } from '../../lib/monaco/load.ts';
import { axeViolations } from '../../test/axe.ts';
import { CodeEditor } from './CodeEditor.tsx';

function Editor({ loader }: { readonly loader: (() => Promise<MonacoApi>) | null }) {
  const [code, setCode] = useState('def solve():\n    pass\n');
  return (
    <div>
      <CodeEditor label="Your solution" value={code} onChange={setCode} loader={loader} />
      <output aria-label="Saved code">{code}</output>
    </div>
  );
}

/** Just enough of Monaco to see what the wrapper asks of it. */
function fakeMonaco() {
  let listener: () => void = () => undefined;
  let value = '';
  const editor = {
    getValue: () => value,
    setValue: vi.fn((next: string) => {
      value = next;
    }),
    onDidChangeModelContent: (callback: () => void) => {
      listener = callback;
    },
    updateOptions: vi.fn(),
    dispose: vi.fn(),
  };
  const create = vi.fn((_host: HTMLElement, options: { value: string }) => {
    value = options.value;
    return editor;
  });
  const api = {
    editor: { create, defineTheme: vi.fn(), setTheme: vi.fn() },
  } as unknown as MonacoApi;
  const typeInEditor = (next: string) => {
    value = next;
    listener();
  };
  return { api, create, editor, typeInEditor };
}

describe('CodeEditor', () => {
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
    const { unmount } = render(<Editor loader={() => Promise.resolve(monaco.api)} />);
    await waitFor(() => {
      expect(monaco.create).toHaveBeenCalledOnce();
    });
    const options = monaco.create.mock.calls[0]?.[1] as Record<string, unknown>;
    expect(options).toMatchObject({
      value: 'def solve():\n    pass\n',
      language: 'python',
      readOnly: false,
      quickSuggestions: false,
    });
    expect(options.ariaLabel).toMatch(/^Your solution\. Tab indents\..*Ctrl\+M/);
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
    expect(screen.getByText(/press Ctrl\+M/)).toBeInTheDocument();

    monaco.typeInEditor('print("hi")');
    await waitFor(() => {
      expect(screen.getByRole('status', { name: 'Saved code' })).toHaveTextContent('print("hi")');
    });
    unmount();
    expect(monaco.editor.dispose).toHaveBeenCalled();
  });
});
