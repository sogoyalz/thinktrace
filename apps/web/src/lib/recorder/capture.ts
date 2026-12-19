/**
 * One recording, from pressing Start to the last part being on this device.
 *
 * MediaRecorder hands over the sound every five seconds; each part goes to the store (store.ts)
 * in order before anything else happens to it. The parts are pieces of one file: only joined
 * together, in order, can they be played. Recording stops when the learner says so, when the
 * microphone goes away, when this device has no room left, or at the limit of 30 minutes.
 */
import type { RecordingFormat } from './formats.ts';
import { AUDIO_BITS_PER_SECOND, CHUNK_MS, MAX_CHUNK_BYTES, MAX_RECORDING_MS } from './limits.ts';
import { markLive } from './locks.ts';
import type { OpenMic } from './microphone.ts';
import type { RecordingStore, StoredRecording } from './store.ts';

export type StopReason = 'stopped' | 'session_ended' | 'limit' | 'interrupted' | 'page_closed';

export type NewRecording = Pick<
  StoredRecording,
  'id' | 'user_id' | 'segment_no' | 'session_id' | 'attempt_id' | 'draft_key'
>;

export interface CaptureOptions {
  readonly store: RecordingStore;
  readonly recording: NewRecording;
  readonly mic: OpenMic;
  readonly format: RecordingFormat;
  /** A part is on this device and can be sent. */
  readonly onChunk?: () => void;
  /** Recording has stopped, whatever the reason. The last part may still be on its way. */
  readonly onStop?: (reason: StopReason) => void;
  readonly limitMs?: number;
  readonly now?: () => number;
}

export async function sha256OfBytes(data: ArrayBuffer): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', data);
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, '0')).join('');
}

export class Capture {
  readonly id: string;
  readonly #options: CaptureOptions;
  readonly #recorder: MediaRecorder;
  readonly #release: () => void;
  readonly #startedAt: number;
  readonly #limit: ReturnType<typeof setTimeout>;
  readonly #finished: Promise<void>;
  #endedAt: number | null = null;
  #writes: Promise<void> = Promise.resolve();
  #next = 0;
  #failed = false;

  private constructor(options: CaptureOptions, recorder: MediaRecorder, release: () => void) {
    this.#options = options;
    this.#recorder = recorder;
    this.#release = release;
    this.id = options.recording.id;
    this.#finished = new Promise((resolve) => {
      recorder.addEventListener('stop', () => {
        // The browser can stop by itself, when the microphone is unplugged or taken away.
        this.#stopping('interrupted');
        void this.#writes.then(() => this.#close()).then(resolve);
      });
    });
    recorder.addEventListener('dataavailable', (event) => {
      this.#keep(event.data);
    });
    recorder.addEventListener('error', () => {
      void this.stop('interrupted');
    });
    document.addEventListener('visibilitychange', this.#flush);
    window.addEventListener('pagehide', this.#flush);
    recorder.start(CHUNK_MS);
    this.#startedAt = this.#now();
    this.#limit = setTimeout(() => {
      void this.stop('limit');
    }, options.limitMs ?? MAX_RECORDING_MS);
  }

  /** Start recording. Takes over the microphone: it is released when recording stops. */
  static async start(options: CaptureOptions): Promise<Capture> {
    const { store, recording, mic, format } = options;
    const release = await markLive(recording.id);
    try {
      const recorder = new MediaRecorder(mic.stream, {
        mimeType: format.recorderType,
        audioBitsPerSecond: AUDIO_BITS_PER_SECOND,
      });
      await store.add({
        ...recording,
        mime: format.mime,
        chunks: 0,
        closed: false,
        started: false,
        duration_ms: 0,
        created_ms: Date.now(),
      });
      return new Capture(options, recorder, release);
    } catch (error) {
      mic.stop();
      release();
      throw error;
    }
  }

  /** How many parts are on this device (or were, before they were sent). */
  get parts(): number {
    return this.#next;
  }

  elapsedMs(): number {
    return Math.round((this.#endedAt ?? this.#now()) - this.#startedAt);
  }

  level(): number {
    return this.#endedAt === null ? this.#options.mic.level() : 0;
  }

  /** Stop, and wait until every part is on this device. Safe to call more than once. */
  stop(reason: StopReason): Promise<void> {
    this.#stopping(reason);
    if (this.#recorder.state !== 'inactive') this.#recorder.stop();
    return this.#finished;
  }

  #now(): number {
    return (this.#options.now ?? (() => performance.now()))();
  }

  #stopping(reason: StopReason): void {
    if (this.#endedAt !== null) return;
    this.#endedAt = this.#now();
    clearTimeout(this.#limit);
    document.removeEventListener('visibilitychange', this.#flush);
    window.removeEventListener('pagehide', this.#flush);
    this.#options.onStop?.(reason);
  }

  /** The page is being hidden and may not come back: hand over what there is so far. */
  readonly #flush = (event: Event) => {
    const leaving = event.type === 'pagehide' || document.visibilityState === 'hidden';
    if (leaving && this.#recorder.state === 'recording') this.#recorder.requestData();
  };

  #keep(blob: Blob): void {
    if (blob.size === 0) return;
    const durationMs = this.elapsedMs();
    this.#writes = this.#writes.then(async () => {
      if (this.#failed) return;
      try {
        // Parts this large are not expected, but the server would refuse them.
        for (let at = 0; at < blob.size; at += MAX_CHUNK_BYTES) {
          const data = await blob.slice(at, at + MAX_CHUNK_BYTES).arrayBuffer();
          const sha256 = await sha256OfBytes(data);
          await this.#options.store.addChunk(
            { recording_id: this.id, idx: this.#next, data, sha256 },
            durationMs,
          );
          this.#next += 1;
          this.#options.onChunk?.();
        }
      } catch {
        // No room left on this device, most likely. What was kept so far can still be played.
        this.#failed = true;
        void this.stop('interrupted');
      }
    });
  }

  async #close(): Promise<void> {
    this.#options.mic.stop();
    try {
      if (this.#next === 0) await this.#options.store.remove(this.id);
      else await this.#options.store.update(this.id, { closed: true });
    } catch {
      // Closed later, as a recording that was cut off (upload.ts).
    } finally {
      this.#release();
      this.#options.onChunk?.();
    }
  }
}
