/**
 * The questions and the drills work the same way: a hub, a list for each module, and short sets.
 * An area is what differs between them. The drills' own is in features/drills/area.ts.
 */
import {
  type ItemSummary,
  type ModuleSummary,
  type SetRequest,
  isQuestionModule,
  pickQuestions,
} from './api.ts';
import { SECTIONS, aboutQuestions } from './labels.ts';
import { questionPath } from './questionSet.ts';

export interface AreaSection {
  readonly title: string;
  readonly about: string;
  /** The module kinds in this section. */
  readonly kinds: readonly string[];
}

export interface StudyArea {
  /** The hub's address. A module's list is under it. */
  readonly root: string;
  readonly name: string;
  readonly one: string;
  readonly many: string;
  readonly sections: readonly AreaSection[];
  readonly belongs: (module: { readonly kind: string }) => boolean;
  readonly about: (module: Pick<ModuleSummary, 'id' | 'about'>) => string | null;
  readonly path: (item: Pick<ItemSummary, 'module_id' | 'id' | 'position'>) => string;
  /** Chooses a short set and gives the address of its first item; null when there is none. */
  readonly start: (request: SetRequest) => Promise<string | null>;
}

export const QUESTIONS: StudyArea = {
  root: '/questions',
  name: 'Questions',
  one: 'question',
  many: 'questions',
  sections: SECTIONS,
  belongs: isQuestionModule,
  about: aboutQuestions,
  path: ({ id }) => questionPath(id),
  start: async (request) => {
    const ids = await pickQuestions(request);
    return ids[0] === undefined ? null : questionPath(ids[0], ids);
  },
};
