/**
 * Versions of the texts people agree to. The API stores the version with each consent, so a
 * new version can be asked for again later, and refuses versions it does not know. Change them
 * in packages/contracts/legal-versions.json when a text changes in meaning.
 */
import versions from '../../../../packages/contracts/legal-versions.json';

export const TERMS_VERSION = versions.terms.current;
export const RECORDING_NOTICE_VERSION = versions.recording.current;

/** What recording means, in the words shown next to every recording consent. */
export const RECORDING_NOTICE =
  'When you choose to record an answer, ThinkTrace keeps the recording with your account so that ' +
  'you can listen to it again. Your feedback uses what you said only if you also agree to have ' +
  'recordings turned into text. Nobody else can listen to it, and you can delete it at any time.';

export const TRANSCRIPTION_NOTICE_VERSION = versions.transcription.current;

/** What turning recordings into text means, shown next to the consent for it. */
export const TRANSCRIPTION_NOTICE =
  'ThinkTrace can turn your recordings into text on its own server, so that your feedback can use ' +
  'what you said out loud. No other company gets the recording or the text, and nobody else can ' +
  'read it. Deleting a recording deletes its text too.';
