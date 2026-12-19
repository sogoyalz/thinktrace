/** The code at one moment, with the lines that changed since the version before it. */
import type { CodeVersion } from './replay.ts';
import { changedLines } from './replay.ts';

interface ReplayCodeProps {
  readonly code: CodeVersion;
  readonly before: CodeVersion | null;
}

export function ReplayCode({ code, before }: ReplayCodeProps) {
  const changed = changedLines(code.source, before?.source ?? null);
  return (
    <pre
      // Long code scrolls, so the keyboard must be able to reach this.
      // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
      tabIndex={0}
      role="group"
      aria-label="Code, in Python"
      // "relative" keeps the hidden words inside the box, so they cannot widen the page.
      className="relative max-h-[32rem] overflow-auto rounded-control bg-sunken py-3 text-sm leading-relaxed"
    >
      <code className="block w-max min-w-full">
        {code.source
          .trimEnd()
          .split('\n')
          .map((line, at) => (
            // Lines are positional: a line's number is its identity here.
            <span
              key={at}
              className={changed.has(at) ? 'block bg-mark px-4 text-on-mark' : 'block px-4'}
            >
              {line || ' '}
              {changed.has(at) && <span className="sr-only"> (changed)</span>}
            </span>
          ))}
      </code>
    </pre>
  );
}
