/** The drills as an area of the site: their sections, descriptions and addresses. */
import type { StudyArea } from '../questions/area.ts';
import { isDrillModule, pickDrills } from './api.ts';
import { drillPath, drillRef } from './drillPath.ts';

const ABOUT: Readonly<Record<string, string>> = {
  exercises: 'Explain one idea, compare two, work out a cost or list the edge cases.',
  gym: 'Short answers against the clock: 30 to 60 seconds each.',
  interruptions: 'The interviewer cuts in. Answer them, then get back on track.',
  pressure: 'A problem you solved has just changed. Say what that breaks and what you would do.',
  debugging: 'Find the bug in short code, fix it and run the cases.',
  'code-review': 'Say what you would change in someone else’s solution.',
  consistency: 'Decide whether the code does what its author says it does.',
  studio: 'Choose between approaches that all work, and say why.',
};

export const DRILLS: StudyArea = {
  root: '/drills',
  name: 'Drills',
  one: 'drill',
  many: 'drills',
  sections: [
    {
      title: 'Explaining',
      about: 'Say it out loud if you can, then compare with one good way to put it.',
      kinds: ['exercises', 'gym', 'interruptions', 'pressure'],
    },
    {
      title: 'Reading code',
      about: 'Work from code that someone else wrote.',
      kinds: ['debugging', 'code_review', 'consistency', 'studio'],
    },
  ],
  belongs: isDrillModule,
  about: ({ id, about }) => ABOUT[id] ?? about,
  path: (item) => drillPath(item.module_id, drillRef(item.module_id, item)),
  start: async ({ module, ...request }) => {
    // A set of drills always comes from one module.
    if (module === undefined) return null;
    const refs = (await pickDrills({ ...request, module })).map((item) => drillRef(module, item));
    return refs[0] === undefined ? null : drillPath(module, refs[0], refs);
  },
};
