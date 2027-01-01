/**
 * The last edits not saved yet, copied synchronously when the page is hidden or closed.
 *
 * Saving to the outbox (IndexedDB) is asynchronous, and a write started while the page unloads
 * can be cut off, so code typed in the moment before a reload could be lost. localStorage is
 * written at once, so the recorder copies unsaved edits there on the way out (keepDraft) and
 * records them when the session next opens. Each copy says what it was typed on top of (the
 * saved code revision, the saved note text), so a copy older than what was saved is ignored. An
 * edit that was being saved at that moment may or may not get through, so the copy names it too.
 *
 * Like the outbox, the copy stays on this device until it is recorded, the session finishes or
 * is deleted, or the learner signs out (features/account/deviceData.ts).
 */

export interface Draft {
  /** Session time when the copy was taken: the session carries on from here after a reload. */
  readonly t_ms?: number;
  /** The code, and the saved revision it was typed on top of. */
  readonly code?: CodeDraft;
  /** Notes by id, each with the saved text it was typed on top of. */
  readonly notes?: Readonly<Record<string, NoteDraft>>;
}

interface CodeDraft {
  readonly source: string;
  readonly base: number;
  /** The code that was being saved as the revision after `base`. */
  readonly storing?: string;
}

interface NoteDraft {
  readonly text: string;
  readonly base: string;
  /** The text that was being saved over `base`. */
  readonly storing?: string;
}

export interface DraftStore {
  read: (sessionId: string) => Draft | null;
  write: (sessionId: string, draft: Draft) => void;
  clear: (sessionId: string) => void;
}

interface BrowserDrafts extends DraftStore {
  /** Sessions with a copy that holds code or notes; with `all`, every session with a copy. */
  list: (all?: boolean) => string[];
}

const PREFIX = 'thinktrace-draft:';

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/** What was being saved when the copy was taken, if it is there. */
function storingIn({ storing }: Record<string, unknown>): { storing?: string } {
  return typeof storing === 'string' ? { storing } : {};
}

/** A stored draft, or null when it is missing or not in the expected shape. */
export function parseDraft(text: string | null): Draft | null {
  if (text === null) return null;
  let value: unknown;
  try {
    value = JSON.parse(text);
  } catch {
    return null;
  }
  if (!isRecord(value)) return null;
  const draft: {
    t_ms?: number;
    code?: NonNullable<Draft['code']>;
    notes?: Record<string, NoteDraft>;
  } = {};
  const { t_ms, code, notes } = value;
  if (typeof t_ms === 'number' && Number.isFinite(t_ms) && t_ms >= 0) draft.t_ms = t_ms;
  if (isRecord(code) && typeof code.source === 'string' && typeof code.base === 'number') {
    draft.code = { source: code.source, base: code.base, ...storingIn(code) };
  }
  if (isRecord(notes)) {
    const kept: Record<string, NoteDraft> = {};
    for (const [id, note] of Object.entries(notes)) {
      if (isRecord(note) && typeof note.text === 'string' && typeof note.base === 'string') {
        kept[id] = { text: note.text, base: note.base, ...storingIn(note) };
      }
    }
    if (Object.keys(kept).length > 0) draft.notes = kept;
  }
  return draft.code === undefined && draft.notes === undefined && draft.t_ms === undefined
    ? null
    : draft;
}

function storage(): Storage | null {
  try {
    return globalThis.localStorage;
  } catch {
    return null; // Storage turned off for this site.
  }
}

/** Drafts in localStorage. Every call ignores storage that is missing or full. */
export const browserDrafts: BrowserDrafts = {
  list: (all = false) => {
    try {
      const ids = Object.keys(storage() ?? {}).flatMap((key) =>
        key.startsWith(PREFIX) ? [key.slice(PREFIX.length)] : [],
      );
      if (all) return ids;
      return ids.filter((id) => {
        const draft = browserDrafts.read(id);
        return draft?.code !== undefined || draft?.notes !== undefined;
      });
    } catch {
      return [];
    }
  },
  read: (sessionId) => {
    try {
      return parseDraft(storage()?.getItem(PREFIX + sessionId) ?? null);
    } catch {
      return null;
    }
  },
  write: (sessionId, draft) => {
    try {
      storage()?.setItem(PREFIX + sessionId, JSON.stringify(draft));
    } catch {
      // Full or turned off: the asynchronous save still runs.
    }
  },
  clear: (sessionId) => {
    try {
      storage()?.removeItem(PREFIX + sessionId);
    } catch {
      // Nothing to do.
    }
  },
};

/** Drafts in memory, for tests. */
export class MemoryDrafts implements DraftStore {
  readonly #drafts = new Map<string, string>();

  read = (sessionId: string): Draft | null => parseDraft(this.#drafts.get(sessionId) ?? null);

  write = (sessionId: string, draft: Draft): void => {
    this.#drafts.set(sessionId, JSON.stringify(draft));
  };

  clear = (sessionId: string): void => {
    this.#drafts.delete(sessionId);
  };
}
