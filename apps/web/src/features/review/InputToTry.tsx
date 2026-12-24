/**
 * An input on which a well-known wrong idea fails, and one way to argue that a solution is right.
 * The rules cannot tell whether a reason holds, so this lets the learner find out. It is closed
 * at first: finding such an input alone is the better exercise, and it gives something away.
 */
import { showValue } from '../practice/problem.ts';
import type { Review } from './api.ts';

export function InputToTry({ compare }: { readonly compare: NonNullable<Review['compare']> }) {
  const given = Object.entries(compare.input).map(
    ([name, value]) => `${name} = ${showValue(value)}`,
  );
  return (
    <details>
      <summary className="cursor-pointer font-semibold text-pen">Show me an input to try</summary>
      <div className="mt-2 flex max-w-prose flex-col gap-2">
        <p>
          <code className="font-mono wrap-anywhere">{given.join(', ')}</code> should give{' '}
          <code className="font-mono wrap-anywhere">{showValue(compare.expected)}</code>.
        </p>
        <p>It shows what goes wrong with {compare.idea}. Does your reason still hold here?</p>
        <p>
          <span className="font-semibold">One way to argue it:</span> {compare.reason} Yours may be
          different and still be right.
        </p>
      </div>
    </details>
  );
}
