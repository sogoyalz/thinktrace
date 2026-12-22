/**
 * Events waiting to reach the server, kept on this device (IndexedDB, through Dexie) so that a
 * reload, a crash or a lost connection does not lose work. A row is removed once the server has
 * stored its event. If IndexedDB cannot be opened (some private-browsing modes), the outbox
 * falls back to memory and says so: work then survives a lost connection but not a reload.
 */
import Dexie, { type Table } from 'dexie';
import type { SessionEvent } from '../../../lib/contracts/sessionEvents.ts';

export interface OutboxRow {
  readonly session_id: string;
  readonly seq: number;
  readonly event: SessionEvent;
}

/** The newest event made for a session on this device, kept after its row is uploaded. */
export interface SessionMark {
  readonly session_id: string;
  /** Whose session it is. Missing in marks made before this was kept. */
  readonly user_id?: string;
  readonly last_seq: number;
  readonly last_t_ms: number;
  /** Date.now() when that event was made: only to say how long the page was closed. */
  readonly wall_ms: number;
}

export interface Outbox {
  /** False when events are only in memory and would not survive a reload. */
  readonly persistent: boolean;
  /** Store an event and move the session's mark to it, together. */
  add(row: OutboxRow, wallMs: number, userId?: string): Promise<void>;
  /** The session's waiting events, oldest first. */
  pending(sessionId: string): Promise<OutboxRow[]>;
  mark(sessionId: string): Promise<SessionMark | undefined>;
  /** Forget events the server has stored. */
  remove(sessionId: string, seqs: readonly number[]): Promise<void>;
  /**
   * Put `row` in the place of events that cannot be saved, and move the session's mark back (or
   * forward) to `lastSeq`, together.
   */
  leaveOut(row: OutboxRow, seqs: readonly number[], lastSeq: number): Promise<void>;
  /** Forget everything about a session: after it finishes, or is deleted. */
  clear(sessionId: string): Promise<void>;
  /** Sessions with waiting events, apart from other people's. */
  unsent(userId: string): Promise<string[]>;
  /** Sessions on this device that are known to belong to someone else. */
  sessionsOfOthers(userId: string): Promise<string[]>;
  /** Forget everything apart from these sessions. */
  clearAllBut(sessionIds: readonly string[]): Promise<void>;
}

/** The sessions in `marks` that someone other than `userId` practised. */
function ofOthers(marks: readonly SessionMark[], userId: string): string[] {
  return marks.flatMap((mark) =>
    mark.user_id !== undefined && mark.user_id !== userId ? [mark.session_id] : [],
  );
}

type OutboxDatabase = Dexie & {
  events: Table<OutboxRow, [string, number]>;
  marks: Table<SessionMark, string>;
};

export const OUTBOX_NAME = 'thinktrace-outbox';

class IndexedDbOutbox implements Outbox {
  readonly persistent = true;
  readonly #db: OutboxDatabase;

  constructor(db: OutboxDatabase) {
    this.#db = db;
  }

  async add(row: OutboxRow, wallMs: number, userId?: string): Promise<void> {
    const db = this.#db;
    await db.transaction('rw', db.events, db.marks, async () => {
      await db.events.add(row);
      await db.marks.put({
        session_id: row.session_id,
        ...(userId === undefined ? {} : { user_id: userId }),
        last_seq: row.seq,
        last_t_ms: row.event.t_ms,
        wall_ms: wallMs,
      });
    });
  }

  pending(sessionId: string): Promise<OutboxRow[]> {
    return this.#db.events
      .where('[session_id+seq]')
      .between([sessionId, Dexie.minKey], [sessionId, Dexie.maxKey])
      .toArray();
  }

  mark(sessionId: string): Promise<SessionMark | undefined> {
    return this.#db.marks.get(sessionId);
  }

  async remove(sessionId: string, seqs: readonly number[]): Promise<void> {
    await this.#db.events.bulkDelete(seqs.map((seq): [string, number] => [sessionId, seq]));
  }

  async leaveOut(row: OutboxRow, seqs: readonly number[], lastSeq: number): Promise<void> {
    const db = this.#db;
    await db.transaction('rw', db.events, db.marks, async () => {
      await db.events.bulkDelete(seqs.map((seq): [string, number] => [row.session_id, seq]));
      await db.events.put(row);
      await db.marks.update(row.session_id, { last_seq: lastSeq });
    });
  }

  async clear(sessionId: string): Promise<void> {
    const db = this.#db;
    await db.transaction('rw', db.events, db.marks, async () => {
      await db.events
        .where('[session_id+seq]')
        .between([sessionId, Dexie.minKey], [sessionId, Dexie.maxKey])
        .delete();
      await db.marks.delete(sessionId);
    });
  }

  async #sessions(): Promise<string[]> {
    const ids = new Set<string>();
    await this.#db.events.toCollection().eachPrimaryKey(([sessionId]) => ids.add(sessionId));
    return [...ids];
  }

  async sessionsOfOthers(userId: string): Promise<string[]> {
    return ofOthers(await this.#db.marks.toArray(), userId);
  }

  async unsent(userId: string): Promise<string[]> {
    const theirs = new Set(await this.sessionsOfOthers(userId));
    return (await this.#sessions()).filter((id) => !theirs.has(id));
  }

  async clearAllBut(sessionIds: readonly string[]): Promise<void> {
    const marked = await this.#db.marks.toArray();
    for (const id of new Set([
      ...marked.map((mark) => mark.session_id),
      ...(await this.#sessions()),
    ])) {
      if (!sessionIds.includes(id)) await this.clear(id);
    }
  }
}

export class MemoryOutbox implements Outbox {
  readonly persistent = false;
  readonly #rows = new Map<string, Map<number, OutboxRow>>();
  readonly #marks = new Map<string, SessionMark>();

  add(row: OutboxRow, wallMs: number, userId?: string): Promise<void> {
    const rows = this.#rows.get(row.session_id) ?? new Map<number, OutboxRow>();
    if (rows.has(row.seq))
      return Promise.reject(new Error(`Event ${String(row.seq)} is already waiting.`));
    rows.set(row.seq, row);
    this.#rows.set(row.session_id, rows);
    this.#marks.set(row.session_id, {
      session_id: row.session_id,
      ...(userId === undefined ? {} : { user_id: userId }),
      last_seq: row.seq,
      last_t_ms: row.event.t_ms,
      wall_ms: wallMs,
    });
    return Promise.resolve();
  }

  pending(sessionId: string): Promise<OutboxRow[]> {
    const rows = [...(this.#rows.get(sessionId)?.values() ?? [])];
    return Promise.resolve(rows.sort((a, b) => a.seq - b.seq));
  }

  mark(sessionId: string): Promise<SessionMark | undefined> {
    return Promise.resolve(this.#marks.get(sessionId));
  }

  remove(sessionId: string, seqs: readonly number[]): Promise<void> {
    const rows = this.#rows.get(sessionId);
    for (const seq of seqs) rows?.delete(seq);
    return Promise.resolve();
  }

  async leaveOut(row: OutboxRow, seqs: readonly number[], lastSeq: number): Promise<void> {
    await this.remove(row.session_id, seqs);
    const rows = this.#rows.get(row.session_id) ?? new Map<number, OutboxRow>();
    rows.set(row.seq, row);
    this.#rows.set(row.session_id, rows);
    const mark = this.#marks.get(row.session_id);
    if (mark !== undefined) this.#marks.set(row.session_id, { ...mark, last_seq: lastSeq });
  }

  clear(sessionId: string): Promise<void> {
    this.#rows.delete(sessionId);
    this.#marks.delete(sessionId);
    return Promise.resolve();
  }

  sessionsOfOthers(userId: string): Promise<string[]> {
    return Promise.resolve(ofOthers([...this.#marks.values()], userId));
  }

  async unsent(userId: string): Promise<string[]> {
    const theirs = new Set(await this.sessionsOfOthers(userId));
    return [...this.#rows].flatMap(([id, rows]) => (rows.size > 0 && !theirs.has(id) ? [id] : []));
  }

  async clearAllBut(sessionIds: readonly string[]): Promise<void> {
    for (const id of new Set([...this.#marks.keys(), ...this.#rows.keys()])) {
      if (!sessionIds.includes(id)) await this.clear(id);
    }
  }
}

/** The device's outbox, or one in memory when IndexedDB is not available. */
export async function openOutbox(name = OUTBOX_NAME): Promise<Outbox> {
  try {
    const db = new Dexie(name) as OutboxDatabase;
    db.version(1).stores({ events: '[session_id+seq]', marks: 'session_id' });
    await db.open();
    return new IndexedDbOutbox(db);
  } catch {
    return new MemoryOutbox();
  }
}

let shared: Promise<Outbox> | null = null;

/** One outbox for the whole page. */
export function deviceOutbox(): Promise<Outbox> {
  shared ??= openOutbox();
  return shared;
}
