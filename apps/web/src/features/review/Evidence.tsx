/** One piece of evidence for a finding, and the way to its moment in the replay. */
import { Button } from '../../components/ui/Button.tsx';
import { formatClock } from '../../lib/format.ts';
import type { Jump } from '../replay/useReplay.ts';
import type { Finding } from './api.ts';

export function Evidence({
  item,
  onJump,
}: {
  readonly item: Finding['evidence'][number];
  readonly onJump: Jump;
}) {
  const at = formatClock(item.t_ms);
  const words = {
    note: 'In your notes',
    transcript: 'In what you said',
    code: `In your code, version ${String(item.revision ?? '')}`,
    run: 'In a test run',
  }[item.kind];
  return (
    <li className="flex flex-col items-start gap-1">
      {item.quote !== null && (
        <blockquote className="border-l-2 border-rule pl-3 [overflow-wrap:anywhere]">
          {item.quote}
        </blockquote>
      )}
      {item.concept !== null && (
        <p className="text-sm">
          Shares words with: <span className="font-semibold">{item.concept}</span>
        </p>
      )}
      <p className="flex flex-wrap items-center gap-x-3 text-sm text-graphite">
        {words}
        <Button
          variant="ghost"
          size="sm"
          onClick={(event) => {
            onJump(item.t_ms, event.currentTarget);
          }}
        >
          Show {at} in the replay
        </Button>
      </p>
    </li>
  );
}
