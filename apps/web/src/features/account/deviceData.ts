/**
 * What an account leaves in this browser, and clearing it.
 *
 * Most of it is also on the server, or waits here only until it has been sent. Some is nowhere
 * else: answers to a chapter's exercise (they are never sent), answers not saved yet, and work
 * that has not reached the server. Signing out asks before it deletes any of that
 * (useLeave.tsx), and then this browser keeps nothing of the account.
 */
import { deviceRecordings } from '../../lib/recorder/store.ts';
import { clearNotes, listNotes } from '../learn/exerciseNotes.ts';
import { noteAgreedToRecording } from '../settings/consents.ts';
import { forgetZoneAnswer } from '../settings/zone.ts';
import { recordingUploads } from '../recordings/uploads.ts';
import { browserDrafts } from '../practice/recorder/drafts.ts';
import { deviceOutbox } from '../practice/recorder/outbox.ts';
import { closeAllRecorders } from '../practice/useSessionRecorder.ts';

/** How much is only in this browser. */
export interface OnlyHere {
  readonly exercises: number;
  readonly answers: number;
  readonly sessions: number;
  readonly recordings: number;
}

/** Work on its way to the server usually arrives in a moment: look again before asking. */
const LOOKS = 4;
const BETWEEN_LOOKS_MS = 500;

async function unsentSessions(userId: string): Promise<string[]> {
  const outbox = await deviceOutbox();
  const waiting = await outbox.unsent(userId);
  // A copy of the last edits that were never recorded, unless it belongs to someone else.
  const theirs = new Set(await outbox.sessionsOfOthers(userId));
  const drafts = browserDrafts.list().filter((id) => !theirs.has(id));
  return [...new Set([...waiting, ...drafts])];
}

async function look(userId: string): Promise<OnlyHere> {
  const notes = listNotes(userId);
  const answers = notes.filter((id) => /^(question|drill)\./.test(id)).length;
  const [sessions, recordings] = await Promise.all([
    unsentSessions(userId),
    deviceRecordings().then((store) => store.list(userId)),
  ]);
  return {
    exercises: notes.length - answers,
    answers,
    sessions: sessions.length,
    recordings: recordings.length,
  };
}

export async function findOnlyHere(userId: string, pauseMs = BETWEEN_LOOKS_MS): Promise<OnlyHere> {
  let found = await look(userId);
  for (let i = 1; i < LOOKS && navigator.onLine && found.sessions + found.recordings > 0; i += 1) {
    await new Promise((resolve) => setTimeout(resolve, pauseMs));
    found = await look(userId);
  }
  return found;
}

/** Delete everything this account has in this browser. This cannot be undone. */
export async function clearDeviceData(userId: string): Promise<void> {
  // Nothing may write to the outbox, or send a recording, while it is being emptied.
  await closeAllRecorders();
  recordingUploads.setUser(null);
  clearNotes(userId);
  noteAgreedToRecording(userId, false);
  forgetZoneAnswer(userId);
  const outbox = await deviceOutbox();
  const theirs = new Set(await outbox.sessionsOfOthers(userId));
  for (const id of browserDrafts.list(true)) if (!theirs.has(id)) browserDrafts.clear(id);
  await outbox.clearAllBut([...theirs]);
  const store = await deviceRecordings();
  for (const recording of await store.list(userId)) await store.remove(recording.id);
}
