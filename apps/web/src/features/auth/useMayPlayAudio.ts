import { useSession } from './session.ts';
import { useSiteFlags } from './siteFlags.ts';

/** Whether this learner may hear audio: yes, no, or not known yet. */
export function useMayPlayAudio(): boolean | null {
  const { user, status } = useSession();
  const flags = useSiteFlags();
  if (status === 'pending') return null;
  if (user) return user.can_play_audio;
  return flags.isPending ? null : (flags.data?.audio_public ?? false);
}
