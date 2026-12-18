import { create } from 'zustand';

/** The last timer length chosen, kept from question to question until the page is reloaded. */
export const useTimerChoice = create<{ minutes: number }>()(() => ({ minutes: 2 }));
