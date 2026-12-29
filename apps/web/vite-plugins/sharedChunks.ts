/**
 * Which modules travel together. Left alone, the bundler makes a file of every one that a different
 * set of pages uses: a question asked for 30 files of 1 kB, six at a time, which took a second on
 * a slow phone.
 */
import type { Rolldown } from 'vite';

export const sharedChunks: Rolldown.OutputOptions['codeSplitting'] = {
  groups: [
    // What the first script needs stays with it, so that the groups below cannot make it larger.
    { name: 'first', tags: ['$initial'], priority: 3 },
    // Questions, drills and the practice room all record.
    {
      name: 'recording',
      test: /[\\/]src[\\/](features[\\/]recordings|lib[\\/]recorder)[\\/]/,
      priority: 2,
    },
    // Fields, tabs, badges and the like.
    { name: 'controls', test: /[\\/]src[\\/](components|lib)[\\/]/, minShareCount: 4, priority: 1 },
  ],
};
