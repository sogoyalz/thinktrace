/** The drill that practises the same thing as a course chapter's exercise. */
export interface ChapterDrill {
  readonly path: string;
  readonly name: string;
}

const drill = (path: string, name: string): ChapterDrill => ({ path: `/drills/${path}`, name });

export const CHAPTER_DRILLS: Readonly<Record<string, ChapterDrill>> = {
  'course-01-technical-interviews': drill(
    'gym/explain30-pair-sum',
    'explain an approach in 30 seconds',
  ),
  'course-02-understanding-the-problem': drill(
    'interruptions/intr-confirm-understanding',
    'say exactly what you will return',
  ),
  'course-03-initial-approach': drill(
    'gym/explain30-sorted-search',
    'explain binary search in 30 seconds',
  ),
  'course-04-thinking-aloud': drill(
    'interruptions/intr-silence-check',
    'answer “What are you thinking right now?”',
  ),
  'course-05-brute-force': drill(
    'interruptions/intr-devil-advocate',
    'answer “Why not just use brute force?”',
  ),
  'course-06-optimization': drill(
    'code-review/cr-duplicate-nested',
    'find the repeated work in a slow solution',
  ),
  'course-07-data-structures': drill(
    'exercises/ex-compare-1-04',
    'compare a sorted array with a hash map',
  ),
  'course-08-recursion': drill('exercises/ex-verbal-3-04', 'explain the depth of a tree'),
  'course-09-dynamic-programming': drill('exercises/ex-verbal-5-05', 'choose a state'),
  'course-10-correctness': drill(
    'gym/correctness-two-pointers',
    'argue that a search cannot miss the answer',
  ),
  'course-11-complexity': drill('exercises/ex-complexity-1-01', 'work out the cost of two loops'),
  'course-12-testing': drill('exercises/ex-edge-1-02', 'list the edge cases of a binary search'),
  'course-13-recovering': drill('debugging/self-pair', 'find a failing input, the cause and a fix'),
  'course-14-uncertainty': drill('gym/uncertainty-edge', 'say what you are unsure of'),
  'course-15-defending': drill('gym/defend-hash', 'defend your choice of a hash map'),
  'course-16-completing': drill('gym/summary-merge', 'sum up a solution in three sentences'),
};
