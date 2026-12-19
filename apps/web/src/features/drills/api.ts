/** One drill, and short sets of them. Lists, attempts and bookmarks are in features/questions. */
import { useQuery } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';
import { SET_SIZE, type SetRequest, keys } from '../questions/api.ts';

export type Drill = components['schemas']['DrillDetail'];
export type DrillKind = Drill['module_kind'];
export type DrillPlace = components['schemas']['DrillPlace'];
export type DrillResponse = components['schemas']['DrillResponse'];
export type Finding = components['schemas']['FindingIn'];

const DRILL_KINDS: readonly string[] = [
  'exercises',
  'gym',
  'interruptions',
  'pressure',
  'debugging',
  'code_review',
  'consistency',
  'studio',
] satisfies DrillKind[];

export function isDrillModule(module: { readonly kind: string }): boolean {
  return DRILL_KINDS.includes(module.kind);
}

/** `ref` is the drill's id, or its number in the module. */
export function useDrill(moduleId: string, ref: string) {
  return useQuery({
    queryKey: keys.drill(moduleId, ref),
    queryFn: () =>
      call(
        api.GET('/api/v1/drills/{module_id}/{ref}', {
          params: { path: { module_id: moduleId, ref } },
        }),
      ),
  });
}

/** A few drills from one module to work through. */
export async function pickDrills({
  pick,
  module,
  level,
}: SetRequest & { readonly module: string }): Promise<readonly DrillPlace[]> {
  const set = await call(
    api.GET('/api/v1/drill-sets', {
      params: {
        query: { module, pick, count: SET_SIZE, ...(level == null ? {} : { level }) },
      },
    }),
  );
  return set.items;
}
