/**
 * Sends a session's waiting events to the server, oldest first, in batches the server accepts
 * (at most 200 events and well under its 1 MiB request limit). A batch the server already has is
 * safe to send again: it answers with the duplicates. When the connection drops or the server is
 * busy, it waits and tries again, doubling the wait each time (with some randomness, up to 30
 * seconds) and trying at once when the browser comes back online. A refusal that retrying cannot
 * fix (a conflict, an invalid event, a finished session) stops it; the events stay on the device.
 */
import { ApiError, isApiError } from '../../../lib/api/errors.ts';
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

export type UploadState =
  | { readonly kind: 'saved' }
  | { readonly kind: 'saving'; readonly pending: number }
  /** Kept on this device; it will be sent when the connection or the server is back. */
  | { readonly kind: 'waiting'; readonly pending: number; readonly error: ApiError }
  /** Kept on this device, but the server refused it and retrying will not help. */
  | { readonly kind: 'stopped'; readonly pending: number; readonly error: ApiError };

export interface UploaderOptions {
  readonly sessionId: string;
  readonly outbox: Outbox;
  readonly send: SendBatch;
  readonly onState?: (state: UploadState) => void;
  /** How long to wait after a new event before sending, so events travel together. */
  readonly delayMs?: number;
  readonly baseBackoffMs?: number;
  readonly maxBackoffMs?: number;
  readonly random?: () => number;
}

const RETRY_KINDS = new Set(['network', 'unavailable', 'server', 'rate_limited']);

export function isRetryable(error: unknown): boolean {
  return isApiError(error) && (RETRY_KINDS.has(error.kind) || error.retryable);
}

function asApiError(error: unknown): ApiError {
  if (isApiError(error)) return error;
  return new ApiError({
    kind: 'server',
    status: 0,
    code: 'upload_failed',
    message: error instanceof Error ? error.message : 'The events could not be sent.',
    retryable: false,
  });
}

/** The oldest waiting events that fit in one request. */
export function takeBatch(rows: readonly OutboxRow[], maxBytes = MAX_BATCH_BYTES): OutboxRow[] {
  const batch: OutboxRow[] = [];
  let bytes = 0;
  const encoder = new TextEncoder();
  for (const row of rows) {
    const rowBytes = encoder.encode(JSON.stringify(row.event)).length + 1;
    if (batch.length > 0 && (batch.length >= MAX_BATCH_EVENTS || bytes + rowBytes > maxBytes))
      break;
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
    if (this.#state.kind === 'stopped') return;
    this.#timer = setTimeout(() => {
      this.#timer = null;
      void this.#drain();
    }, this.#options.delayMs ?? 300);
  }

  /** Send everything now. Resolves when nothing is waiting; rejects if the server refuses. */
  flush(): Promise<void> {
    if (this.#state.kind === 'stopped') this.#attempt = 0;
    const done = new Promise<void>((resolve, reject) => {
      this.#waiters.push({ resolve, reject });
    });
    this.#startNow();
    return done;
  }

  /** After a refusal: try again (for example once the learner has signed in again). */
  retry(): void {
    this.#attempt = 0;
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
        const rows = await outbox.pending(sessionId);
        if (rows.length === 0) {
          this.#attempt = 0;
          this.#setState({ kind: 'saved' });
          this.#settle(null);
          return;
        }
        const batch = takeBatch(rows);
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
          if (!isRetryable(error)) {
            this.#setState({ kind: 'stopped', pending: rows.length, error });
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
