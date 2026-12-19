/** A finished session's feedback and events, and the example sessions to compare it with. */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';
import type { SessionEvent } from '../../lib/contracts/sessionEvents.ts';

export type Review = components['schemas']['ReviewOut'];
export type Finding = components['schemas']['FindingOut'];
export type DemoSummary = components['schemas']['DemoSummary'];
export type Demo = components['schemas']['DemoDetail'];

const EVENTS_AT_ONCE = 500;
const CHECK_AGAIN_MS = 2000;
/** The most the API gives at once. There are 35. */
const ALL_DEMOS = 50;

const keys = {
  review: (id: string) => ['review', id] as const,
  events: (id: string) => ['review', id, 'events'] as const,
  demos: (problemId: string | null) => ['demos', problemId] as const,
  demo: (id: string) => ['demo', id] as const,
};

/** The feedback, asked for again until it is ready. */
export function useReview(sessionId: string) {
  return useQuery({
    queryKey: keys.review(sessionId),
    queryFn: () =>
      call(
        api.GET('/api/v1/sessions/{session_id}/review', {
          params: { path: { session_id: sessionId } },
        }),
      ),
    refetchInterval: ({ state }) => (state.data?.status === 'working' ? CHECK_AGAIN_MS : false),
  });
}

async function readEvents(sessionId: string): Promise<SessionEvent[]> {
  const events: SessionEvent[] = [];
  let after: number | null = 0;
  while (after !== null) {
    const page: components['schemas']['EventPage'] = await call(
      api.GET('/api/v1/sessions/{session_id}/events', {
        params: {
          path: { session_id: sessionId },
          query: { after_seq: after, limit: EVENTS_AT_ONCE },
        },
      }),
    );
    // The API checked each one against the contract when it was saved.
    events.push(...(page.events as unknown as SessionEvent[]));
    after = page.next_after_seq;
  }
  return events;
}

export function useSessionEvents(sessionId: string) {
  return useQuery({
    queryKey: keys.events(sessionId),
    queryFn: () => readEvents(sessionId),
    // A finished session does not change.
    staleTime: Number.POSITIVE_INFINITY,
  });
}

export function useAskForFeedback(sessionId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () =>
      call(
        api.POST('/api/v1/sessions/{session_id}/evaluate', {
          params: { path: { session_id: sessionId } },
        }),
      ),
    onSuccess: (review) => {
      client.setQueryData(keys.review(sessionId), review);
    },
  });
}

export function useDispute(sessionId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) =>
      call(
        api.POST('/api/v1/findings/{finding_id}/dispute', {
          params: { path: { finding_id: id } },
          body: { reason },
        }),
      ),
    onSuccess: ({ id, dispute_status, dispute_reason }) => {
      client.setQueryData<Review>(keys.review(sessionId), (review) =>
        review === undefined
          ? review
          : {
              ...review,
              findings: review.findings.map((finding) =>
                finding.id === id ? { ...finding, dispute_status, dispute_reason } : finding,
              ),
            },
      );
    },
  });
}

export function useDemos(problemId: string | null = null) {
  return useQuery({
    queryKey: keys.demos(problemId),
    queryFn: () =>
      call(
        api.GET('/api/v1/demos', {
          params: {
            query: {
              page_size: ALL_DEMOS,
              ...(problemId === null ? {} : { problem_id: problemId }),
            },
          },
        }),
      ),
    staleTime: 5 * 60 * 1000,
  });
}

export function useDemo(demoId: string) {
  return useQuery({
    queryKey: keys.demo(demoId),
    queryFn: () =>
      call(api.GET('/api/v1/demos/{demo_id}', { params: { path: { demo_id: demoId } } })),
    staleTime: 5 * 60 * 1000,
  });
}
