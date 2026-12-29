import { topicLine } from './topics.ts';

it.each([
  ['stack', ['stacks', 'strings'], 'stack, strings'],
  ['breadth-first search', ['graphs', 'BFS'], 'breadth-first search, graphs'],
  ['frequency counting', ['hashing', 'counting'], 'frequency counting, hashing'],
  ['recursion / stack', ['trees', 'recursion', 'stacks'], 'recursion / stack, trees'],
  ['linked list merging', ['linked lists', 'two pointers'], 'linked list merging, two pointers'],
  ['hash map', ['arrays', 'hashing'], 'hash map, arrays'],
  ['stack design', ['design'], 'stack design'],
])('%s with %j', (main, topics, line) => {
  expect(topicLine(main, topics)).toBe(line);
});
