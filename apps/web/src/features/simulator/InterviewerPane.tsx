/**
 * The interviewer in the practice room: which stage the interview is in, what has been said,
 * and the buttons the learner uses to say what they did. Every line is on the page as text;
 * where recordings are allowed, the newest lines are also played once the learner has started
 * the interview, and can be stopped, heard again or switched off.
 */
import { type ReactNode, useEffect, useRef, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { HINT } from '../../components/ui/styles.ts';
import { cx } from '../../lib/cx.ts';
import { useMayPlayAudio } from '../auth/useMayPlayAudio.ts';
import { useSettings } from '../settings/settings.ts';
import type { KeyIdea } from './api.ts';
import type { Interview, InterviewView } from './interview.ts';
import { useInterviewView } from './useInterview.ts';
import { helpFor, movesFor, STAGE_LABELS, STAGES } from './labels.ts';

/**
 * How far the interview is. A finished stage is full when something was written, recorded, coded
 * or tested in it, and an outline when there is only the learner's word. Neither is a mark.
 */
function StageBar({
  stage,
  backed,
}: {
  readonly stage: string;
  readonly backed: ReadonlySet<string>;
}) {
  const at = STAGES.findIndex((item) => item === stage);
  const reached = stage === 'done' ? STAGES.length : at;
  const told = STAGES.slice(0, Math.max(0, reached)).filter((item) => !backed.has(item));
  return (
    <div className="flex flex-col gap-1.5">
      <p className="font-semibold">
        {at === -1
          ? STAGE_LABELS[stage]?.name
          : `Stage ${String(at + 1)} of ${String(STAGES.length)}: ${STAGE_LABELS[stage]?.name ?? stage}`}
      </p>
      <div aria-hidden="true" className="flex gap-1">
        {STAGES.map((item, index) => (
          <span
            key={item}
            className={cx(
              'h-1.5 flex-1 rounded-full',
              index === reached
                ? 'bg-pen'
                : index > reached
                  ? 'bg-rule'
                  : backed.has(item)
                    ? 'bg-graphite'
                    : 'border border-graphite',
            )}
          />
        ))}
      </div>
      {told.length > 0 && (
        <p className="text-sm text-graphite">
          Nothing written or recorded in: {told.map((item) => STAGE_LABELS[item]?.name).join(', ')}.
          That is fine here, but feedback can only use what it can read.
        </p>
      )}
    </div>
  );
}

/** Scroll the pane an element is in, and only the pane, until the element can be seen. */
function showInPane(element: HTMLElement) {
  const pane = element.closest('[data-sized-pane]');
  if (pane === null) return;
  const inner = element.getBoundingClientRect();
  const outer = pane.getBoundingClientRect();
  const margin = 16;
  if (inner.top < outer.top) pane.scrollTop -= outer.top - inner.top + margin;
  else if (inner.bottom > outer.bottom) pane.scrollTop += inner.bottom - outer.bottom + margin;
}

/** On the page from the start, empty, so that screen readers announce the first lines too. */
function Conversation({ view }: { readonly view: InterviewView }) {
  const box = useRef<HTMLDivElement>(null);
  const count = view.conversation.length;
  useEffect(() => {
    // Keep the newest lines in sight inside the box, without moving the page: when a line is
    // added, and when the pane changes size.
    const element = box.current;
    if (element === null) return;
    const toEnd = () => {
      element.scrollTop = element.scrollHeight;
      // A long question is read from its beginning.
      const newest = element.lastElementChild;
      if (newest instanceof HTMLElement && newest.offsetTop < element.scrollTop)
        element.scrollTop = newest.offsetTop - 8;
    };
    toEnd();
    // The button just pressed may be further down the pane than the answer to it.
    if (count > 0) showInPane(element);
    if (!('ResizeObserver' in globalThis)) return;
    const observer = new ResizeObserver(toEnd);
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, [count]);
  return (
    <div
      ref={box}
      role="log"
      aria-label="Conversation"
      // It scrolls, so the keyboard must be able to reach it once there is something in it.
      tabIndex={count > 0 ? 0 : undefined}
      className={cx(
        // In a short pane the box gives way, so the newest line and the buttons stay in sight.
        'relative flex max-h-[clamp(10rem,calc(100cqh-21rem),20rem)] flex-col gap-2.5 overflow-y-auto',
        count > 0 && 'rounded-control border border-rule p-3',
      )}
    >
      {view.conversation.map((remark) => (
        <p
          key={remark.key}
          className={
            remark.who === 'learner'
              ? 'ml-8 self-end rounded-control bg-sunken px-3 py-1.5 text-sm'
              : 'mr-4'
          }
        >
          <span className="sr-only">
            {remark.who === 'learner' ? 'You told the interviewer: ' : 'Interviewer: '}
          </span>
          {remark.about != null && (
            <span className="mb-0.5 block border-l-2 border-rule pl-2 text-sm text-graphite">
              You said: “{remark.about}”
            </span>
          )}
          {remark.text}
          {remark.onlyTold && (
            <span className="block text-graphite">Your word only: no notes or recording</span>
          )}
        </p>
      ))}
    </div>
  );
}

function KeyIdeaBox({ idea }: { readonly idea: KeyIdea }) {
  const costs = [
    idea.time === null ? null : `${idea.time} time`,
    idea.space === null ? null : `${idea.space} space`,
  ].filter((cost) => cost !== null);
  return (
    <section
      aria-label="The key idea"
      className="flex flex-col gap-1 rounded-control border border-pen bg-pen-soft p-3"
    >
      <h3 className="text-base">The key idea: {idea.name}</h3>
      <p>{idea.idea}</p>
      {costs.length > 0 && <p className={HINT}>{costs.join(', ')}</p>}
    </section>
  );
}

/**
 * Whether the interviewer is heard: the learner's choice here, or else their settings. It is
 * set before the interview starts, so the opening lines are heard too.
 */
function useVoice(interview: Interview) {
  const mayPlay = useMayPlayAudio();
  const settings = useSettings().data;
  const [choice, setChoice] = useState<boolean | null>(null);
  const wanted = choice ?? settings?.audio_enabled ?? false;
  const audible = mayPlay === true && wanted;
  const rate = settings?.playback_rate ?? 1;

  useEffect(() => {
    interview.setRate(rate);
    interview.setAudible(audible);
  }, [interview, audible, rate]);

  return { available: mayPlay === true, wanted, audible, setWanted: setChoice };
}

interface VoiceProps {
  readonly interview: Interview;
  readonly view: InterviewView;
  readonly voice: ReturnType<typeof useVoice>;
}

function Voice({ interview, view, voice }: VoiceProps) {
  const { available, wanted, audible } = voice;
  if (!available) return null;
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
      <Button
        variant="ghost"
        size="sm"
        aria-pressed={wanted}
        onClick={() => {
          voice.setWanted(!wanted);
        }}
      >
        <Icon name="sound" size={18} />
        Interviewer’s voice: {wanted ? 'on' : 'off'}
      </Button>
      {audible && view.speaking && (
        <Button
          variant="secondary"
          size="sm"
          onClick={() => {
            interview.stopSpeaking();
          }}
        >
          <Icon name="stop" size={18} />
          Stop talking
        </Button>
      )}
      {audible && !view.speaking && view.lastHasAudio && (
        <Button
          variant="secondary"
          size="sm"
          onClick={() => {
            interview.hearAgain();
          }}
        >
          <Icon name="repeat" size={18} />
          Hear that again
        </Button>
      )}
      <p role="status" className="text-sm">
        {view.audioFailed && 'The audio could not be played. The same words are shown here.'}
      </p>
    </div>
  );
}

/** Room for a question that may be left. It is there from the start, so that it is read out. */
function Prompt({ text, onSkip }: { readonly text: string | null; readonly onSkip: () => void }) {
  return (
    <div role="status">
      {text !== null && (
        <div className="flex items-start gap-2 text-sm">
          <p className="min-w-0 flex-1 py-1.5">
            <span className="font-semibold">For your notes, if you like: </span>
            {text}
          </p>
          <Button variant="ghost" size="sm" onClick={onSkip}>
            Skip<span className="sr-only"> this question</span>
          </Button>
        </div>
      )}
    </div>
  );
}

interface InterviewerPaneProps {
  readonly interview: Interview;
  readonly headingId: string;
  readonly onFinish: () => void;
}

export function InterviewerPane({ interview, headingId, onFinish }: InterviewerPaneProps) {
  const view = useInterviewView(interview);
  const voice = useVoice(interview);
  const { policy, key_idea: keyIdea } = interview.script;
  const { stage, startedAt } = view;
  const actions = useRef<HTMLDivElement>(null);
  const pressed = useRef(false);

  // A new stage has other buttons. If the one just pressed is gone, keep the keyboard here.
  const { listening } = view;
  useEffect(() => {
    if (listening) return;
    // The focus is nowhere when its button is gone. Whoever went on to type keeps it.
    const lost = document.activeElement === null || document.activeElement === document.body;
    // Without moving the pane: the answer to the button is above it, and has to stay in sight.
    if (pressed.current && lost) actions.current?.focus({ preventScroll: true });
    pressed.current = false;
  }, [stage, listening]);

  function tell(signal: string) {
    pressed.current = true;
    interview.tell(signal);
    // Without a change there is nothing to wait for: a later one may come while the learner types.
    const now = interview.getView();
    pressed.current = now.listening || now.stage !== stage;
  }

  const button = ([signal, label]: readonly [string, string]): ReactNode => (
    <Button
      key={signal}
      variant="secondary"
      size="sm"
      onClick={() => {
        tell(signal);
      }}
    >
      {label}
    </Button>
  );
  const moves = movesFor(policy, stage);
  const help = helpFor(policy, stage);

  return (
    <div className="flex flex-col gap-4">
      <h2 id={headingId} className="text-lg">
        Interviewer
      </h2>
      <StageBar stage={stage} backed={view.backedStages} />
      <Conversation view={view} />
      <Prompt
        text={stage === 'done' ? null : view.prompt}
        onSkip={() => {
          interview.skipPrompt();
          actions.current?.focus();
        }}
      />
      {view.keyIdeaShown && keyIdea !== null && <KeyIdeaBox idea={keyIdea} />}
      {startedAt !== null && <Voice interview={interview} view={view} voice={voice} />}

      <div
        ref={actions}
        role="group"
        aria-label="Your side of the interview"
        tabIndex={-1}
        className="flex flex-col gap-3 outline-none"
      >
        {startedAt === null ? (
          <>
            <p>
              {policy.probes == null
                ? 'Answer out loud or in your notes. The interviewer cannot hear you: press a button to say what you did. For feedback afterwards, record yourself or write notes.'
                : 'Answer in your notes or out loud, then press a button to say what you did. The interviewer reads your notes, and the text of a recording once there is one, and may ask about them. They cannot hear you live.'}
            </p>
            <div>
              <Button
                onClick={() => {
                  tell('start');
                }}
              >
                Start the interview
              </Button>
            </div>
          </>
        ) : stage === 'done' ? (
          <>
            <p>
              The interview is over. You can still look at your code and change your notes, then end
              the session to replay it and see your feedback.
            </p>
            <div>
              <Button onClick={onFinish}>End the session</Button>
            </div>
          </>
        ) : (
          <>
            <p>{STAGE_LABELS[stage]?.todo}</p>
            <div className="flex flex-col gap-2">
              <h3 className="text-base">Tell the interviewer what you did</h3>
              <div className="flex flex-wrap gap-2">{moves.map(button)}</div>
            </div>
            <div className="flex flex-col gap-2">
              <h3 className="text-base">Need help?</h3>
              <div className="flex flex-wrap gap-2">{help.map(button)}</div>
            </div>
          </>
        )}
      </div>
      <p role="status" className={HINT}>
        {view.listening && 'The interviewer is reading what you wrote.'}
        {view.unanswered &&
          'The interviewer has nothing to add to that. Carry on, or tell them something else.'}
      </p>
    </div>
  );
}
