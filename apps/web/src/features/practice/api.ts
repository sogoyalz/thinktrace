/** Problems and practice sessions: queries and changes for the practice pages. */
import { useRef } from 'react';
import {
  keepPreviousData,
  skipToken,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query';
import { api, call, patience } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';
import type { SessionEvent } from '../../lib/contracts/sessionEvents.ts';
import { useSession } from '../auth/session.ts';
import type { BatchResult } from './recorder/uploader.ts';

export type ProblemSummary = components['schemas']['ProblemSummary'];
export type ProblemDetail = components['schemas']['ProblemDetail'];
export type ProblemPage = components['schemas']['ProblemPage'];
export type SessionOut = components['schemas']['SessionOut'];
export type SessionDetail = components['schemas']['SessionDetail'];
export type SessionCreate = components['schemas']['SessionCreate'];
/** The ways to practise a problem on its setup page; the simulator has its own page. */
export type PracticeMode = ProblemDetail['modes'][number];
export type Difficulty = 'easy' | 'medium' | 'hard';

export interface ProblemFilters {
  readonly topic: string | null;
  readonly difficulty: Difficulty | null;
  readonly mode: PracticeMode | null;
  readonly q: string;
  readonly page: number;
}

export const PROBLEM_PAGE_SIZE = 12;

const keys = {
  problems: (filters: ProblemFilters, signedIn: boolean) =>
    ['problems', filters, signedIn] as const,
  problem: (id: string) => ['problem', id] as const,
  sessions: ['sessions'] as const,
  session: (id: string) => ['sessions', id] as const,
};

export function useProblems(filters: ProblemFilters) {
  const { user } = useSession();
  return useQuery({
    queryKey: keys.problems(filters, user !== null),
    queryFn: () =>
      call(
        api.GET('/api/v1/problems', {
          params: {
            query: {
              page: filters.page,
              page_size: PROBLEM_PAGE_SIZE,
              ...(filters.topic === null ? {} : { topic: filters.topic }),
              ...(filters.difficulty === null ? {} : { difficulty: filters.difficulty }),
              ...(filters.mode === null ? {} : { mode: filters.mode }),
              ...(filters.q.trim() === '' ? {} : { q: filters.q.trim() }),
            },
          },
        }),
      ),
    placeholderData: keepPreviousData,
  });
}

export function useProblem(problemId: string | undefined) {
  return useQuery({
    queryKey: keys.problem(problemId ?? ''),
    queryFn: () =>
      call(
        api.GET('/api/v1/problems/{problem_id}', {
          params: { path: { problem_id: problemId ?? '' } },
        }),
      ),
    enabled: problemId !== undefined,
    staleTime: 5 * 60 * 1000,
  });
}

export function useSessions(query: {
  problemId?: string;
  status?: 'active' | 'finished';
  page?: number;
}) {
  return useQuery({
    queryKey: [...keys.sessions, 'list', query],
    queryFn: () =>
      call(
        api.GET('/api/v1/sessions', {
          params: {
            query: {
              page: query.page ?? 1,
              page_size: 20,
              ...(query.problemId === undefined ? {} : { problem_id: query.problemId }),
              ...(query.status === undefined ? {} : { status: query.status }),
            },
          },
        }),
      ),
    placeholderData: keepPreviousData,
  });
}

function readSession(sessionId: string): Promise<SessionDetail> {
  return call(
    api.GET('/api/v1/sessions/{session_id}', { params: { path: { session_id: sessionId } } }),
  );
}

/** The newest saved work in a session, straight from the server. */
export async function readResume(sessionId: string): Promise<SessionDetail['resume']> {
  return (await readSession(sessionId)).resume;
}

export function useSessionDetail(sessionId: string | undefined) {
  return useQuery({
    queryKey: keys.session(sessionId ?? ''),
    queryFn: () => readSession(sessionId ?? ''),
    enabled: sessionId !== undefined,
    // The page keeps its own copy once recording starts. Reloading the page fetches it again, and
    // the recorder asks the server when this copy is out of date.
    staleTime: Number.POSITIVE_INFINITY,
    refetchOnWindowFocus: false,
  });
}

/** The mode of a session that a page has already loaded. Never asks the server itself. */
export function useLoadedSessionMode(sessionId: string): SessionDetail['mode'] | undefined {
  return useQuery<SessionDetail>({ queryKey: keys.session(sessionId), queryFn: skipToken }).data
    ?.mode;
}

export function useCreateSession() {
  const client = useQueryClient();
  // The same request keeps its id until it has worked. If the server started the session but its
  // answer was lost, trying again gives that session instead of a second one.
  const latest = useRef<{ key: string; id: string } | null>(null);
  return useMutation({
    mutationFn: (body: Omit<SessionCreate, 'id'>) => {
      const key = JSON.stringify(body);
      if (latest.current?.key !== key) latest.current = { key, id: crypto.randomUUID() };
      return call(api.POST('/api/v1/sessions', { body: { ...body, id: latest.current.id } }));
    },
    onSuccess: () => {
      latest.current = null;
      return client.invalidateQueries({ queryKey: ['problems'] });
    },
  });
}

export function useDeleteSession() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (sessionId: string) =>
      call(
        api.DELETE('/api/v1/sessions/{session_id}', {
          params: { path: { session_id: sessionId } },
        }),
      ),
    onSuccess: async () => {
      await Promise.all([
        client.invalidateQueries({ queryKey: keys.sessions }),
        client.invalidateQueries({ queryKey: ['problems'] }),
      ]);
    },
  });
}

export function sendEvents(
  sessionId: string,
  events: readonly SessionEvent[],
): Promise<BatchResult> {
  const size = events.reduce((sum, event) => sum + JSON.stringify(event).length, 0);
  return call(
    api.POST('/api/v1/sessions/{session_id}/events', {
      params: { path: { session_id: sessionId } },
      body: { events: events as unknown as Record<string, unknown>[] },
      signal: patience(size),
    }),
  );
}

export function finishSession(sessionId: string, lastSeq: number): Promise<SessionOut> {
  return call(
    api.POST('/api/v1/sessions/{session_id}/finish', {
      params: { path: { session_id: sessionId } },
      body: { last_seq: lastSeq },
    }),
  );
}

export function fetchJudgeBundle(problemId: string, sessionId: string) {
  return call(
    api.GET('/api/v1/problems/{problem_id}/judge-bundle', {
      params: { path: { problem_id: problemId }, query: { session_id: sessionId } },
    }),
  );
}

export { keys as practiceKeys };
