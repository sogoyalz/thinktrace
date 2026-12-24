/** Addresses and titles of drills. A set to work through is kept in the address, as it is for questions. */
import type { DrillPlace } from './api.ts';

/**
 * How the address names a drill. Consistency drills go by number, because their ids say whether
 * the code is the buggy or the fixed version, which is the answer.
 */
export function drillRef(moduleId: string, { id, position }: DrillPlace): string {
  return moduleId === 'consistency' ? String(position + 1) : id;
}

/** In these somebody is speaking, and what they say may be wrong. */
const SAID = ['interruptions', 'pressure', 'consistency'];

/** The title as it is shown: in quotation marks when it is somebody's words and not ours. */
export function drillTitle(moduleId: string, title: string): string {
  return SAID.includes(moduleId) ? `“${title}”` : title;
}

export function drillPath(moduleId: string, ref: string, set: readonly string[] = []): string {
  const path = `/drills/${moduleId}/${ref}`;
  return set.length === 0 ? path : `${path}?set=${set.join(',')}`;
}
