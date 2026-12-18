/** Lessons: the list, one lesson, and saving the learner's place in it. */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import type { components } from '../../lib/api/schema.ts';

export type Lesson = components['schemas']['LessonOut'];
export type LessonSummary = components['schemas']['LessonSummary'];
export type LessonTurn = components['schemas']['TurnOut'];
export type LessonKind = LessonSummary['module_kind'];
export type LessonProgress = components['schemas']['LessonProgressOut'];

export interface PlaceToSave {
  readonly index: number;
  /** true marks the lesson complete, false takes that back; left out, nothing changes. */
  readonly completed?: boolean;
  /** Let the request finish after the page has gone. */
  readonly leaving?: boolean;
}

const keys = {
  list: ['lessons'] as const,
  lesson: (id: string) => ['lesson', id] as const,
};

export function useLessons() {
  return useQuery({ queryKey: keys.list, queryFn: () => call(api.GET('/api/v1/lessons')) });
}

export function useLesson(lessonId: string) {
  return useQuery({
    queryKey: keys.lesson(lessonId),
    queryFn: () =>
      call(api.GET('/api/v1/lessons/{lesson_id}', { params: { path: { lesson_id: lessonId } } })),
  });
}

/** Saves one at a time, in order, and shows the result in the lesson and the list at once. */
export function useSavePlace(lessonId: string) {
  const client = useQueryClient();
  return useMutation({
    scope: { id: `lesson-place-${lessonId}` },
    mutationFn: ({ index, completed, leaving }: PlaceToSave) =>
      call(
        api.POST('/api/v1/lessons/{lesson_id}/progress', {
          params: { path: { lesson_id: lessonId } },
          body: { last_turn_index: index, ...(completed === undefined ? {} : { completed }) },
          keepalive: leaving === true,
        }),
      ),
    onSuccess: (progress) => {
      client.setQueryData<Lesson>(keys.lesson(lessonId), (lesson) =>
        lesson === undefined ? lesson : { ...lesson, progress },
      );
      const updated_at = new Date().toISOString();
      client.setQueryData<LessonSummary[]>(keys.list, (list) =>
        list?.map((item) =>
          item.id === lessonId ? { ...item, progress: { ...progress, updated_at } } : item,
        ),
      );
    },
  });
}
