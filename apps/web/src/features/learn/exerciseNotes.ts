/**
 * What a learner writes for a chapter's exercise. It stays in this browser, kept apart for each
 * account, and is never sent anywhere.
 */
const PREFIX = 'thinktrace.exercise.';
export const MAX_NOTE_LENGTH = 5_000;

function storage(): Storage | null {
  try {
    return globalThis.localStorage;
  } catch {
    return null; // Storage turned off for this site.
  }
}

function keyFor(owner: string | null, lessonId: string): string {
  return `${PREFIX}${owner ?? 'guest'}.${lessonId}`;
}

export function readNote(owner: string | null, lessonId: string): string {
  try {
    return storage()?.getItem(keyFor(owner, lessonId)) ?? '';
  } catch {
    return '';
  }
}

/** False when the note could not be kept (storage full or turned off). */
export function writeNote(owner: string | null, lessonId: string, text: string): boolean {
  const store = storage();
  if (store === null) return false;
  try {
    if (text === '') store.removeItem(keyFor(owner, lessonId));
    else store.setItem(keyFor(owner, lessonId), text);
    return true;
  } catch {
    return false;
  }
}
