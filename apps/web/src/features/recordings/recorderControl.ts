/**
 * Starts and stops one recording at a time for a page. It lives outside React's state so that
 * the page can stop it at any moment (ending the session, leaving the page) and wait until the
 * last part is on this device.
 */
import { Capture, type NewRecording, type StopReason } from '../../lib/recorder/capture.ts';
import { type RecordingMime, pickFormat } from '../../lib/recorder/formats.ts';
import { MAX_RECORDING_MS } from '../../lib/recorder/limits.ts';
import { MIC_PROBLEMS, MicError, openMicrophone } from '../../lib/recorder/microphone.ts';
import { deviceRecordings } from '../../lib/recorder/store.ts';
import { recordingUploads } from './uploads.ts';

export type RecorderPhase =
  | { readonly kind: 'idle' }
  | { readonly kind: 'requesting' }
  | { readonly kind: 'recording'; readonly id: string }
  /** The last part is being stored on this device. */
  | { readonly kind: 'saving' }
  | { readonly kind: 'stopped'; readonly id: string; readonly reason: StopReason }
  | { readonly kind: 'problem'; readonly message: string };

export interface RecordingPlan extends NewRecording {
  readonly onStart?: (mime: RecordingMime) => void;
  readonly onStop?: (reason: StopReason) => void;
  /** All of it is on this device. Not called when nothing was recorded. */
  readonly onKept?: () => void;
}

const NO_ROOM = 'The recording could not be kept on this device. Free some space, then try again.';

export class RecorderControl {
  #phase: RecorderPhase = { kind: 'idle' };
  #capture: Capture | null = null;
  /** Changes whenever what is being started should no longer start. */
  #turn = 0;
  readonly #listeners = new Set<() => void>();

  readonly phase = (): RecorderPhase => this.#phase;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => this.#listeners.delete(listener);
  };

  /** How loud it is now (0 to 1) and how long the recording is. */
  readonly read = (): { level: number; elapsedMs: number } => ({
    level: this.#capture?.level() ?? 0,
    elapsedMs: Math.min(MAX_RECORDING_MS, this.#capture?.elapsedMs() ?? 0),
  });

  async start(plan: RecordingPlan): Promise<void> {
    if (this.#phase.kind === 'requesting' || this.#capture !== null) return;
    this.#turn += 1;
    const turn = this.#turn;
    const format = pickFormat();
    if (format === null) {
      this.#set({ kind: 'problem', message: MIC_PROBLEMS.unsupported });
      return;
    }
    this.#set({ kind: 'requesting' });
    try {
      const mic = await openMicrophone();
      if (turn !== this.#turn) {
        mic.stop();
        return;
      }
      const { onStart, onStop, onKept, ...recording } = plan;
      const capture = await Capture.start({
        store: await deviceRecordings(),
        recording,
        mic,
        format,
        onChunk: () => {
          recordingUploads.wake();
        },
        onStop: (reason) => {
          onStop?.(reason);
          void this.#finish(reason, onKept);
        },
      });
      this.#capture = capture;
      onStart?.(format.mime);
      this.#set({ kind: 'recording', id: capture.id });
      if (turn !== this.#turn) await capture.stop('stopped');
    } catch (error) {
      if (turn !== this.#turn) return;
      this.#set({
        kind: 'problem',
        message: error instanceof MicError ? MIC_PROBLEMS[error.problem] : NO_ROOM,
      });
    }
  }

  /** Stop recording, if it is, and wait until all of it is on this device. */
  async stop(reason: StopReason): Promise<void> {
    this.#turn += 1;
    if (this.#phase.kind === 'requesting') this.#set({ kind: 'idle' });
    await this.#capture?.stop(reason);
  }

  /** Back to the beginning, for example after the recording was thrown away. */
  reset(): void {
    if (this.#capture === null) this.#set({ kind: 'idle' });
  }

  async #finish(reason: StopReason, onKept?: () => void): Promise<void> {
    this.#set({ kind: 'saving' });
    const capture = this.#capture;
    if (capture === null) return;
    await capture.stop(reason);
    this.#capture = null;
    if (capture.parts > 0) onKept?.();
    this.#set(
      capture.parts === 0
        ? { kind: 'problem', message: 'Nothing was recorded. Check your microphone and try again.' }
        : { kind: 'stopped', id: capture.id, reason },
    );
  }

  #set(phase: RecorderPhase): void {
    this.#phase = phase;
    for (const listener of this.#listeners) listener();
  }
}
