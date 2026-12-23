/** What both the numbers and the lists of the front page ask for, so that it is asked once. */
import type { ModuleSummary } from '../questions/api.ts';

export const everyModule = () => true;

/** The first page of the problem list, which the list itself then shows without asking again. */
export const ALL_PROBLEMS = { topic: null, difficulty: null, mode: null, q: '', page: 1 } as const;

export const count = (modules: readonly ModuleSummary[]) =>
  modules.reduce((sum, module) => sum + module.item_count, 0);
