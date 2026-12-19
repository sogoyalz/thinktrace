/**
 * The dashboard's panels. Each one loads on its own, so one that fails leaves the others. An
 * answer is kept for a minute, or until the learner saves something (app/queryClient.ts).
 */
import { useQuery } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';
import { DASHBOARD } from './key.ts';

type Schemas = components['schemas'];
export type Summary = Schemas['SummaryOut'];
export type Activity = Schemas['ActivityOut'];
export type Day = Schemas['DayOut'];
export type Skills = Schemas['SkillsOut'];
export type Skill = Schemas['SkillOut'];
export type ReviewQueue = Schemas['ReviewQueueOut'];
export type ReviewItem = Schemas['ReviewItemOut'];
export type Recommendation = Schemas['RecommendationOut'];
export type Recent = Schemas['RecentOut'];

const staleTime = 60_000;

export function useSummary() {
  return useQuery({
    queryKey: [DASHBOARD, 'summary'],
    queryFn: () => call(api.GET('/api/v1/dashboard/summary')),
    staleTime,
  });
}

export function useActivity() {
  return useQuery({
    queryKey: [DASHBOARD, 'activity'],
    queryFn: () => call(api.GET('/api/v1/dashboard/activity')),
    staleTime,
  });
}

export function useSkills() {
  return useQuery({
    queryKey: [DASHBOARD, 'skills'],
    queryFn: () => call(api.GET('/api/v1/dashboard/skills')),
    staleTime,
  });
}

export function useReviewQueue() {
  return useQuery({
    queryKey: [DASHBOARD, 'review-queue'],
    queryFn: () => call(api.GET('/api/v1/dashboard/review-queue')),
    staleTime,
  });
}

export function useRecommendations() {
  return useQuery({
    queryKey: [DASHBOARD, 'recommendations'],
    queryFn: () => call(api.GET('/api/v1/dashboard/recommendations')),
    staleTime,
  });
}
