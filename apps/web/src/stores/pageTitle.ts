/** A page's own title, once it knows it ("Pair Sum: worked interview"), in place of its route's. */
import { useEffect } from 'react';
import { create } from 'zustand';

interface PageTitleState {
  readonly title: string | null;
  set: (title: string | null) => void;
}

export const usePageTitleStore = create<PageTitleState>()((set) => ({
  title: null,
  set: (title) => {
    set({ title });
  },
}));

export function usePageTitle(title: string): void {
  useEffect(() => {
    usePageTitleStore.getState().set(title);
    return () => {
      usePageTitleStore.getState().set(null);
    };
  }, [title]);
}
