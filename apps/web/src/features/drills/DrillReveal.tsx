/** What a drill shows once the learner has answered: how to check it, and a good way to do it. */
import type { ReactNode } from 'react';
import { Badge } from '../../components/ui/Badge.tsx';
import { Checkbox } from '../../components/ui/Checkbox.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { HINT } from '../../components/ui/styles.ts';
import { PlainList, PointChecklist } from '../questions/AnswerParts.tsx';
import { CodeBlock } from '../questions/CodeBlock.tsx';
import type { Covered } from '../questions/content.ts';
import { HearClip } from '../questions/HearClip.tsx';
import { findingKind } from '../questions/labels.ts';
import type { Drill } from './api.ts';
import type { Behaviour, DrillContent, ExpectedFinding } from './content.ts';
import { pythonCall, pythonValue } from './python.ts';

function Part({ title, children }: { readonly title: string; readonly children: ReactNode }) {
  return (
    <section aria-label={title} className="flex max-w-prose flex-col items-start gap-2">
      <h3 className="text-lg">{title}</h3>
      {children}
    </section>
  );
}

/** "returns [0, 0]" or "stops with ZeroDivisionError" */
function Behaved({ behaviour: { raises, value } }: { readonly behaviour: Behaviour }) {
  return (
    <>
      {raises ? 'stops with' : 'returns'} <code>{raises ? String(value) : pythonValue(value)}</code>
    </>
  );
}

interface FindingsProps {
  readonly findings: readonly ExpectedFinding[];
  readonly kinds: readonly string[];
  readonly covered: readonly number[];
  readonly disabled: boolean;
  readonly onChange: (covered: readonly number[]) => void;
}

/** The findings the review was written around, by kind, to tick off. */
function ExpectedFindings({ findings, kinds, covered, disabled, onChange }: FindingsProps) {
  const numbered = findings.map((finding, at) => ({ ...finding, at }));
  return kinds
    .map((kind) => ({ kind, found: numbered.filter((finding) => finding.kind === kind) }))
    .filter(({ found }) => found.length > 0)
    .map(({ kind, found }) => (
      <fieldset key={kind} className="flex max-w-prose flex-col gap-3" disabled={disabled}>
        <legend className="mb-2 font-casual text-lg font-bold">{findingKind(kind)}</legend>
        {found.map(({ at, line, comment, counterexample }) => (
          <Checkbox
            key={at}
            label={line === null ? comment : `Line ${String(line)}: ${comment}`}
            hint={
              counterexample &&
              `For example, with ${Object.entries(counterexample.input)
                .map(([name, value]) => `${name} = ${pythonValue(value)}`)
                .join(' and ')}, the answer should be ${pythonValue(counterexample.expected)}.`
            }
            checked={covered.includes(at)}
            onChange={(event) => {
              onChange(
                event.target.checked ? [...covered, at] : covered.filter((item) => item !== at),
              );
            }}
          />
        ))}
      </fieldset>
    ));
}

interface DrillRevealProps {
  readonly drill: Drill;
  readonly content: DrillContent;
  readonly choice: string | null;
  readonly covered: Covered;
  readonly disabled: boolean;
  readonly onCovered: (list: string, points: readonly number[]) => void;
}

export function DrillReveal({
  drill,
  content,
  choice,
  covered,
  disabled,
  onCovered,
}: DrillRevealProps) {
  const checklist = 'checklist' in content && (
    <PointChecklist
      list={content.checklist}
      covered={covered[content.checklist.id] ?? []}
      disabled={disabled}
      onChange={(points) => {
        onCovered(content.checklist.id, points);
      }}
    />
  );
  switch (content.kind) {
    case 'exercises':
      return (
        <>
          {checklist}
          <PlainList title="Also a good answer" items={content.alternatives} />
          <PlainList title="Common mistakes" items={content.mistakes} />
          <Part title="One way to say it">
            <p>{content.model}</p>
          </Part>
        </>
      );
    case 'gym':
      return (
        <>
          {checklist}
          <PlainList title="Also worth listening for" items={content.otherCriteria} />
          <Part title="One way to say it">
            <p>{content.model}</p>
          </Part>
        </>
      );
    case 'interruptions':
      return (
        <>
          <Part title="One way to recover">
            <p>{content.model}</p>
          </Part>
          <Part title="Why it works">
            <p>{content.principle}</p>
          </Part>
        </>
      );
    case 'pressure':
      return (
        <>
          {checklist}
          <PlainList title="Other ways, and what they cost" items={content.alternatives} />
          <Part title="One way to say it">
            <p>{content.model}</p>
          </Part>
          <Part title="Tip">
            <p>{content.coaching}</p>
          </Part>
        </>
      );
    case 'debugging':
      return (
        <>
          {content.revealCase && (
            <Part title="An input that fails">
              <p>
                <code>{pythonCall(content.functionName, content.revealCase.args)}</code> should
                return <code>{pythonValue(content.revealCase.expected)}</code>, but the buggy code{' '}
                <Behaved behaviour={content.actual} />.
              </p>
            </Part>
          )}
          <Part title="What was wrong">
            <p>{content.rootCause}</p>
          </Part>
          <Part title="The fix">
            <p>{content.fix}</p>
            <HearClip clipId={drill.reveal_clip} label="Hear the explanation" />
          </Part>
          <CodeBlock label="The fixed code" code={content.fixedCode} numbered />
        </>
      );
    case 'code_review':
      return (
        <>
          <ExpectedFindings
            findings={content.findings}
            kinds={drill.finding_kinds}
            covered={covered.findings ?? []}
            disabled={disabled}
            onChange={(points) => {
              onCovered('findings', points);
            }}
          />
          <section aria-label="An improved version" className="flex flex-col gap-2">
            <h3 className="text-lg">An improved version</h3>
            <CodeBlock label="The improved code" code={content.improved} numbered />
          </section>
        </>
      );
    case 'consistency': {
      const right = choice === content.label;
      const agree = content.label === 'consistent';
      const { args, expected, actual } = content.evidence;
      return (
        <>
          <p
            className={`flex max-w-prose items-start gap-2 font-semibold ${right ? 'text-ok' : 'text-bad'}`}
          >
            <Icon name={right ? 'check' : 'cross'} className="mt-0.5 shrink-0" />
            {right ? 'You were right.' : 'Not this time.'} The code{' '}
            {agree ? 'does what they say.' : 'does not do what they say.'}
          </p>
          <Part title="The evidence">
            <p>
              <code>{pythonCall(content.functionName, args)}</code> should return{' '}
              <code>{pythonValue(expected)}</code>, {agree ? 'and' : 'but'} this code{' '}
              <Behaved behaviour={actual} />.
            </p>
            {/\bval\b/.test(content.code) && (
              <p className={HINT}>A tree is written here as [value, left, right].</p>
            )}
          </Part>
          <Part title="Why">
            {/* The clip explains the bug, so it belongs with the code that has the bug. */}
            <p>{agree ? content.explanation : (drill.reveal_text ?? content.explanation)}</p>
            {!agree && <HearClip clipId={drill.reveal_clip} label="Hear the explanation" />}
          </Part>
        </>
      );
    }
    case 'studio':
      return (
        <>
          <ul aria-label="The approaches" className="flex max-w-prose flex-col gap-4">
            {content.approaches.map((approach) => (
              <li key={approach.id} className="flex flex-col gap-2 border-t border-rule pt-4">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-lg">{approach.name}</h3>
                  {approach.id === choice && <Badge tone="info">Your choice</Badge>}
                  {approach.id === content.usual && <Badge>The usual choice</Badge>}
                </div>
                <p>
                  Time {approach.time}, space {approach.space}.
                </p>
                <p>
                  <span className="font-semibold">Prefer it when:</span> {approach.preferWhen}.
                </p>
              </li>
            ))}
          </ul>
          <Part title="In short">
            <p>{content.summary}</p>
            <HearClip clipId={drill.reveal_clip} label="Hear the summary" />
          </Part>
        </>
      );
  }
}
