/**
 * Sends a session's waiting events to the server, oldest first, in batches the server accepts
 * (at most 200 events and well under its 1 MiB request limit). A batch the server already has is
 * safe to send again: it answers with the duplicates. When the connection drops or the server is
 * busy, it waits and tries again, doubling the wait each time (with some randomness, up to 30
 * seconds) and trying at once when the browser comes back online. A refusal that retrying cannot
 * fix (a conflict, an invalid event, a finished session) stops it, and so does a server that fails
 * on the same events again and again; the events stay on the device. Before it stops, it sends
 * smaller batches, so that one bad event does not hold back the others.
 */
import { ApiError, isApiError, isRetryable } from '../../../lib/api/errors.ts';
import type { SessionEvent } from '../../../lib/contracts/sessionEvents.ts';
import type { Outbox, OutboxRow } from './outbox.ts';

/** The server's answer to a batch (EventBatchResult): which events it stored or already had. */
export interface BatchResult {
  readonly stored: readonly number[];
  readonly duplicates: readonly number[];
  readonly last_seq: number;
  readonly gaps: readonly (readonly number[])[];
}
export type SendBatch = (
  sessionId: string,
  events: readonly SessionEvent[],
) => Promise<BatchResult>;

export const MAX_BATCH_EVENTS = 200;
export const MAX_BATCH_BYTES = 900 * 1024;

/** event: leave out the first waiting event. rest: leave out everything that is waiting. */
export type Remedy = 'event' | 'rest';

export type UploadState =
  | { readonly kind: 'saved' }
  /** The newest edits are only on the page: this device refused to store them (it may be full). */
  | { readonly kind: 'unstored' }
  | { readonly kind: 'saving'; readonly pending: number }
  /** Kept on this device; it will be sent when the connection or the server is back. */
  | { readonly kind: 'waiting'; readonly pending: number; readonly error: ApiError }
  /** Kept on this device, but the server refused it and retrying will not help. */
  | {
      readonly kind: 'stopped';
      readonly pending: number;
      readonly error: ApiError;
      /** How the learner can go on without what was refused; null when that would not help. */
      readonly remedy: Remedy | null;
      /** The kind of event at the front, which is the one refused when the remedy is "event". */
      readonly refused: SessionEvent['type'];
    };

export interface UploaderOptions {
  readonly sessionId: string;
  readonly outbox: Outbox;
  readonly send: SendBatch;
  readonly onState?: (state: UploadState) => void;
  /** How long to wait after a new event before sending, so events travel together. */
  readonly delayMs?: number;
  /** How long after the server failed again and again a new event starts another try. */
  readonly lookAgainMs?: number;
  readonly baseBackoffMs?: number;
  readonly maxBackoffMs?: number;
  readonly random?: () => number;
}

/** Tries before the server failing (500) is taken for something waiting will not fix. */
export const SERVER_TRIES = 5;
const LOOK_AGAIN_MS = 60_000;
/** Refusals of everything from here on, rather than of one event. */
const REST_CODES: ReadonlySet<string> = new Set(['session_full', 'practice_storage_full']);

/** What the learner can do about a refusal that sending again does not fix. */
function remedyFor(error: ApiError): Remedy | null {
  if (REST_CODES.has(error.code)) return 'rest';
  if (error.kind === 'conflict') return error.code === 'session_not_active' ? null : 'rest';
  if (error.kind === 'invalid' || error.kind === 'too_large') return 'event';
  return error.kind === 'server' && error.status >= 500 ? 'event' : null;
}

function asApiError(error: unknown): ApiError {
  if (isApiError(error)) return error;
  return new ApiError({
    kind: 'server',
    status: 0,
    code: 'upload_failed',
    message: 'Something in this browser went wrong while saving.',
    retryable: false,
  });
}

/** The browser cannot read what waits on this device: its storage was closed or is damaged. */
function unreadable(): ApiError {
  return new ApiError({
    kind: 'server',
    status: 0,
    code: 'device_unreadable',
    message: 'This browser could not read the work it keeps on this device. Try again.',
    retryable: false,
  });
}

/** The oldest waiting events that fit in one request. */
export function takeBatch(
  rows: readonly OutboxRow[],
  maxBytes = MAX_BATCH_BYTES,
  most = MAX_BATCH_EVENTS,
): OutboxRow[] {
  const batch: OutboxRow[] = [];
  let bytes = 0;
  const encoder = new TextEncoder();
  for (const row of rows) {
    const rowBytes = encoder.encode(JSON.stringify(row.event)).length + 1;
    if (batch.length > 0 && (batch.length >= most || bytes + rowBytes > maxBytes)) break;
    batch.push(row);
    bytes += rowBytes;
  }
  return batch;
}

interface Waiter {
  resolve: () => void;
  reject: (error: ApiError) => void;
}

export class Uploader {
  readonly #options: UploaderOptions;
  #state: UploadState = { kind: 'saved' };
  #running = false;
  #disposed = false;
  #attempt = 0;
  /** Errors on the server's side since everything was last saved. */
  #serverErrors = 0;
  /** The most events to send together; fewer while looking for one that is refused. */
  #most = MAX_BATCH_EVENTS;
  #stoppedAt = 0;
  #timer: ReturnType<typeof setTimeout> | null = null;
  #wake: (() => void) | null = null;
  #waiters: Waiter[] = [];
  readonly #online = () => {
    this.#wake?.();
  };

  constructor(options: UploaderOptions) {
    this.#options = options;
    globalThis.addEventListener('online', this.#online);
  }

  get state(): UploadState {
    return this.#state;
  }

  /** New events are waiting: send them soon. */
  kick(): void {
    if (this.#disposed || this.#running || this.#timer !== null) return;
    if (this.#state.kind === 'stopped') {
      // An error on the server's side may be over: look again now and then, not every time.
      const over = Date.now() - this.#stoppedAt >= (this.#options.lookAgainMs ?? LOOK_AGAIN_MS);
      if (this.#state.error.kind !== 'server' || !over) return;
      this.#startAfresh();
    }
    this.#timer = setTimeout(() => {
      this.#timer = null;
      void this.#drain();
    }, this.#options.delayMs ?? 300);
  }

  /** Send everything now. Resolves when nothing is waiting; rejects if the server refuses. */
  flush(): Promise<void> {
    if (this.#state.kind === 'stopped') this.#startAfresh();
    const done = new Promise<void>((resolve, reject) => {
      this.#waiters.push({ resolve, reject });
    });
    this.#startNow();
    return done;
  }

  /** After a refusal: try again (for example once the learner has signed in again). */
  retry(): void {
    this.#startAfresh();
    this.#startNow();
  }

  dispose(): void {
    this.#disposed = true;
    globalThis.removeEventListener('online', this.#online);
    if (this.#timer !== null) clearTimeout(this.#timer);
    this.#timer = null;
    this.#wake?.();
    this.#settle(
      new ApiError({
        kind: 'server',
        status: 0,
        code: 'uploader_closed',
        message: 'The page stopped sending events before they were all sent.',
        retryable: false,
      }),
    );
  }

  #startAfresh(): void {
    this.#attempt = 0;
    this.#serverErrors = 0;
    this.#most = MAX_BATCH_EVENTS;
  }

  #startNow(): void {
    if (this.#disposed) return;
    if (this.#timer !== null) {
      clearTimeout(this.#timer);
      this.#timer = null;
    }
    if (this.#running) this.#wake?.();
    else void this.#drain();
  }

  #setState(state: UploadState): void {
    this.#state = state;
    this.#options.onState?.(state);
  }

  #settle(error: ApiError | null): void {
    const waiters = this.#waiters;
    this.#waiters = [];
    for (const waiter of waiters) {
      if (error === null) waiter.resolve();
      else waiter.reject(error);
    }
  }

  #sleep(ms: number): Promise<void> {
    return new Promise<void>((resolve) => {
      const timer = setTimeout(resolve, ms);
      this.#wake = () => {
        clearTimeout(timer);
        resolve();
      };
    }).finally(() => {
      this.#wake = null;
    });
  }

  #backoff(error: ApiError): number {
    const base = this.#options.baseBackoffMs ?? 1000;
    const max = this.#options.maxBackoffMs ?? 30_000;
    const exponential = Math.min(max, base * 2 ** Math.min(this.#attempt - 1, 16));
    const jittered = exponential / 2 + (exponential / 2) * (this.#options.random ?? Math.random)();
    const asked = (error.retryAfterSeconds ?? 0) * 1000;
    return Math.round(Math.min(max, Math.max(jittered, asked)));
  }

  async #drain(): Promise<void> {
    if (this.#running) return;
    this.#running = true;
    const { outbox, sessionId, send } = this.#options;
    try {
      while (!this.#disposed) {
        const rows = await outbox.pending(sessionId).catch(() => null);
        if (rows === null) {
          // Whoever waits for the work to be sent must hear that it was not.
          const error = unreadable();
          this.#stoppedAt = Date.now();
          this.#setState({
            kind: 'stopped',
            pending: 0,
            error,
            remedy: null,
            refused: 'code.snapshot',
          });
          this.#settle(error);
          return;
        }
        const [first] = rows;
        if (first === undefined) {
          this.#startAfresh();
          this.#setState({ kind: 'saved' });
          this.#settle(null);
          return;
        }
        const batch = takeBatch(rows, MAX_BATCH_BYTES, this.#most);
        this.#setState({ kind: 'saving', pending: rows.length });
        try {
          const result = await send(
            sessionId,
            batch.map((row) => row.event),
          );
          const acknowledged = new Set([...result.stored, ...result.duplicates]);
          await outbox.remove(sessionId, [...acknowledged]);
          if (!batch.every((row) => acknowledged.has(row.seq))) {
            // Never expected: without this, the same batch would be sent forever.
            throw new ApiError({
              kind: 'server',
              status: 0,
              code: 'upload_incomplete',
              message: 'The server did not confirm every event it was sent.',
              retryable: false,
            });
          }
          this.#attempt = 0;
        } catch (caught) {
          const error = asApiError(caught);
          if (error.kind === 'server') this.#serverErrors += 1;
          const remedy = remedyFor(error);
          const refused =
            !isRetryable(error) || (error.kind === 'server' && this.#serverErrors >= SERVER_TRIES);
          if (refused && remedy !== null && batch.length > 1) {
            // One event may be what the server cannot take. Smaller batches let the others
            // through, and end with that event alone at the front.
            this.#most = Math.ceil(batch.length / 2);
            continue;
          }
          if (refused) {
            this.#stoppedAt = Date.now();
            this.#setState({
              kind: 'stopped',
              pending: rows.length,
              error,
              remedy,
              refused: first.event.type,
            });
            this.#settle(error);
            return;
          }
          this.#attempt += 1;
          this.#setState({ kind: 'waiting', pending: rows.length, error });
          await this.#sleep(this.#backoff(error));
        }
      }
    } finally {
      this.#running = false;
    }
  }
}
