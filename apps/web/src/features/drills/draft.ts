/**
 * What a learner has written and chosen in a drill so far. It is kept in this browser until the
 * answer is saved, like a question's draft.
 */
import { readNote, writeNote } from '../learn/exerciseNotes.ts';
import type { Drill, Finding } from './api.ts';

export interface Draft {
  readonly text: string;
  readonly choice: string | null;
  readonly findings: readonly Finding[];
  /** Their version of the code; null until they change it. */
  readonly code: string | null;
}

export const EMPTY_DRAFT: Draft = { text: '', choice: null, findings: [], code: null };

function key(drill: Pick<Drill, 'module_id' | 'id'>): string {
  return `drill.${drill.module_id}.${drill.id}`;
}

function isFinding(value: unknown): value is Finding {
  if (typeof value !== 'object' || value === null) return false;
  const { kind, comment, line } = value as Record<string, unknown>;
  return (
    typeof kind === 'string' &&
    typeof comment === 'string' &&
    (line == null || typeof line === 'number')
  );
}

export function readDraft(owner: string, drill: Pick<Drill, 'module_id' | 'id'>): Draft {
  const kept = readNote(owner, key(drill));
  if (kept === '') return EMPTY_DRAFT;
  try {
    const { text, choice, findings, code } = JSON.parse(kept) as Record<string, unknown>;
    return {
      text: typeof text === 'string' ? text : '',
      choice: typeof choice === 'string' ? choice : null,
      findings: Array.isArray(findings) ? findings.filter(isFinding) : [],
      code: typeof code === 'string' ? code : null,
    };
  } catch {
    return EMPTY_DRAFT; // Not something this page wrote.
  }
}

/** False when the browser would not keep it. */
export function writeDraft(
  owner: string,
  drill: Pick<Drill, 'module_id' | 'id'>,
  draft: Draft,
): boolean {
  const empty =
    draft.text === '' &&
    draft.choice === null &&
    draft.findings.length === 0 &&
    draft.code === null;
  return writeNote(owner, key(drill), empty ? '' : JSON.stringify(draft));
}
