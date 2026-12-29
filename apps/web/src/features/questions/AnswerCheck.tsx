/**
 * What the rules found when they compared a saved answer with its points. They compare words, so
 * the page never says that a point was right, or that one they did not find is missing.
 */
import { type AutoCheck, pointsFound } from './check.ts';
import type { Checklist } from './content.ts';

interface AnswerCheckProps {
  readonly check: AutoCheck | null;
  readonly lists: readonly Checklist[];
}

function Quote({ children }: { readonly children: string }) {
  return (
    <blockquote className="border-l-2 border-rule pl-3 [overflow-wrap:anywhere] text-graphite">
      {children}
    </blockquote>
  );
}

export function AnswerCheck({ check, lists }: AnswerCheckProps) {
  const found = pointsFound(check);
  if (check?.points == null || found === null) return null;
  const { points, mistakes } = check;
  const total = lists.reduce((sum, list) => sum + list.points.length, 0);
  const covered = lists.flatMap((list) =>
    (points[list.id] ?? []).flatMap(({ point, quote }) => {
      const words = list.points[point];
      return words === undefined ? [] : [{ key: `${list.id}-${String(point)}`, words, quote }];
    }),
  );
  return (
    <section aria-labelledby="check-result-heading" className="flex flex-col gap-4">
      <div className="flex flex-col gap-1">
        <h2 id="check-result-heading" className="text-xl">
          What we found in your words
        </h2>
        <p>
          {!check.readable
            ? 'The words are in an order that could not be read as sentences, so they were not compared.'
            : check.only_names
              ? 'You named things, and said nothing about them yet. A list of terms is a start: write one sentence about the most important one.'
              : found === 0
                ? 'None of the points turned up in the words you used.'
                : `Words from ${String(found)} of ${String(total)} points turned up.`}{' '}
          This check only compares words. It can miss a point you made in your own way, and it
          cannot tell whether you explained one well. Your own ticks are what we keep.
        </p>
      </div>
      {covered.length > 0 && (
        <ul aria-label="Points found" className="flex flex-col gap-4">
          {covered.map(({ key, words, quote }) => (
            <li key={key} className="flex flex-col gap-1">
              <p className="font-semibold">{words}</p>
              <Quote>{quote}</Quote>
            </li>
          ))}
        </ul>
      )}
      {mistakes.length > 0 && (
        <div className="flex flex-col gap-2">
          <h3 className="text-lg">Worth a second look</h3>
          <p>These words are close to a common mistake. You may have meant something else.</p>
          <ul aria-label="Worth a second look" className="flex flex-col gap-4">
            {mistakes.map(({ mistake, quote }) => (
              <li key={mistake} className="flex flex-col gap-1">
                <p className="font-semibold">{mistake}</p>
                <Quote>{quote}</Quote>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
