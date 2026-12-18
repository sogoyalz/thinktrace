/**
 * A short set of questions to work through, kept in the address (?set=id,id,id), so it
 * survives a reload and the Back button.
 */
const SLUG = /^[a-z0-9][a-z0-9._-]*$/;
const MAX_SET = 20;

export function questionPath(id: string, set: readonly string[] = []): string {
  const path = `/questions/item/${id}`;
  return set.length === 0 ? path : `${path}?set=${set.join(',')}`;
}

export interface SetPlace {
  readonly ids: readonly string[];
  /** This question's place, from 1. */
  readonly number: number;
  readonly next: string | null;
}

/** Where a question is in the set in the address; null when it is not part of one. */
export function placeInSet(id: string, set: string | null): SetPlace | null {
  const ids = [...new Set((set ?? '').split(','))]
    .filter((item) => SLUG.test(item))
    .slice(0, MAX_SET);
  const at = ids.indexOf(id);
  return at < 0 ? null : { ids, number: at + 1, next: ids[at + 1] ?? null };
}
