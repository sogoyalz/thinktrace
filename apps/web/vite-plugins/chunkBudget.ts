/**
 * Warns when a built chunk grows past its budget. The code editor (Monaco) is large and loads
 * only on the pages that edit code, so its chunks get their own, larger budget; every other
 * chunk keeps Vite's usual 500 kB, so growth in the app's own code still shows.
 */
import type { Plugin } from 'vite';

const KB = 1000;
export const APP_BUDGET = 500 * KB;
export const EDITOR_BUDGET = 2500 * KB;

/** A chunk counts as the editor's when nearly all of its code comes from monaco-editor. */
function isEditorChunk(modules: Record<string, { renderedLength: number }>): boolean {
  let editor = 0;
  let total = 0;
  for (const [id, module] of Object.entries(modules)) {
    total += module.renderedLength;
    if (id.includes('/node_modules/') && id.includes('monaco-editor')) {
      editor += module.renderedLength;
    }
  }
  return total > 0 && editor / total >= 0.9;
}

export function chunkBudget(): Plugin {
  return {
    name: 'thinktrace-chunk-budget',
    apply: 'build',
    generateBundle(_options, bundle) {
      for (const chunk of Object.values(bundle)) {
        if (chunk.type !== 'chunk') continue;
        const budget = isEditorChunk(chunk.modules) ? EDITOR_BUDGET : APP_BUDGET;
        const size = Buffer.byteLength(chunk.code);
        if (size > budget) {
          this.warn(
            `${chunk.fileName} is ${String(Math.round(size / KB))} kB, over its budget of ${String(budget / KB)} kB.`,
          );
        }
      }
    },
  };
}
