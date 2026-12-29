/**
 * The practice room's recorder. A session has one recorder per page, kept outside React, so that
 * React's development double-mount reuses it instead of opening a second one. Leaving the room
 * closes it. Whoever comes back gets a new one, which waits until the old one has let go: it must
 * open with the work as it is now, and not as it was when the room was first opened. Only one tab
 * can record a session (tabLock.ts).
 */
import { useEffect, useState } from 'react';
import { messageFor } from '../../lib/api/errors.ts';
import { useSession } from '../auth/session.ts';
import { readResume, sendEvents, type SessionDetail } from './api.ts';
import { deviceOutbox } from './recorder/outbox.ts';
import { type RecorderStart, type Restored, SessionRecorder } from './recorder/recorder.ts';
import { lockSession, type TabLock } from './recorder/tabLock.ts';
import type { UploadState } from './recorder/uploader.ts';

export type RecorderStatus =
  | { readonly kind: 'opening' }
  | {
      readonly kind: 'ready';
      readonly recorder: SessionRecorder;
      readonly restored: Restored;
      /** False when work is kept only in memory (no IndexedDB): it would not survive a reload. */
      readonly persistent: boolean;
    }
  /** Another tab is recording this session. */
  | { readonly kind: 'elsewhere' }
  | { readonly kind: 'failed'; readonly message: string };

type Opened =
  | {
      readonly kind: 'ready';
      readonly recorder: SessionRecorder;
      readonly restored: Restored;
      readonly persistent: boolean;
      readonly lock: TabLock;
    }
  | { readonly kind: 'elsewhere' };

interface Entry {
  readonly promise: Promise<Opened>;
  readonly listeners: Set<(state: UploadState) => void>;
  users: number;
  closeTimer: ReturnType<typeof setTimeout> | null;
}

const entries = new Map<string, Entry>();
/** Recorders that save and send their last work, by session. */
const closing = new Map<string, { readonly entry: Entry; readonly done: Promise<void> }>();

function openEntry(start: RecorderStart): Entry {
  const listeners = new Set<(state: UploadState) => void>();
  const promise = (async (): Promise<Opened> => {
    await finishClosing(start.sessionId);
    const lock = await lockSession(start.sessionId);
    if (lock === null) return { kind: 'elsewhere' };
    try {
      const outbox = await deviceOutbox();
      const { recorder, restored } = await SessionRecorder.open(start, {
        outbox,
        send: sendEvents,
        readResume: () => readResume(start.sessionId),
        onUpload: (state) => {
          for (const listener of listeners) listener(state);
        },
      });
      return { kind: 'ready', recorder, restored, persistent: outbox.persistent, lock };
    } catch (error) {
      lock.release();
      throw error;
    }
  })();
  return { promise, listeners, users: 0, closeTimer: null };
}

function acquire(start: RecorderStart): Entry {
  let entry = entries.get(start.sessionId);
  if (entry === undefined) {
    entry = openEntry(start);
    entries.set(start.sessionId, entry);
    const opened = entry;
    // A tab that could not get the session, or failed to open it, tries again next time.
    opened.promise.then(
      (result) => {
        if (result.kind === 'elsewhere' && entries.get(start.sessionId) === opened) {
          entries.delete(start.sessionId);
        }
      },
      () => {
        if (entries.get(start.sessionId) === opened) entries.delete(start.sessionId);
      },
    );
  }
  if (entry.closeTimer !== null) {
    clearTimeout(entry.closeTimer);
    entry.closeTimer = null;
  }
  entry.users += 1;
  return entry;
}

async function shut(entry: Entry, immediately: boolean): Promise<void> {
  const opened = await entry.promise.catch(() => null);
  if (opened?.kind !== 'ready') return;
  try {
    if (immediately) opened.recorder.stop();
    else await opened.recorder.close();
  } finally {
    opened.lock.release();
  }
}

/**
 * Wait until the recorder that is closing has stored its last work and let go. It does not go on
 * sending, which may never end without a connection: the outbox keeps the work for the next one.
 */
async function finishClosing(sessionId: string): Promise<void> {
  const last = closing.get(sessionId);
  if (last === undefined) return;
  const opened = await last.entry.promise.catch(() => null);
  if (opened?.kind === 'ready') {
    await opened.recorder.saveAll('hidden').catch(() => {
      opened.recorder.keepDraft();
    });
    opened.recorder.stop();
  }
  await last.done;
}

function release(sessionId: string, entry: Entry): void {
  entry.users -= 1;
  if (entry.users > 0) return;
  entry.closeTimer = setTimeout(() => {
    entry.closeTimer = null;
    if (entries.get(sessionId) === entry) entries.delete(sessionId);
    const done = shut(entry, false)
      .catch(() => undefined) // What could not be saved is kept as a copy (recorder.close).
      .finally(() => {
        if (closing.get(sessionId)?.done === done) closing.delete(sessionId);
      });
    closing.set(sessionId, { entry, done });
  }, 0);
}

/** Stop every recorder at once, without sending anything more: at sign-out, and in tests. */
export async function closeAllRecorders(): Promise<void> {
  const all = [...entries.values()];
  entries.clear();
  for (const entry of all) if (entry.closeTimer !== null) clearTimeout(entry.closeTimer);
  await Promise.all([
    ...all.map((entry) => shut(entry, true)),
    ...[...closing.keys()].map(finishClosing),
  ]);
}

/** After the session finished or was deleted: stop and forget it on this device. */
export async function forgetRecorder(sessionId: string, recorder: SessionRecorder): Promise<void> {
  const entry = entries.get(sessionId);
  entries.delete(sessionId);
  if (entry?.closeTimer) clearTimeout(entry.closeTimer);
  await recorder.forget();
  const opened = await entry?.promise.catch(() => null);
  if (opened?.kind === 'ready') opened.lock.release();
}

export function useSessionRecorder(detail: SessionDetail | undefined) {
  const userId = useSession().user?.id;
  const [status, setStatus] = useState<RecorderStatus>({ kind: 'opening' });
  const [upload, setUpload] = useState<UploadState>({ kind: 'saved' });
  const [attempt, setAttempt] = useState(0);
  const active = detail?.status === 'active';
  const sessionId = detail?.id;

  useEffect(() => {
    if (detail === undefined || !active) return;
    const entry = acquire({
      ...(userId === undefined ? {} : { userId }),
      sessionId: detail.id,
      mode: detail.mode,
      problemId: detail.problem_id,
      problemVersion: detail.problem_version,
      startingCode: detail.starting_code,
      resume: detail.resume,
    });
    let live = true;
    const listener = (state: UploadState) => {
      if (live) setUpload(state);
    };
    entry.listeners.add(listener);
    entry.promise.then(
      (opened) => {
        if (!live) return;
        if (opened.kind === 'elsewhere') {
          setStatus({ kind: 'elsewhere' });
          return;
        }
        setUpload(opened.recorder.uploadState);
        setStatus({
          kind: 'ready',
          recorder: opened.recorder,
          restored: opened.restored,
          persistent: opened.persistent,
        });
      },
      (error: unknown) => {
        if (live) setStatus({ kind: 'failed', message: messageFor(error) });
      },
    );
    return () => {
      live = false;
      entry.listeners.delete(listener);
      release(detail.id, entry);
    };
    // The session's id and whether it is active decide what to open; nothing else does.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId, active, attempt]);

  // Save straight away when the page is hidden or closed: the 500 ms pause may not come. The
  // outbox write may not finish while the page unloads, so a synchronous copy is kept as well.
  const recorder = status.kind === 'ready' ? status.recorder : null;
  useEffect(() => {
    if (recorder === null) return;
    const save = () => {
      recorder.keepDraft();
      recorder.saveAll('hidden').catch(() => undefined);
    };
    const onVisibility = () => {
      if (document.visibilityState === 'hidden') save();
    };
    document.addEventListener('visibilitychange', onVisibility);
    window.addEventListener('pagehide', save);
    return () => {
      document.removeEventListener('visibilitychange', onVisibility);
      window.removeEventListener('pagehide', save);
    };
  }, [recorder]);

  return {
    status,
    upload,
    tryAgain: () => {
      setStatus({ kind: 'opening' });
      setAttempt((value) => value + 1);
    },
  };
}
