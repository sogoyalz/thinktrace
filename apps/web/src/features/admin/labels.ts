/** Plain words for what the admin API sends as codes. */
import type { BadgeTone } from '../../components/ui/Badge.tsx';
import type { ClipReviewStatus, Flag, JobStatus, Release, ReportedClip } from './api.ts';

interface Label {
  readonly text: string;
  readonly tone: BadgeTone;
}

export const RELEASE_STATUS: Readonly<Record<Release['status'], Label>> = {
  active: { text: 'Active', tone: 'success' },
  staged: { text: 'Staged', tone: 'info' },
  retired: { text: 'Retired', tone: 'neutral' },
};

export const REVIEW_STATUS: Readonly<Record<ClipReviewStatus, Label>> = {
  unheard: { text: 'Not heard', tone: 'neutral' },
  ok: { text: 'OK', tone: 'success' },
  retake_wanted: { text: 'Retake wanted', tone: 'danger' },
};

export const JOB_STATUS: Readonly<Record<JobStatus, Label>> = {
  queued: { text: 'Waiting', tone: 'info' },
  running: { text: 'Running', tone: 'mark' },
  done: { text: 'Done', tone: 'success' },
  failed: { text: 'Failed', tone: 'danger' },
  cancelled: { text: 'Cancelled', tone: 'neutral' },
};

/** What the automatic transcript check found. */
export const TRANSCRIPT_CHECK: Readonly<Record<string, Label>> = {
  PASS: { text: 'Matches the script', tone: 'neutral' },
  PASS_WITH_MINOR_VARIATION: { text: 'Small difference', tone: 'neutral' },
  REVIEW_REQUIRED: { text: 'Check by ear', tone: 'warning' },
  POSSIBLE_TRUNCATION: { text: 'May be cut short', tone: 'warning' },
  POSSIBLE_TECHNICAL_ERROR: { text: 'May be faulty', tone: 'warning' },
};

export const REPORT_REASON: Readonly<Record<ReportedClip['reports'][number]['reason'], string>> = {
  wrong_word: 'Wrong or missing words',
  quality: 'Hard to hear',
  other: 'Something else',
};

const JOB_KINDS: Readonly<Record<string, string>> = {
  'recording.finalize': 'Prepare a recording',
  'storage.delete': 'Delete files',
  'session.evaluate': 'Write feedback',
};

export function jobName(kind: string): string {
  return JOB_KINDS[kind] ?? kind;
}

export const FLAGS: Readonly<Record<Flag['key'], { name: string; hint: string }>> = {
  MAINTENANCE: {
    name: 'Maintenance mode',
    hint: 'Only admins can use the site. Everyone else is asked to come back later.',
  },
  SIGNUP_MODE: { name: 'Sign-up', hint: 'Who can create an account.' },
  AUDIO_PUBLIC: {
    name: 'Audio for everyone',
    hint: 'Every visitor can hear the clips. When off, only admins and audio testers can.',
  },
  AUDIO_TESTERS: {
    name: 'Audio testers',
    hint: 'These accounts can hear the clips while audio is not public. Separate e-mail addresses with commas.',
  },
  TRANSCRIPTION: {
    name: 'Transcription',
    hint: 'Turns recorded answers into text, when the server is set up for it.',
  },
};

/** "full-interview" -> "Full interview". */
export function words(code: string): string {
  const text = code.replaceAll(/[-_]/g, ' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
}

const NUMBER = new Intl.NumberFormat('en-GB');

export function count(value: number, word?: string): string {
  const text = NUMBER.format(value);
  return word === undefined ? text : `${text} ${word}${value === 1 ? '' : 's'}`;
}
