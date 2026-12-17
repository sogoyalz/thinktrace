/**
 * Loads the code editor on demand (it is large, so only pages that edit code pay for it).
 * Only the editor core, the editing features listed in features.ts and Python are bundled.
 * Word suggestions and other autocomplete are left out on purpose: interviews rarely offer them.
 */
import EditorWorker from 'monaco-editor/editor/editor.worker.js?worker';

export type MonacoApi = typeof import('monaco-editor/editor/editor.api.js');

let loading: Promise<MonacoApi> | null = null;

export function loadMonaco(): Promise<MonacoApi> {
  loading ??= (async () => {
    self.MonacoEnvironment = {
      getWorker: () => new EditorWorker(),
    };
    const [api] = await Promise.all([
      import('monaco-editor/editor/editor.api.js'),
      import('./features.ts'),
      import('monaco-editor/languages/definitions/python/register.js'),
    ]);
    return api;
  })();
  return loading;
}
