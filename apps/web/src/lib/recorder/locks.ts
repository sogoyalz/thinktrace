/**
 * Which recordings are being made right now. A tab holds a lock for each one, so another tab (or
 * this one, after a reload) can tell a recording in progress from one that was cut off.
 */
import { MAX_RECORDING_MS } from './limits.ts';
import type { StoredRecording } from './store.ts';

/** Recordings being made on this page. */
const here = new Set<string>();

function lockName(id: string): string {
  return `thinktrace-recording-${id}`;
}

/** Say that this page is making the recording. Call the result when it is over. */
export async function markLive(id: string): Promise<() => void> {
  here.add(id);
  let release: () => void = () => undefined;
  if ('locks' in navigator) {
    await new Promise<void>((ready) => {
      navigator.locks
        .request(lockName(id), async () => {
          ready();
          await new Promise<void>((done) => {
            release = done;
          });
        })
        .catch(() => {
          ready();
        });
    });
  }
  return () => {
    here.delete(id);
    release();
  };
}

export function isLiveHere(id: string): boolean {
  return here.has(id);
}

/** Whether a recording that was never closed is still being made, on this page or another tab. */
export async function isLive(recording: StoredRecording): Promise<boolean> {
  if (here.has(recording.id)) return true;
  if (!('locks' in navigator)) {
    // Without locks other tabs cannot be asked; no recording is longer than the limit.
    return Date.now() - recording.created_ms < MAX_RECORDING_MS + 60_000;
  }
  const name = lockName(recording.id);
  const { held = [] } = await navigator.locks.query();
  return held.some((lock) => lock.name === name);
}
