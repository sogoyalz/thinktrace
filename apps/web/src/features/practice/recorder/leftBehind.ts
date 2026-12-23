/**
 * Work on this device that a session ended without: the session was ended on another device
 * before this one could send it. An ended session takes no new events, so the work can only be
 * shown, and copied by hand.
 */
import type { SessionDetail } from '../api.ts';
import { sendEvents } from '../api.ts';
import { browserDrafts } from './drafts.ts';
import { deviceOutbox } from './outbox.ts';
import { NOTES_ID } from './recorder.ts';
import { takeBatch } from './uploader.ts';

export interface LeftBehind {
  readonly code: string | null;
  readonly notes: string | null;
}

/** The newest code and notes that are only here, or null when nothing is. */
export async function findLeftBehind(detail: SessionDetail): Promise<LeftBehind | null> {
  const outbox = await deviceOutbox();
  let rows = await outbox.pending(detail.id);
  const draft = browserDrafts.read(detail.id);
  try {
    // The server may have everything already, when only its answer was lost.
    while (rows.length > 0) {
      const batch = takeBatch(rows);
      await sendEvents(
        detail.id,
        batch.map((row) => row.event),
      );
      await outbox.remove(
        detail.id,
        batch.map((row) => row.seq),
      );
      rows = rows.slice(batch.length);
    }
  } catch {
    // Refused, or offline: what is left is compared below.
  }
  let code = draft?.code?.source ?? null;
  let notes = draft?.notes?.[NOTES_ID]?.text ?? null;
  for (const { event } of [...rows].reverse()) {
    if (event.type === 'code.snapshot') code ??= event.payload.source;
    else if (event.type === 'candidate.note' && event.payload.note_id === NOTES_ID)
      notes ??= event.payload.text;
  }
  if (code === (detail.resume.code?.source ?? detail.starting_code)) code = null;
  if (notes === (detail.resume.notes[NOTES_ID] ?? '')) notes = null;
  return code === null && notes === null ? null : { code, notes };
}

export async function forgetLeftBehind(sessionId: string): Promise<void> {
  browserDrafts.clear(sessionId);
  await (await deviceOutbox()).clear(sessionId);
}
