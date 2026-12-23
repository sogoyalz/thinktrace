/** Filters and the page number kept in the address, so a list can be reloaded or shared. */
import { useSearchParams } from 'react-router';

export function useFilters() {
  const [params, setParams] = useSearchParams();
  const page = Math.max(1, Number.parseInt(params.get('page') ?? '1', 10) || 1);

  /** Change some filters. Any change but the page itself goes back to page 1. */
  function set(changes: Readonly<Record<string, string | null>>, replace = false) {
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        if (!('page' in changes)) next.delete('page');
        for (const [key, value] of Object.entries(changes)) {
          if (value === null || value === '') next.delete(key);
          else next.set(key, value);
        }
        return next;
      },
      { replace },
    );
  }

  return {
    page,
    get: (key: string) => params.get(key) ?? '',
    /** The value when it is one of the choices, or null. */
    choice: <V extends string>(key: string, choices: readonly V[]): V | null =>
      choices.find((value) => value === params.get(key)) ?? null,
    set,
    setPage: (value: number) => {
      set({ page: value === 1 ? null : String(value) });
    },
    /** The same, in place of the page the reader is on (see useLastPage). */
    replacePage: (value: number) => {
      set({ page: value === 1 ? null : String(value) }, true);
    },
  };
}
