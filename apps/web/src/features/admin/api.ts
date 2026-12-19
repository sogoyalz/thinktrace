/** Everything the admin pages read and change. The API checks that the reader is an admin. */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components, operations } from '../../lib/api/schema.ts';

type Schemas = components['schemas'];
export type Overview = Schemas['OverviewOut'];
export type DayCount = Schemas['DayCount'];
export type Release = Schemas['ReleaseOut'];
export type Clip = Schemas['AdminClipOut'];
export type ClipReviewStatus = Clip['review']['status'];
export type ReportedClip = Schemas['ReportedClip'];
export type AdminUser = Schemas['AdminUserOut'];
export type Job = Schemas['JobOut'];
export type JobStatus = Job['status'];
export type Flag = Schemas['FlagOut'];
export type FlagChange = Schemas['FlagPatch'];
export type Dispute = Schemas['DisputeAdminOut'];

type ClipQuery = NonNullable<
  operations['list_clips_api_v1_admin_clips_get']['parameters']['query']
>;
export type ClipFilters = Omit<ClipQuery, 'page' | 'page_size'>;
type UserQuery = NonNullable<
  operations['list_users_api_v1_admin_users_get']['parameters']['query']
>;

const ADMIN = 'admin';
export const PAGE_SIZE = 20;

export function useOverview() {
  return useQuery({
    queryKey: [ADMIN, 'overview'],
    queryFn: () => call(api.GET('/api/v1/admin/overview')),
    staleTime: 0,
  });
}

export function useStats(days: number) {
  return useQuery({
    queryKey: [ADMIN, 'stats', days],
    queryFn: () => call(api.GET('/api/v1/admin/sessions/stats', { params: { query: { days } } })),
    placeholderData: keepPreviousData,
  });
}

export function useBudget() {
  return useQuery({
    queryKey: [ADMIN, 'budget'],
    queryFn: () => call(api.GET('/api/v1/admin/budget')),
  });
}

// --- content -----------------------------------------------------------------------------------

export function useReleases() {
  return useQuery({
    queryKey: [ADMIN, 'releases'],
    queryFn: () => call(api.GET('/api/v1/admin/content/releases')),
  });
}

export function useActivateRelease() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      call(
        api.POST('/api/v1/admin/content/releases/{release_id}/activate', {
          params: { path: { release_id: id } },
        }),
      ),
    // Everything the site has read came from the release before.
    onSuccess: () => client.invalidateQueries(),
  });
}

export function useReleaseModules(releaseId: string) {
  return useQuery({
    queryKey: [ADMIN, 'release', releaseId, 'modules'],
    queryFn: () =>
      call(
        api.GET('/api/v1/admin/content/releases/{release_id}/modules', {
          params: { path: { release_id: releaseId } },
        }),
      ),
  });
}

export interface ItemFilters {
  readonly module?: string;
  readonly q?: string;
  readonly page: number;
}

export function useReleaseItems(releaseId: string, filters: ItemFilters) {
  return useQuery({
    queryKey: [ADMIN, 'release', releaseId, 'items', filters],
    queryFn: () =>
      call(
        api.GET('/api/v1/admin/content/releases/{release_id}/items', {
          params: { path: { release_id: releaseId }, query: { ...filters, page_size: PAGE_SIZE } },
        }),
      ),
    placeholderData: keepPreviousData,
  });
}

export function useReleaseItem(releaseId: string, moduleId: string, itemId: string) {
  return useQuery({
    queryKey: [ADMIN, 'release', releaseId, 'item', moduleId, itemId],
    queryFn: () =>
      call(
        api.GET('/api/v1/admin/content/releases/{release_id}/modules/{module_id}/items/{item_id}', {
          params: { path: { release_id: releaseId, module_id: moduleId, item_id: itemId } },
        }),
      ),
  });
}

export function useReleaseProblems(releaseId: string) {
  return useQuery({
    queryKey: [ADMIN, 'release', releaseId, 'problems'],
    queryFn: () =>
      call(
        api.GET('/api/v1/admin/content/releases/{release_id}/problems', {
          params: { path: { release_id: releaseId } },
        }),
      ),
  });
}

export function useReleaseProblem(releaseId: string, problemId: string) {
  return useQuery({
    queryKey: [ADMIN, 'release', releaseId, 'problem', problemId],
    queryFn: () =>
      call(
        api.GET('/api/v1/admin/content/releases/{release_id}/problems/{problem_id}', {
          params: { path: { release_id: releaseId, problem_id: problemId } },
        }),
      ),
  });
}

// --- clips -------------------------------------------------------------------------------------

export function useClips(filters: ClipFilters, page: number) {
  return useQuery({
    queryKey: [ADMIN, 'clips', filters, page],
    queryFn: () =>
      call(
        api.GET('/api/v1/admin/clips', {
          params: { query: { ...filters, page, page_size: PAGE_SIZE } },
        }),
      ),
    placeholderData: keepPreviousData,
    // A reviewed clip stays where it is until the reader asks for a fresh list.
    staleTime: Infinity,
    gcTime: 0,
  });
}

export function useClipFilterOptions() {
  return useQuery({
    queryKey: [ADMIN, 'clip-filters'],
    queryFn: () => call(api.GET('/api/v1/admin/clips/filters')),
  });
}

export function exportClips(filters: ClipFilters) {
  return call(api.GET('/api/v1/admin/clips/export', { params: { query: filters } }));
}

interface ClipReview {
  readonly id: string;
  readonly status: ClipReviewStatus;
  readonly note: string | null;
}

export function useReviewClip() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status, note }: ClipReview) =>
      call(
        api.PATCH('/api/v1/admin/clips/{asset_id}', {
          params: { path: { asset_id: id } },
          body: { status, note },
        }),
      ),
    onSuccess: (saved) => {
      client.setQueriesData<Schemas['Page_AdminClipOut_']>(
        { queryKey: [ADMIN, 'clips'] },
        (page) =>
          page && {
            ...page,
            items: page.items.map((clip) => (clip.asset_id === saved.asset_id ? saved : clip)),
          },
      );
      void client.invalidateQueries({ queryKey: [ADMIN, 'clip-filters'] });
    },
  });
}

export function useClipReports(status: ReportedClip['status'], page: number) {
  return useQuery({
    queryKey: [ADMIN, 'clip-reports', status, page],
    queryFn: () =>
      call(
        api.GET('/api/v1/admin/clip-reports', {
          params: { query: { status, page, page_size: PAGE_SIZE } },
        }),
      ),
    placeholderData: keepPreviousData,
  });
}

export function useAnswerReports() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: 'resolved' | 'dismissed' }) =>
      call(
        api.PATCH('/api/v1/admin/clip-reports/{asset_id}', {
          params: { path: { asset_id: id } },
          body: { status },
        }),
      ),
    onSuccess: () => client.invalidateQueries({ queryKey: [ADMIN] }),
  });
}

// --- people ------------------------------------------------------------------------------------

export function useUsers(query: UserQuery) {
  return useQuery({
    queryKey: [ADMIN, 'users', query],
    queryFn: () =>
      call(
        api.GET('/api/v1/admin/users', { params: { query: { ...query, page_size: PAGE_SIZE } } }),
      ),
    placeholderData: keepPreviousData,
  });
}

export function useChangeUser() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...body }: { id: string } & Schemas['AdminUserPatch']) =>
      call(api.PATCH('/api/v1/admin/users/{user_id}', { params: { path: { user_id: id } }, body })),
    onSuccess: () => client.invalidateQueries({ queryKey: [ADMIN] }),
  });
}

export function useResendVerification() {
  return useMutation({
    mutationFn: (id: string) =>
      call(
        api.POST('/api/v1/admin/users/{user_id}/resend-verification', {
          params: { path: { user_id: id } },
        }),
      ),
  });
}

export function useDisputes(status: Dispute['status'], page: number) {
  return useQuery({
    queryKey: [ADMIN, 'disputes', status, page],
    queryFn: () =>
      call(
        api.GET('/api/v1/admin/disputes', {
          params: { query: { status, page, page_size: PAGE_SIZE } },
        }),
      ),
    placeholderData: keepPreviousData,
  });
}

export function useAnswerDispute() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: 'accepted' | 'rejected' }) =>
      call(
        api.PATCH('/api/v1/admin/disputes/{finding_id}', {
          params: { path: { finding_id: id } },
          body: { status },
        }),
      ),
    onSuccess: () => client.invalidateQueries({ queryKey: [ADMIN] }),
  });
}

// --- running the site --------------------------------------------------------------------------

export function useJobs(status: JobStatus | null, page: number) {
  return useQuery({
    queryKey: [ADMIN, 'jobs', status, page],
    queryFn: () =>
      call(
        api.GET('/api/v1/admin/jobs', {
          params: { query: { ...(status === null ? {} : { status }), page, page_size: PAGE_SIZE } },
        }),
      ),
    placeholderData: keepPreviousData,
    staleTime: 0,
  });
}

export function useChangeJob() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, action }: { id: string; action: 'retry' | 'cancel' }) => {
      const params = { path: { job_id: id } };
      return action === 'retry'
        ? call(api.POST('/api/v1/admin/jobs/{job_id}/retry', { params }))
        : call(api.POST('/api/v1/admin/jobs/{job_id}/cancel', { params }));
    },
    onSettled: () => client.invalidateQueries({ queryKey: [ADMIN] }),
  });
}

export function useFlags() {
  return useQuery({
    queryKey: [ADMIN, 'flags'],
    queryFn: () => call(api.GET('/api/v1/admin/flags')),
  });
}

export function useChangeFlag() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: FlagChange) => call(api.PATCH('/api/v1/admin/flags', { body })),
    onSuccess: (flags) => {
      client.setQueryData([ADMIN, 'flags'], flags);
      void client.invalidateQueries({ queryKey: ['site', 'flags'] });
    },
  });
}

export function useAudit(action: string, targetId: string, page: number) {
  return useQuery({
    queryKey: [ADMIN, 'audit', action, targetId, page],
    queryFn: () =>
      call(
        api.GET('/api/v1/admin/audit', {
          params: {
            query: {
              ...(action === '' ? {} : { action }),
              ...(targetId === '' ? {} : { target_id: targetId }),
              page,
              page_size: PAGE_SIZE,
            },
          },
        }),
      ),
    placeholderData: keepPreviousData,
    staleTime: 0,
  });
}
