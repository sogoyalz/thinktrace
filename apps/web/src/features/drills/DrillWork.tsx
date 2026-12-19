/** What a drill shows and asks for before the learner checks their answer. */
import type { ReactNode } from 'react';
import { Badge } from '../../components/ui/Badge.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { CodeBlock } from '../questions/CodeBlock.tsx';
import { HearClip } from '../questions/HearClip.tsx';
import type { Drill } from './api.ts';
import type { DrillContent } from './content.ts';

/** The coding problem the drill is about. Open when the drill makes no sense without it. */
export function ProblemNote({ drill, open }: { readonly drill: Drill; readonly open: boolean }) {
  const { problem } = drill;
  if (!problem) return null;
  return (
    <details open={open} className="max-w-prose">
      <summary className="cursor-pointer font-semibold text-pen">
        The problem: {problem.title}
      </summary>
      <div className="mt-3 flex flex-col items-start gap-3 border-l-2 border-rule pl-4">
        <p className="whitespace-pre-wrap">{problem.statement}</p>
        <TextLink to={`/practice/${problem.id}/setup`}>Solve it in the practice room</TextLink>
      </div>
    </details>
  );
}

export function Hints({
  hints,
  clipId = null,
}: {
  readonly hints: readonly string[];
  readonly clipId?: string | null;
}) {
  if (hints.length === 0) return null;
  return (
    <details className="max-w-prose">
      <summary className="cursor-pointer font-semibold text-pen">
        {hints.length === 1 ? 'Show a hint' : `Show ${String(hints.length)} hints`}
      </summary>
      <div className="mt-3 flex flex-col items-start gap-2">
        {hints.map((hint) => (
          <p key={hint}>{hint}</p>
        ))}
        <HearClip clipId={clipId} label="Hear the hint" />
      </div>
    </details>
  );
}

function Fact({ name, children }: { readonly name: string; readonly children: ReactNode }) {
  return (
    <p className="max-w-prose">
      <span className="font-semibold">{name}</span> {children}
    </p>
  );
}

/** The drill's own setting: the moment, the change, the code to read. */
export function DrillSetup({
  drill,
  content,
}: {
  readonly drill: Drill;
  readonly content: DrillContent;
}) {
  switch (content.kind) {
    case 'exercises':
      return <ProblemNote drill={drill} open={false} />;
    case 'gym':
      return (
        <>
          {content.weakVersion !== null && (
            <blockquote className="max-w-prose border-l-4 border-mark pl-4">
              {content.weakVersion}
            </blockquote>
          )}
          <p className="flex flex-wrap items-center gap-2">
            <span className="font-semibold">Work on:</span>
            {content.focus.map((name) => (
              <Badge key={name}>{name}</Badge>
            ))}
          </p>
          <ProblemNote drill={drill} open={false} />
        </>
      );
    case 'interruptions':
      return <Fact name="The moment:">{content.when}.</Fact>;
    case 'pressure':
      return (
        <>
          <Fact name="What changes:">{content.whatChanges}</Fact>
          <ProblemNote drill={drill} open />
        </>
      );
    case 'debugging':
      return (
        <>
          <p className="max-w-prose">{content.question}</p>
          <ProblemNote drill={drill} open={false} />
          <CodeBlock label="The buggy code" code={content.buggyCode} numbered />
        </>
      );
    case 'code_review':
      return (
        <>
          <ProblemNote drill={drill} open={false} />
          <CodeBlock label="The code to review" code={content.submission} numbered />
        </>
      );
    case 'consistency':
      return (
        <>
          <p className="max-w-prose">Read the code. Does it do what this says?</p>
          <ProblemNote drill={drill} open={false} />
          <CodeBlock label="The code" code={content.code} numbered />
        </>
      );
    case 'studio':
      return (
        <>
          <Fact name="Ask yourself:">{content.question}</Fact>
          <ProblemNote drill={drill} open />
        </>
      );
  }
}
