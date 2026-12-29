/**
 * The one thing to do after a session. A question about the learner's own words comes with it,
 * because nobody checked them, and each drill is offered once, however many parts it is for.
 */
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { drillPath, drillRef, drillTitle } from '../drills/drillPath.ts';
import type { Jump } from '../replay/useReplay.ts';
import type { Finding, Review } from './api.ts';
import { Evidence } from './Evidence.tsx';
import { InputToTry } from './InputToTry.tsx';
import { drillsFor } from './nextDrills.ts';
import type { Question } from './oneQuestion.ts';

interface NextStepProps {
  readonly findings: readonly Finding[];
  readonly question: Question;
  /** An input to answer the question with. */
  readonly compare: Review['compare'];
  /** Where to practise the same problem again. */
  readonly againTo: string;
  /** Leads to where the recording can become text. Null when there is nothing left to read. */
  readonly onReadVoice: (() => void) | null;
  readonly onJump: Jump;
}

export function NextStep({
  findings,
  question: { text, about },
  compare,
  againTo,
  onReadVoice,
  onJump,
}: NextStepProps) {
  const [first, ...others] = drillsFor(findings);
  const variant = onReadVoice === null ? 'primary' : 'secondary';
  return (
    <Card title="Do this next">
      {onReadVoice !== null && (
        <div className="flex flex-col items-start gap-3 border-b border-rule pb-4">
          <p className="max-w-prose">
            This feedback has not read what you said out loud, so it may say “not observed” about
            something you did say. Turn your recording into text first.
          </p>
          <Button onClick={onReadVoice}>Go to your recording</Button>
        </div>
      )}
      {about.length > 0 && (
        <ul aria-label="What the question is about" className="flex flex-col gap-3">
          {/* Without the point it was matched with, which would read as a yes. */}
          {about.map((item, at) => (
            <Evidence key={at} item={{ ...item, concept: null }} onJump={onJump} />
          ))}
        </ul>
      )}
      <p className="text-lg">{text}</p>
      {compare !== null && <InputToTry compare={compare} />}
      {first === undefined ? (
        <div className="flex flex-col items-start gap-2">
          <p>Then practise the problem again, and say out loud what you found.</p>
          <ButtonLink to={againTo} variant={variant}>
            Try the problem again
          </ButtonLink>
        </div>
      ) : (
        <div className="flex flex-col items-start gap-2">
          <p>
            Then do this short exercise, about {first.about}
            {first.drill.module_id === 'consistency' &&
              '. Decide whether some code does what its author says'}
            :{' '}
            <span className="font-semibold">
              {drillTitle(first.drill.module_id, first.drill.title)}
            </span>
          </p>
          <ButtonLink
            to={drillPath(
              first.drill.module_id,
              drillRef(first.drill.module_id, { ...first.drill, id: first.drill.item_id }),
            )}
            variant={variant}
          >
            Start the exercise
            <span className="sr-only">
              : {drillTitle(first.drill.module_id, first.drill.title)}
            </span>
          </ButtonLink>
        </div>
      )}
      {others.length > 0 && (
        <details>
          <summary className="cursor-pointer font-semibold text-pen">
            {others.length === 1 ? 'One more exercise' : `${String(others.length)} more exercises`}
          </summary>
          <ul className="mt-2 flex flex-col gap-2">
            {others.map(({ drill, about: parts }) => (
              <li key={`${drill.module_id}/${drill.item_id}`}>
                <TextLink
                  to={drillPath(
                    drill.module_id,
                    drillRef(drill.module_id, { ...drill, id: drill.item_id }),
                  )}
                >
                  {drillTitle(drill.module_id, drill.title)}
                </TextLink>{' '}
                <span className="text-graphite">({parts})</span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </Card>
  );
}
