/**
 * Versions of the texts people agree to. The API stores the version with each consent, so a
 * new version can be asked for again later. These texts are drafts until the owner reviews them
 * (docs/WEBSITE_BUILD_PLAN.md, decision D8 and Step 21).
 */
export const TERMS_VERSION = '2026-12-draft';
export const RECORDING_NOTICE_VERSION = '2026-12-draft';

/** What recording means, in the words shown next to every recording consent. */
export const RECORDING_NOTICE =
  'When you choose to record an answer, ThinkTrace keeps the recording with your account so it ' +
  'can give you feedback on it. Nobody else can listen to it, and you can delete it at any time.';

export const TRANSCRIPTION_NOTICE_VERSION = '2026-12-draft';

/** What turning recordings into text means, shown next to the consent for it. */
export const TRANSCRIPTION_NOTICE =
  'ThinkTrace can turn your recordings into text on its own server, so that your feedback can use ' +
  'what you said out loud. No other company gets the recording or the text, and nobody else can ' +
  'read it. Deleting a recording deletes its text too.';
