/**
 * The learner's plan (/me/plan). It is kept with the dashboard's answers, so whatever the learner
 * saves anywhere ticks it off the next time they look (app/queryClient.ts).
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';
import { DASHBOARD } from '../dashboard/key.ts';
import { SETTINGS_KEY, type Settings } from '../settings/settings.ts';

type Schemas = components['schemas'];
export type Plan = Schemas['PlanOut'];
export type PlanWeek = Schemas['PlanWeekOut'];
export type PlanStep = Schemas['PlanStepOut'];
export type PlanAnswers = Schemas['PlanIn'];
export type Aim = Plan['aim'];
export type Focus = Plan['focus'][number];
export type TaskId = Plan['ticked'][number];

const PLAN_KEY = [DASHBOARD, 'plan'] as const;

/** Null while the learner has no plan. */
export function usePlan() {
  return useQuery({
    queryKey: PLAN_KEY,
    queryFn: () => call<Plan | null>(api.GET('/api/v1/me/plan')),
    staleTime: 60_000,
  });
}

export function useSavePlan() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (answers: PlanAnswers) => call(api.PUT('/api/v1/me/plan', { body: answers })),
    onSuccess: (plan) => {
      client.setQueryData(PLAN_KEY, plan);
      // The daily goal is part of it.
      client.setQueryData<Settings>(SETTINGS_KEY, (current) =>
        current === undefined ? current : { ...current, daily_goal_minutes: plan.minutes_a_day },
      );
    },
  });
}

export function useRemovePlan() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => call(api.DELETE('/api/v1/me/plan')),
    onSuccess: () => {
      client.setQueryData(PLAN_KEY, null);
    },
  });
}

/**
 * Ticks something done outside the site. It shows at once, and goes back if it was not saved. What
 * was just pressed is kept here as well: the query cache tells its readers a moment later, and until
 * then the box would jump back.
 */
export function useTick(ticked: readonly TaskId[]) {
  const client = useQueryClient();
  const [pressed, setPressed] = useState<Partial<Record<TaskId, boolean>>>({});
  const show = (task: TaskId, done: boolean) => {
    client.setQueryData<Plan | null>(PLAN_KEY, (plan) => {
      if (!plan) return plan;
      const others = plan.ticked.filter((name) => name !== task);
      return { ...plan, ticked: done ? [...others, task] : others };
    });
  };
  const save = useMutation({
    mutationFn: ({ task, done }: { readonly task: TaskId; readonly done: boolean }) =>
      call(api.PUT('/api/v1/me/plan/tasks/{task}', { params: { path: { task } }, body: { done } })),
    scope: { id: 'plan-tasks' },
    onMutate: async ({ task, done }) => {
      await client.cancelQueries({ queryKey: PLAN_KEY });
      show(task, done);
    },
    onError: (_error, { task, done }) => {
      show(task, !done);
    },
    onSettled: (_data, _error, { task, done }) => {
      // Pressed again since then: the newer one counts.
      setPressed((now) => (now[task] === done ? { ...now, [task]: undefined } : now));
    },
  });
  return {
    error: save.error,
    isTicked: (task: TaskId) => pressed[task] ?? ticked.includes(task),
    tick: (task: TaskId, done: boolean) => {
      setPressed((now) => ({ ...now, [task]: done }));
      save.mutate({ task, done });
    },
  };
}
