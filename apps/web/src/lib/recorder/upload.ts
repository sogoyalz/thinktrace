/**
 * Sends the recordings kept on this device to the server, in the background and on any page:
 * start the recording there, send its parts in order, then say how many there are. Every request
 * can safely be repeated. A lost connection or a busy server is tried again after a growing
 * pause, and at once when the browser is back online. A refusal that waiting cannot fix (no space
 * left, no consent) holds that recording on the device until the learner acts; the others go on.
 *
 * It also looks after what is left from before: a recording cut off by a reload or a crash is
 * closed, so that what was kept of it is sent, and unsaved answers are forgotten after a week.
 */
import { isApiError, isRetryable, messageFor } from '../api/errors.ts';
import type { RecordingMime } from './formats.ts';
import { isLive, isLiveHere } from './locks.ts';
import type { RecordingStore, StoredChunk, StoredRecording } from './store.ts';

export interface RecordingApi {
  start(recording: {
    readonly id: string;
    readonly session_id: string | null;
    readonly attempt_id: string | null;
    readonly segment_no: number;
    readonly mime: RecordingMime;
  }): Promise<unknown>;
  putChunk(id: string, idx: number, data: ArrayBuffer, sha256: string): Promise<unknown>;
  finalize(id: string, chunks: number): Promise<unknown>;
}

/** A recording on this device that the server does not have all of yet. */
export interface PendingRecording {
  readonly id: string;
  readonly session_id: string | null;
  readonly attempt_id: string | null;
  /** It is still being recorded. */
  readonly live: boolean;
  /** Why the server refused it; null while nothing is wrong. */
  readonly refused: string | null;
}

export interface UploadSnapshot {
  readonly pending: readonly PendingRecording[];
  /** The connection or the server is down; it will be tried again. */
  readonly waiting: boolean;
}

export interface RecordingUploaderOptions {
  readonly store: () => Promise<RecordingStore>;
  readonly api: RecordingApi;
  readonly baseBackoffMs?: number;
  readonly maxBackoffMs?: number;
  readonly random?: () => number;
}

export type ChunkListener = (
  recording: StoredRecording,
  chunk: Pick<StoredChunk, 'idx' | 'sha256'> & { readonly bytes: number },
) => void;
export type DoneListener = (recording: StoredRecording) => void;

export const DRAFT_LIFE_MS = 7 * 24 * 60 * 60 * 1000;
const NOTHING: UploadSnapshot = { pending: [], waiting: false };
/** What the recording belonged to is gone from the server, so the recording goes as well. */
const GONE = new Set(['session_not_found', 'attempt_not_found', 'recording_not_found']);

function hasOwner(recording: StoredRecording): boolean {
  return recording.session_id !== null || recording.attempt_id !== null;
}

export class RecordingUploader {
  readonly #options: RecordingUploaderOptions;
  readonly #refused = new Map<string, string>();
  readonly #changed = new Set<() => void>();
  readonly #onChunk = new Set<ChunkListener>();
  readonly #onDone = new Set<DoneListener>();
  #user: string | null = null;
  #snapshot = NOTHING;
  #running = false;
  #again = false;
  #attempt = 0;
  #wakeUp: (() => void) | null = null;

  constructor(options: RecordingUploaderOptions) {
    this.#options = options;
    globalThis.addEventListener('online', () => {
      this.#wakeUp?.();
    });
  }

  /** Whose recordings to send; null when nobody is signed in. */
  setUser(userId: string | null): void {
    if (this.#user === userId) return;
    this.#user = userId;
    this.#refused.clear();
    this.#show(NOTHING);
    this.#wakeUp?.();
    this.wake();
  }

  /** Something changed on this device: look for work. Does not cut a pause short. */
  wake(): void {
    this.#again = true;
    if (!this.#running) void this.#run();
  }

  /** The learner asked to try again. */
  retry(): void {
    this.#refused.clear();
    this.#attempt = 0;
    this.#wakeUp?.();
    this.wake();
  }

  /** Forget a recording kept on this device. */
  async discard(id: string): Promise<void> {
    await (await this.#options.store()).remove(id);
    this.#refused.delete(id);
    this.wake();
  }

  /** Forget everything kept for a session that was deleted. */
  async forgetSession(sessionId: string): Promise<void> {
    if (this.#user === null) return;
    const store = await this.#options.store();
    for (const recording of await store.list(this.#user)) {
      if (recording.session_id === sessionId) await store.remove(recording.id);
    }
    this.wake();
  }

  readonly snapshot = (): UploadSnapshot => this.#snapshot;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.#changed.add(listener);
    return () => this.#changed.delete(listener);
  };

  /** Called when the server has stored a part. */
  onChunk(listener: ChunkListener): () => void {
    this.#onChunk.add(listener);
    return () => this.#onChunk.delete(listener);
  }

  /** Called when the server has all of a recording. */
  onDone(listener: DoneListener): () => void {
    this.#onDone.add(listener);
    return () => this.#onDone.delete(listener);
  }

  #show(next: UploadSnapshot): void {
    if (JSON.stringify(next) === JSON.stringify(this.#snapshot)) return;
    this.#snapshot = next;
    for (const listener of this.#changed) listener();
  }

  async #refresh(store: RecordingStore, user: string, waiting: boolean): Promise<void> {
    const recordings = await store.list(user);
    if (user !== this.#user) return;
    this.#show({
      pending: recordings.filter(hasOwner).map((recording) => ({
        id: recording.id,
        session_id: recording.session_id,
        attempt_id: recording.attempt_id,
        live: !recording.closed,
        refused: this.#refused.get(recording.id) ?? null,
      })),
      waiting,
    });
  }

  async #run(): Promise<void> {
    this.#running = true;
    try {
      const store = await this.#options.store();
      while (this.#again && this.#user !== null) {
        this.#again = false;
        const user = this.#user;
        await this.#tidy(store, user);
        await this.#refresh(store, user, this.#snapshot.waiting);
        const problem = await this.#sendAll(store, user);
        await this.#refresh(store, user, problem !== null);
        if (problem !== null) {
          this.#attempt += 1;
          this.#again = true;
          await this.#pause(problem);
        } else {
          this.#attempt = 0;
        }
      }
    } catch {
      // The device's storage failed. The next change, or the next page, tries again.
      this.#again = false;
    } finally {
      this.#running = false;
    }
    // Woken while leaving the loop.
    if (this.#again && this.#user !== null) this.wake();
  }

  async #tidy(store: RecordingStore, user: string): Promise<void> {
    for (const recording of await store.list(user)) {
      if (!recording.closed && !(await isLive(recording))) {
        if (recording.chunks === 0) await store.remove(recording.id);
        else await store.update(recording.id, { closed: true });
      } else if (!hasOwner(recording) && Date.now() - recording.created_ms > DRAFT_LIFE_MS) {
        await store.remove(recording.id);
      }
    }
  }

  /** Send what can be sent. Returns the error when the server could not be reached. */
  /** What has to be tried again after a pause; null when nothing has. */
  async #sendAll(store: RecordingStore, user: string): Promise<unknown> {
    let failed: unknown = null;
    for (const recording of await store.list(user)) {
      if (user !== this.#user) return null;
      if (!hasOwner(recording) || this.#refused.has(recording.id)) continue;
      // Another tab is recording it, and sends it as well.
      if (!recording.closed && !isLiveHere(recording.id)) continue;
      try {
        await this.#send(store, recording);
      } catch (error) {
        if (isRetryable(error)) {
          // Without a connection nothing gets through. The server may fail on this one alone.
          if (!isApiError(error) || error.kind !== 'server') return error;
          failed ??= error;
        } else if (isApiError(error) && GONE.has(error.code)) await store.remove(recording.id);
        else if (isApiError(error)) this.#refused.set(recording.id, messageFor(error));
        else throw error;
      }
    }
    return failed;
  }

  async #send(store: RecordingStore, recording: StoredRecording): Promise<void> {
    const { api } = this.#options;
    const { id, session_id, attempt_id, segment_no, mime } = recording;
    let chunk = await store.nextChunk(id);
    if (chunk === undefined && !recording.closed) return;
    if (!recording.started) {
      await api.start({ id, session_id, attempt_id, segment_no, mime });
      await store.update(id, { started: true });
    }
    while (chunk !== undefined) {
      const { idx, data, sha256 } = chunk;
      await api.putChunk(id, idx, data, sha256);
      await store.removeChunk(id, idx);
      this.#attempt = 0;
      for (const listener of this.#onChunk) {
        listener(recording, { idx, sha256, bytes: data.byteLength });
      }
      chunk = await store.nextChunk(id);
    }
    const now = await store.get(id);
    // Closing it wakes the uploader again, so a recording still being made is finished then.
    if (now === undefined || !now.closed || (await store.nextChunk(id)) !== undefined) return;
    await api.finalize(id, now.chunks);
    await store.remove(id);
    for (const listener of this.#onDone) listener(now);
  }

  #pause(error: unknown): Promise<void> {
    const base = this.#options.baseBackoffMs ?? 1000;
    const max = this.#options.maxBackoffMs ?? 30_000;
    const longest = Math.min(max, base * 2 ** Math.min(this.#attempt - 1, 16));
    const jittered = longest / 2 + (longest / 2) * (this.#options.random ?? Math.random)();
    const asked = isApiError(error) ? (error.retryAfterSeconds ?? 0) * 1000 : 0;
    return new Promise<void>((resolve) => {
      const timer = setTimeout(resolve, Math.min(max, Math.max(jittered, asked)));
      this.#wakeUp = () => {
        clearTimeout(timer);
        resolve();
      };
    }).finally(() => {
      this.#wakeUp = null;
    });
  }
}
