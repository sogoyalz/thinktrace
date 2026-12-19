/** A code review finding as the learner fills it in, before it is added to their list. */
import type { Finding } from './api.ts';

export const MAX_FINDINGS = 20;

export interface FindingEntry {
  readonly kind: string;
  readonly line: string;
  readonly comment: string;
}

export interface EntryErrors {
  readonly line?: string;
  readonly comment?: string;
}

export function isBlank(entry: FindingEntry): boolean {
  return entry.comment.trim() === '' && entry.line.trim() === '';
}

/** The finding, or what to put right first. `lines` is how many lines the code has. */
export function readEntry(
  entry: FindingEntry,
  lines: number,
): { readonly finding: Finding } | { readonly errors: EntryErrors } {
  const comment = entry.comment.trim();
  const line = entry.line.trim() === '' ? null : Number(entry.line);
  const errors: EntryErrors = {
    ...(line !== null && !(Number.isInteger(line) && line >= 1 && line <= lines)
      ? { line: `Give a line from 1 to ${String(lines)}, or leave it empty.` }
      : {}),
    ...(comment === '' ? { comment: 'Say what you would change.' } : {}),
  };
  return Object.keys(errors).length > 0
    ? { errors }
    : { finding: { kind: entry.kind, line, comment } };
}
