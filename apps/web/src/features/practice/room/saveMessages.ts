/** What to say when a session's work does not reach the server, and why. */
import type { ApiError } from '../../../lib/api/errors.ts';
import type { SessionEvent } from '../../../lib/contracts/sessionEvents.ts';
import type { UploadState } from '../recorder/uploader.ts';

type Stopped = Extract<UploadState, { kind: 'stopped' }>;

export function waitingReason(error: ApiError): string {
  if (error.kind === 'network') return 'Not connected.';
  if (error.kind === 'rate_limited') return 'Saving has to slow down for a moment.';
  return 'ThinkTrace is having trouble saving.';
}

export const UNSTORED =
  'Your newest edits are only on this page: this browser could not store them, and its storage may be full. Keep the page open. Saving is tried again every few seconds.';

const NAMES: Partial<Record<SessionEvent['type'], string>> = {
  'code.snapshot': 'one version of your code',
  'candidate.note': 'one version of your notes',
  'run.completed': 'the result of a run',
  'run.failed': 'the message of a failed run',
};

/** What was refused, in words that fit after "Leave out". */
export function refusedName(type: SessionEvent['type']): string {
  return NAMES[type] ?? 'one step';
}

/**
 * The sign-in ended during the session. Everything not sent is stored on this device, so the
 * learner can sign in on the same page and come back to it.
 */
export function signedOut(upload: UploadState): boolean {
  return upload.kind === 'stopped' && upload.error.kind === 'not_signed_in';
}

export function stoppedReason({ error, remedy, refused }: Stopped): string {
  if (error.kind === 'not_signed_in') {
    return 'You are signed out, so your work is not being saved. It is kept on this device until you sign in.';
  }
  if (remedy !== 'event') return `Your work could not be saved. ${error.message}`;
  return `Your work could not be saved. ${error.message} It stopped at ${refusedName(refused)}; what came after it is kept on this device.`;
}

/** What ending the session without the refused work means. */
export function leaveOutMeaning({ remedy, refused, pending }: Stopped): string {
  if (remedy === 'event') {
    return `You can end the session without ${refusedName(refused)}. Everything else is saved, and the review says that something is missing.`;
  }
  const steps = pending === 1 ? 'The last step is' : `The last ${String(pending)} steps are`;
  return `You can end the session anyway. ${steps} left out of the review, but your code and notes are saved as they are now.`;
}
