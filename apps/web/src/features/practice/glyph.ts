/** Which drawing goes with a problem: the shape of its data, found by its topics. */
import type { GlyphName } from '../../components/ui/Glyph.tsx';

/** The first of these that a problem has decides. The more telling ones come first. */
const BY_TOPIC: readonly (readonly [string, GlyphName])[] = [
  ['grids', 'grid'],
  ['intervals', 'intervals'],
  ['fast and slow pointers', 'cycle'],
  ['linked list merging', 'merge'],
  ['frequency counting', 'counts'],
  ['sets', 'sets'],
  ['backtracking', 'branches'],
  ['dynamic programming', 'steps'],
  ['heaps', 'heap'],
  ['trees', 'tree'],
  ['graphs', 'graph'],
  ['stacks', 'stack'],
  ['queues', 'queue'],
  ['linked lists', 'list'],
  ['two pointers', 'pointers'],
  ['sliding window', 'window'],
  ['binary search', 'halves'],
  ['hashing', 'hash'],
];

export function problemGlyph(problem: {
  readonly topic: string;
  readonly topics: readonly string[];
}): GlyphName {
  const found = BY_TOPIC.find(
    ([topic]) => problem.topic === topic || problem.topics.includes(topic),
  );
  return found?.[1] ?? 'array';
}
