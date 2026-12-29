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
    // Small things that nearly every page needs. In the groups below they would bring the whole
    // group along: the front page got all controls for one sentence, and Learn the recorder.
    { name: 'words', test: /[\\/]src[\\/]lib[\\/](voice|format)\.ts$/, priority: 2.5 },
    { name: 'player', test: /[\\/](useLessonPlayer|useMayPlayAudio)\.ts$/, priority: 2.5 },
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
