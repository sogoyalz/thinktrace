/**
 * Recordings on this device (IndexedDB, through Dexie). Sound is written here first, about five
 * seconds at a time, so a reload, a crash or a lost connection loses at most the last few
 * seconds. A part is removed once the server has it, and a recording once the server has all of
 * it. Without IndexedDB (some private-browsing modes) recordings are kept in memory only.
 */
import type { Dexie, Table } from 'dexie';
import type { RecordingMime } from './formats.ts';

export interface StoredRecording {
  readonly id: string;
  /** Whose it is: recordings wait for their owner when someone else signs in on this device. */
  readonly user_id: string;
  readonly mime: RecordingMime;
  readonly segment_no: number;
  /** What it belongs to on the server. Both null: an answer that is not saved yet. */
  readonly session_id: string | null;
  readonly attempt_id: string | null;
  /** The page an unsaved answer belongs to, so it is found again after a reload; '' otherwise. */
  readonly draft_key: string;
  /** Parts made so far, sent or not. */
  readonly chunks: number;
  /** No more parts will be added. */
  readonly closed: boolean;
  /** The server knows about it. */
  readonly started: boolean;
  readonly duration_ms: number;
  /** Date.now() when it was made: only to tidy up old unsaved answers. */
  readonly created_ms: number;
}

export interface StoredChunk {
  readonly recording_id: string;
  readonly idx: number;
  readonly data: ArrayBuffer;
  readonly sha256: string;
}

export interface RecordingStore {
  /** False when recordings are only in memory and would not survive a reload. */
  readonly persistent: boolean;
  add(recording: StoredRecording): Promise<void>;
  get(id: string): Promise<StoredRecording | undefined>;
  /** One learner's recordings, oldest first. */
  list(userId: string): Promise<StoredRecording[]>;
  update(id: string, changes: Partial<Omit<StoredRecording, 'id'>>): Promise<void>;
  /** Store the next part and count it, together. Does nothing if the recording is gone. */
  addChunk(chunk: StoredChunk, durationMs: number): Promise<void>;
  /** The parts still here, in order. */
  chunks(id: string): Promise<StoredChunk[]>;
  /** The oldest part still here: the next one to send. */
  nextChunk(id: string): Promise<StoredChunk | undefined>;
  removeChunk(id: string, idx: number): Promise<void>;
  /** Forget a recording and its sound. */
  remove(id: string): Promise<void>;
}

type RecordingsDatabase = Dexie & {
  recordings: Table<StoredRecording, string>;
  chunks: Table<StoredChunk, [string, number]>;
};

export const RECORDINGS_NAME = 'thinktrace-recordings';

function byAge(a: StoredRecording, b: StoredRecording): number {
  return a.created_ms - b.created_ms || a.segment_no - b.segment_no;
}

class IndexedDbStore implements RecordingStore {
  readonly persistent = true;
  readonly #db: RecordingsDatabase;

  constructor(db: RecordingsDatabase) {
    this.#db = db;
  }

  async add(recording: StoredRecording): Promise<void> {
    await this.#db.recordings.add(recording);
  }

  get(id: string): Promise<StoredRecording | undefined> {
    return this.#db.recordings.get(id);
  }

  async list(userId: string): Promise<StoredRecording[]> {
    return (await this.#db.recordings.where('user_id').equals(userId).toArray()).sort(byAge);
  }

  async update(id: string, changes: Partial<Omit<StoredRecording, 'id'>>): Promise<void> {
    await this.#db.recordings.update(id, changes);
  }

  async addChunk(chunk: StoredChunk, durationMs: number): Promise<void> {
    const db = this.#db;
    await db.transaction('rw', db.recordings, db.chunks, async () => {
      const recording = await db.recordings.get(chunk.recording_id);
      if (recording === undefined) return;
      await db.chunks.add(chunk);
      await db.recordings.put({ ...recording, chunks: chunk.idx + 1, duration_ms: durationMs });
    });
  }

  #range(id: string) {
    return this.#db.chunks
      .where('[recording_id+idx]')
      .between([id, 0], [id, Number.MAX_SAFE_INTEGER]);
  }

  chunks(id: string): Promise<StoredChunk[]> {
    return this.#range(id).toArray();
  }

  nextChunk(id: string): Promise<StoredChunk | undefined> {
    return this.#range(id).first();
  }

  async removeChunk(id: string, idx: number): Promise<void> {
    await this.#db.chunks.delete([id, idx]);
  }

  async remove(id: string): Promise<void> {
    const db = this.#db;
    await db.transaction('rw', db.recordings, db.chunks, async () => {
      await this.#range(id).delete();
      await db.recordings.delete(id);
    });
  }
}

export class MemoryStore implements RecordingStore {
  readonly persistent = false;
  readonly #recordings = new Map<string, StoredRecording>();
  readonly #chunks = new Map<string, StoredChunk[]>();

  add(recording: StoredRecording): Promise<void> {
    this.#recordings.set(recording.id, recording);
    this.#chunks.set(recording.id, []);
    return Promise.resolve();
  }

  get(id: string): Promise<StoredRecording | undefined> {
    return Promise.resolve(this.#recordings.get(id));
  }

  list(userId: string): Promise<StoredRecording[]> {
    const all = [...this.#recordings.values()].filter((item) => item.user_id === userId);
    return Promise.resolve(all.sort(byAge));
  }

  update(id: string, changes: Partial<Omit<StoredRecording, 'id'>>): Promise<void> {
    const recording = this.#recordings.get(id);
    if (recording !== undefined) this.#recordings.set(id, { ...recording, ...changes });
    return Promise.resolve();
  }

  addChunk(chunk: StoredChunk, durationMs: number): Promise<void> {
    this.#chunks.get(chunk.recording_id)?.push(chunk);
    return this.update(chunk.recording_id, { chunks: chunk.idx + 1, duration_ms: durationMs });
  }

  chunks(id: string): Promise<StoredChunk[]> {
    return Promise.resolve([...(this.#chunks.get(id) ?? [])]);
  }

  nextChunk(id: string): Promise<StoredChunk | undefined> {
    return Promise.resolve(this.#chunks.get(id)?.[0]);
  }

  removeChunk(id: string, idx: number): Promise<void> {
    const left = (this.#chunks.get(id) ?? []).filter((chunk) => chunk.idx !== idx);
    if (this.#chunks.has(id)) this.#chunks.set(id, left);
    return Promise.resolve();
  }

  remove(id: string): Promise<void> {
    this.#recordings.delete(id);
    this.#chunks.delete(id);
    return Promise.resolve();
  }
}

/** The device's recordings, or a store in memory when IndexedDB is not available. */
export async function openRecordings(name = RECORDINGS_NAME): Promise<RecordingStore> {
  try {
    // Loaded here, not with the page: it is large, and the words of the page come first.
    const { Dexie } = await import('dexie');
    const db = new Dexie(name) as RecordingsDatabase;
    db.version(1).stores({ recordings: 'id, user_id', chunks: '[recording_id+idx]' });
    await db.open();
    return new IndexedDbStore(db);
  } catch {
    return new MemoryStore();
  }
}

let shared: Promise<RecordingStore> | null = null;

/** One store for the whole page. */
export function deviceRecordings(): Promise<RecordingStore> {
  shared ??= openRecordings();
  return shared;
}
