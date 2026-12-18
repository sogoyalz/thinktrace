/**
 * How the learner listens, kept while they move from lesson to lesson. Null means "as in my
 * settings"; a choice made in the player lasts until the page is reloaded.
 */
import { create } from 'zustand';

interface ListeningState {
  readonly rate: number | null;
  readonly captions: boolean | null;
  readonly audio: boolean | null;
  choose: (changes: Partial<Pick<ListeningState, 'rate' | 'captions' | 'audio'>>) => void;
}

export const useListening = create<ListeningState>()((set) => ({
  rate: null,
  captions: null,
  audio: null,
  choose: (changes) => {
    set(changes);
  },
}));
