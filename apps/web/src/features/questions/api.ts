/**
 * Questions and drills: the modules, their lists, bookmarks, sets and saved attempts, and one
 * question. One drill is in features/drills/api.ts.
 */
import {
  type QueryClient,
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';
import { useSession } from '../auth/session.ts';

export type Question = components['schemas']['QuestionDetail'];
export type ItemSummary = components['schemas']['ItemSummary'];
export type QuestionSummary = ItemSummary;
export type QuestionKind = Question['module_kind'];
export type ModuleSummary = components['schemas']['ModuleSummary'];
export type ModuleDetail = components['schemas']['ModuleDetail'];
export type ModuleProgress = components['schemas']['ModuleProgress'];
export type ItemProgress = components['schemas']['ItemProgressOut'];
export type Attempt = components['schemas']['AttemptOut'];
export type AttemptInput = components['schemas']['AttemptIn'];
export type AttemptSaved = components['schemas']['AttemptSaved'];

export const SHOW = ['new', 'due', 'bookmarked'] as const;
export type Show = (typeof SHOW)[number];

export interface QuestionFilters {
  readonly level: string | null;
  readonly show: Show | null;
  readonly q: string;
  readonly page: number;
}

export const QUESTION_PAGE_SIZE = 20;
export const ATTEMPT_PAGE_SIZE = 5;
export const SET_SIZE = 5;

const QUESTION_KINDS: readonly string[] = [
  'knowledge',
  'resume',
  'behavioral',
  'system_design',
] satisfies QuestionKind[];

/** What the lists, attempts and bookmarks need to know about a question or a drill. */
export interface ItemKey {
  readonly module_id: string;
  readonly id: string;
}

export function isQuestionModule(module: { readonly kind: string }): boolean {
  return QUESTION_KINDS.includes(module.kind);
}

export const ROOT = 'questions';
export const keys = {
  modules: [ROOT, 'modules'] as const,
  module: (id: string) => [ROOT, 'module', id] as const,
  progress: [ROOT, 'progress'] as const,
  list: (id: string, filters: QuestionFilters, signedIn: boolean) =>
    [ROOT, 'list', id, filters, signedIn] as const,
  question: (id: string) => [ROOT, 'question', id] as const,
  drill: (moduleId: string, ref: string) => [ROOT, 'drill', moduleId, ref] as const,
  attempts: (item: ItemKey, page: number) =>
    [ROOT, 'attempts', item.module_id, item.id, page] as const,
};

/** The modules of one area of the site: questions or drills. */
export function useModules(belongs: (module: ModuleSummary) => boolean) {
  return useQuery({
    queryKey: keys.modules,
    queryFn: () => call(api.GET('/api/v1/modules')),
    select: (modules) => modules.filter(belongs),
  });
}

export function useQuestionModule(moduleId: string) {
  return useQuery({
    queryKey: keys.module(moduleId),
    queryFn: () =>
      call(api.GET('/api/v1/modules/{module_id}', { params: { path: { module_id: moduleId } } })),
  });
}

/** The signed-in learner's counts for each module; not asked for when signed out. */
export function useModuleProgress() {
  const { user } = useSession();
  return useQuery({
    queryKey: keys.progress,
    queryFn: () => call(api.GET('/api/v1/progress/modules')),
    enabled: user !== null,
  });
}

export function useQuestionList(moduleId: string, filters: QuestionFilters) {
  const { user, status } = useSession();
  return useQuery({
    queryKey: keys.list(moduleId, filters, user !== null),
    queryFn: () =>
      call(
        api.GET('/api/v1/modules/{module_id}/items', {
          params: {
            path: { module_id: moduleId },
            query: {
              page: filters.page,
              page_size: QUESTION_PAGE_SIZE,
              ...(filters.level === null ? {} : { level: filters.level }),
              ...(filters.show === null || user === null ? {} : { show: filters.show }),
              ...(filters.q.trim() === '' ? {} : { q: filters.q.trim() }),
            },
          },
        }),
      ),
    // Whether someone is signed in decides what the list holds.
    enabled: status !== 'pending',
    placeholderData: keepPreviousData,
  });
}

export function useQuestion(itemId: string) {
  return useQuery({
    queryKey: keys.question(itemId),
    queryFn: () =>
      call(api.GET('/api/v1/questions/{item_id}', { params: { path: { item_id: itemId } } })),
  });
}

export function useAttempts(item: ItemKey, page: number) {
  return useQuery({
    queryKey: keys.attempts(item, page),
    queryFn: () =>
      call(
        api.GET('/api/v1/modules/{module_id}/items/{item_id}/attempts', {
          params: {
            path: { module_id: item.module_id, item_id: item.id },
            query: { page, page_size: ATTEMPT_PAGE_SIZE },
          },
        }),
      ),
    placeholderData: keepPreviousData,
  });
}

function isOneItem(queryKey: readonly unknown[]): boolean {
  return queryKey[0] === ROOT && (queryKey[1] === 'question' || queryKey[1] === 'drill');
}

/** Lists and counts depend on progress and bookmarks, so they are read again after a change. */
function refreshLists(client: QueryClient) {
  return client.invalidateQueries({
    predicate: ({ queryKey }) => queryKey[0] === ROOT && !isOneItem(queryKey),
  });
}

/** Changes a question or drill that is already loaded, without asking for it again. */
function changeItem(client: QueryClient, item: ItemKey, changes: Partial<ItemSummary>) {
  client.setQueriesData<ItemSummary>(
    { predicate: ({ queryKey }) => isOneItem(queryKey) },
    (loaded) =>
      loaded?.id === item.id && loaded.module_id === item.module_id
        ? { ...loaded, ...changes }
        : loaded,
  );
}

/** Sending the same attempt again is safe: the API knows it by its id. */
export function useSaveAttempt(item: ItemKey) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (attempt: AttemptInput): Promise<AttemptSaved> =>
      call(
        api.POST('/api/v1/modules/{module_id}/items/{item_id}/attempts', {
          params: { path: { module_id: item.module_id, item_id: item.id } },
          body: attempt,
        }),
      ),
    onSuccess: ({ progress }) => {
      changeItem(client, item, { progress });
      void refreshLists(client);
    },
  });
}

export function useBookmark(item: ItemKey) {
  const client = useQueryClient();
  return useMutation({
    scope: { id: `bookmark-${item.module_id}-${item.id}` },
    mutationFn: async (on: boolean) => {
      const options = { params: { path: { module_id: item.module_id, item_id: item.id } } };
      const path = '/api/v1/modules/{module_id}/items/{item_id}/bookmark';
      await call(on ? api.PUT(path, options) : api.DELETE(path, options));
    },
    onSuccess: (_, on) => {
      changeItem(client, item, { bookmarked: on });
      return refreshLists(client);
    },
  });
}

export interface SetRequest {
  readonly pick: 'random' | 'due';
  /** One module, or all of them. */
  readonly module?: string;
  readonly level?: string | null;
}

/** A few question ids to work through. */
export async function pickQuestions({ pick, module, level }: SetRequest) {
  const set = await call(
    api.GET('/api/v1/question-sets', {
      params: {
        query: {
          pick,
          count: SET_SIZE,
          ...(module === undefined ? {} : { module }),
          ...(level == null ? {} : { level }),
        },
      },
    }),
  );
  return set.ids;
}
