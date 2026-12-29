/** The topics of a problem in one line, without saying the same thing twice. */
const SAME: Readonly<Record<string, string>> = {
  bfs: 'breadth first search',
  dfs: 'depth first search',
};

/** "Sorted lists" -> sort, list: enough to see that "stack" and "stacks" are one topic. */
function roots(topic: string): string[] {
  const name = topic.toLowerCase();
  return (SAME[name] ?? name).split(/[^a-z]+/).map((word) => word.replace(/(ing|s)$/, ''));
}

/** The main topic first, then those that it does not name already. */
export function topicLine(main: string, topics: readonly string[]): string {
  const said = new Set(roots(main));
  const others = topics.filter((topic) => !roots(topic).every((root) => said.has(root)));
  return [main, ...others].join(', ');
}
