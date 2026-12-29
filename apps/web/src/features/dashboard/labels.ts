/** Words, addresses and groupings for the dashboard. */
import { DRILLS } from '../drills/area.ts';
import { drillPath, drillRef } from '../drills/drillPath.ts';
import { QUESTIONS } from '../questions/area.ts';
import { questionPath } from '../questions/questionSet.ts';
import type { Recent, Recommendation, ReviewItem, Skill, Summary } from './api.ts';

type SkillLevel = Skill['points'][number]['level'];

export function plural(count: number, word: string): string {
  return `${String(count)} ${word}${count === 1 ? '' : 's'}`;
}

export type FindingLevel = SkillLevel;

/**
 * What the rules found for one part of an explanation. They compare words, so this says what
 * was there to see and never how good it was.
 */
const LEVEL_WORDS: Readonly<Record<FindingLevel, string>> = {
  found: 'Signs found',
  partly: 'Some signs',
  unchecked: 'Not checked',
  conflict: 'Check this',
  not_observed: 'Not observed',
};

export function levelWord(level: FindingLevel): string {
  return LEVEL_WORDS[level];
}

/** For the list that explains the boxes. */
export const LEVEL_MEANINGS: Readonly<Record<FindingLevel, string>> = {
  found: 'The rules found what they look for.',
  partly: 'They found some of it.',
  unchecked: 'Something was said that they could not check.',
  conflict: 'Something did not fit the problem or your code.',
  not_observed: 'There was nothing to go on.',
};

interface Item {
  readonly module_id: string;
  readonly module_kind: string;
  readonly id: string;
  readonly position: number;
}

/** A question's or a drill's own page. */
export function itemPath(item: Item): string {
  return QUESTIONS.belongs({ kind: item.module_kind })
    ? questionPath(item.id)
    : drillPath(item.module_id, drillRef(item.module_id, item));
}

/** The longest overdue item, in a set with the others that can be worked through with it. */
export function reviewPath(items: readonly ReviewItem[]): string | null {
  const [first] = items;
  if (first === undefined) return null;
  if (QUESTIONS.belongs({ kind: first.module_kind })) {
    const ids = items.filter((i) => QUESTIONS.belongs({ kind: i.module_kind })).map((i) => i.id);
    return questionPath(first.id, ids);
  }
  // A set of drills comes from one module.
  const refs = items
    .filter((i) => i.module_id === first.module_id)
    .map((i) => drillRef(i.module_id, i));
  return drillPath(first.module_id, drillRef(first.module_id, first), refs);
}

export const DUE_SECTION = 'due-for-review';

export function targetPath(target: Recommendation['target'], due: readonly ReviewItem[]): string {
  const { kind, id, module_id, module_kind, position } = target;
  if (kind === 'reviews') return reviewPath(due) ?? `#${DUE_SECTION}`;
  if (kind === 'problem' && id !== null) return `/practice/${id}/setup`;
  if (kind === 'lesson' && id !== null) return `/learn/${module_kind ?? 'course'}/${id}`;
  if (kind === 'item' && id !== null && module_id !== null && module_kind !== null) {
    return itemPath({ id, module_id, module_kind, position: position ?? 0 });
  }
  return '/practice';
}

export function recentPath(recent: Recent): string {
  if (recent.kind === 'session') {
    return recent.status === 'active' ? `/practice/session/${recent.id}` : `/review/${recent.id}`;
  }
  const { item_id, module_id, module_kind, position } = recent;
  if (item_id === null || module_id === null || module_kind === null) return '/history';
  return itemPath({ id: item_id, module_id, module_kind, position: position ?? 0 });
}

export interface AreaTotal {
  readonly id: string;
  readonly name: string;
  readonly to: string;
  readonly done: number;
  readonly total: number;
  /** What was counted: "finished", "solved" or "answered". */
  readonly verb: string;
}

const LESSONS: readonly string[] = ['course', 'algohear', 'interviews'];

/** Learn, problems, each question module, then all the drills together. */
export function areaTotals({ modules, problems }: Summary): AreaTotal[] {
  const together = (belongs: (kind: string) => boolean) => {
    const mine = modules.filter((module) => belongs(module.kind));
    return {
      done: mine.reduce((sum, module) => sum + module.done, 0),
      total: mine.reduce((sum, module) => sum + module.total, 0),
    };
  };
  const areas: AreaTotal[] = [
    {
      id: 'learn',
      name: 'Lessons',
      to: '/learn',
      verb: 'finished',
      ...together((kind) => LESSONS.includes(kind)),
    },
    {
      id: 'problems',
      name: 'Problems',
      to: '/practice',
      verb: 'solved',
      done: problems.solved,
      total: problems.total,
    },
    ...modules
      .filter((module) => QUESTIONS.belongs(module))
      .map((module) => ({
        id: module.module_id,
        name: module.title,
        to: `/questions/${module.module_id}`,
        verb: 'answered',
        done: module.done,
        total: module.total,
      })),
    {
      id: 'drills',
      name: 'Drills',
      to: '/drills',
      verb: 'answered',
      ...together((kind) => DRILLS.belongs({ kind })),
    },
  ];
  return areas.filter((area) => area.total > 0);
}

/** True before the learner has done anything at all. */
export function isNew(summary: Summary): boolean {
  return (
    summary.recent.length === 0 &&
    summary.streak.best === 0 &&
    summary.resume === null &&
    summary.modules.every((module) => module.done === 0)
  );
}
