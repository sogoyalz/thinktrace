/** Whether what this learner says out loud can count in their feedback. */
import { useSiteFlags } from '../auth/siteFlags.ts';
import { useConsents } from '../settings/consents.ts';

/**
 * counts: spoken words become text by themselves, and the feedback reads it.
 * ask: they could, once the learner agrees.
 * replay: this site cannot do it, so a recording is only for listening to again.
 */
export type SpokenWords = 'counts' | 'ask' | 'replay';

/** Null until it is known. */
export function useSpokenWords(): SpokenWords | null {
  const flags = useSiteFlags();
  const consents = useConsents();
  if (flags.isPending) return null;
  if (flags.data?.transcription_ready !== true) return 'replay';
  if (consents.isPending) return null;
  return consents.data?.some(({ kind }) => kind === 'transcription') === true ? 'counts' : 'ask';
}
