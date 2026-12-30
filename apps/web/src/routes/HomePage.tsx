/**
 * The front page: what ThinkTrace is, next to two answers to listen to; the four steps of practising
 * with it; an example replay, the idea the product is built on, across the whole window; what is
 * inside; internships and common questions; and sign-up. It makes no promise about interview results.
 */
import { type ReactNode, lazy } from 'react';
import { WhenNear } from '../components/WhenNear.tsx';
import { Icon } from '../components/ui/Icon.tsx';
import { ButtonLink, TextLink } from '../components/ui/Link.tsx';
import { Skeleton } from '../components/ui/Skeleton.tsx';
import { useSession } from '../features/auth/session.ts';
import { arriveAt, useSeen } from '../features/home/scene.ts';
import { SessionMoments } from '../features/home/SessionMoments.tsx';
import { WeakAndStrong } from '../features/home/WeakAndStrong.tsx';
import { cx } from '../lib/cx.ts';
import { loudness } from '../lib/voice.ts';

const Inside = lazy(async () => ({
  default: (await import('../features/home/Inside.tsx')).Inside,
}));
const Prepare = lazy(async () => ({
  default: (await import('../features/home/Prepare.tsx')).Prepare,
}));
const ReplayDemo = lazy(async () => ({
  default: (await import('../features/home/ReplayDemo.tsx')).ReplayDemo,
}));

/** One step of practising: what you do, and a look at it. */
function Step({
  number,
  title,
  text,
  children,
}: {
  readonly number: number;
  readonly title: string;
  readonly text: string;
  readonly children: ReactNode;
}) {
  const picture = useSeen<HTMLDivElement>();
  return (
    <li className="flex flex-col gap-5 border-t-2 border-ink pt-4">
      <div className="flex flex-col gap-1.5">
        <h3 className="text-lg">
          {/* The list numbers it for screen readers. */}
          <span aria-hidden="true">{number}. </span>
          {title}
        </h3>
        <p className="text-graphite">{text}</p>
      </div>
      <div ref={picture} aria-hidden="true" className="tt-scene text-sm">
        {children}
      </div>
    </li>
  );
}

function Listen() {
  return (
    <div className="flex flex-col gap-2.5">
      <div className="flex h-9 items-center gap-1 rounded-control bg-sunken px-3">
        <Icon name="play" size={14} className="mr-1.5 shrink-0 text-pen" />
        {Array.from({ length: 20 }, (_, bar) => (
          <span
            key={bar}
            className={cx('tt-voice w-1 shrink-0 rounded-full', bar < 8 ? 'bg-voice' : 'bg-edge')}
            style={{ height: `${String(24 * loudness(bar))}px`, ...arriveAt(bar * 30) }}
          />
        ))}
      </div>
      <p style={arriveAt(500)} className="tt-part rounded-control bg-bad-soft px-3 py-2">
        <span className="font-semibold text-bad">Weak</span> “I’ll just use a hash map.”
      </p>
      <p style={arriveAt(900)} className="tt-part rounded-control bg-ok-soft px-3 py-2">
        <span className="font-semibold text-ok">Strong</span> “I need fast lookups by value, so I’ll
        keep a hash map.”
      </p>
    </div>
  );
}

function Speak() {
  const bubble = 'tt-part max-w-[92%] rounded-panel px-3 py-2';
  return (
    <div className="flex flex-col gap-2">
      <p style={arriveAt(0)} className={cx(bubble, 'self-start rounded-bl-sm bg-sunken')}>
        What would it cost in time and memory?
      </p>
      <p style={arriveAt(450)} className={cx(bubble, 'self-end rounded-br-sm bg-act text-on-act')}>
        Quadratic time, because I try every pair.
      </p>
      <p style={arriveAt(900)} className={cx(bubble, 'self-start rounded-bl-sm bg-sunken')}>
        Can we do better than that?
      </p>
    </div>
  );
}

function Write() {
  const line = 'tt-part block px-3 whitespace-pre-wrap';
  return (
    <div className="flex flex-col gap-2.5">
      <div className="rounded-control bg-sunken py-2.5 font-mono text-[0.8125rem] leading-relaxed">
        <span style={arriveAt(0)} className={line}>
          {'seen = {}'}
        </span>
        <span style={arriveAt(200)} className={line}>
          {'for i, n in enumerate(nums):'}
        </span>
        <span style={arriveAt(400)} className={cx(line, 'bg-mark text-on-mark')}>
          {'  if target - n in seen:'}
        </span>
        <span style={arriveAt(600)} className={line}>
          {'    return [seen[target-n], i]'}
        </span>
      </div>
      <div className="flex flex-wrap gap-1.5 font-semibold">
        {['Test 1', 'Test 2', 'Test 3'].map((test, number) => (
          <span
            key={test}
            style={arriveAt(900 + number * 150)}
            className="tt-part rounded-control bg-ok-soft px-2 py-0.5 text-ok"
          >
            {test}
          </span>
        ))}
      </div>
    </div>
  );
}

/** A part of the page: its heading, and a word about it. */
function Heading({
  id,
  title,
  children,
}: {
  readonly id: string;
  readonly title: string;
  readonly children?: ReactNode;
}) {
  return (
    <div className="flex flex-col gap-2">
      <h2 id={id} className="text-4xl">
        {title}
      </h2>
      {children !== undefined && <p className="max-w-[60ch] text-lg text-graphite">{children}</p>}
    </div>
  );
}

/** A dark band from one edge of the window to the other: a shadow, so that nothing gets wider. */
const BAND =
  'studio bg-sunken py-16 shadow-[0_0_0_100vmax_var(--tt-sunken)] [clip-path:inset(0_-100vmax)] sm:py-20';

export function HomePage() {
  const { user } = useSession();
  return (
    <div className="flex flex-col gap-20 sm:gap-24">
      <div className="grid gap-x-14 gap-y-12 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)] lg:items-center">
        <div className="flex flex-col items-start gap-6">
          <h1 className="text-5xl">Practise explaining your code while you write it.</h1>
          <p className="max-w-[46ch] text-lg text-graphite">
            Coding interviews ask you to think out loud. Hear how that sounds, try it yourself, then
            look back at what you said and wrote.
          </p>
          <div className="flex flex-wrap gap-3">
            {user ? (
              <ButtonLink to="/dashboard">Go to your dashboard</ButtonLink>
            ) : (
              <>
                <ButtonLink to="/signup">Create an account</ButtonLink>
                <ButtonLink to="/practice" variant="secondary">
                  Look at the problems
                </ButtonLink>
              </>
            )}
          </div>
        </div>
        <WeakAndStrong />
      </div>

      <section aria-labelledby="steps-heading" className="flex flex-col gap-8">
        <Heading id="steps-heading" title="How you practise" />
        <ol className="grid gap-x-6 gap-y-10 sm:grid-cols-2 xl:grid-cols-4">
          <Step
            number={1}
            title="Listen"
            text="Hear a weak answer and a strong one, and what makes the difference."
          >
            <Listen />
          </Step>
          <Step
            number={2}
            title="Talk it through"
            text="In a mock interview, the interviewer responds to what you do."
          >
            <Speak />
          </Step>
          <Step
            number={3}
            title="Write and run"
            text="Solve the problem in the editor and run the tests as you explain."
          >
            <Write />
          </Step>
          <Step
            number={4}
            title="Look back"
            text="Every word, change and test run, on one timeline."
          >
            <SessionMoments />
          </Step>
        </ol>
      </section>

      <section aria-labelledby="replay-heading" className={BAND}>
        <div className="flex flex-col gap-8">
          <Heading id="replay-heading" title="Afterwards, see your thinking">
            A made-up session, one minute long. Press Play, or pick a moment on the timeline.
          </Heading>
          <WhenNear
            fallback={
              <div className="min-h-[34rem]">
                <Skeleton label="Loading the replay" lines={7} />
              </div>
            }
          >
            <ReplayDemo startAt="notice" />
          </WhenNear>
          <p className="text-graphite">
            There are longer ones in the <TextLink to="/demos">replay library</TextLink>.
          </p>
        </div>
      </section>

      <section aria-labelledby="inside-heading" className="flex flex-col gap-8">
        <Heading id="inside-heading" title="What you can practise">
          Open any lesson and read any problem. To solve problems and answer questions you need an
          account, which keeps your work.
        </Heading>
        <div className="min-h-[42rem] sm:min-h-[39rem]">
          <WhenNear fallback={<Skeleton label="Loading the lists" lines={7} />}>
            <Inside />
          </WhenNear>
        </div>
      </section>

      <div className="min-h-[61rem] sm:min-h-[56rem] lg:min-h-[37.5rem]">
        <WhenNear fallback={<Skeleton label="Loading more" lines={7} />}>
          <Prepare />
        </WhenNear>
      </div>

      <section
        aria-labelledby="start-heading"
        className="flex flex-col gap-x-12 gap-y-6 border-t border-rule pt-12 pb-4 lg:flex-row lg:items-center lg:justify-between"
      >
        <div className="flex flex-col gap-3">
          <Heading id="start-heading" title="Start with one problem">
            {user
              ? 'Pick one you have not done, and say your plan before you type.'
              : 'An account keeps your sessions and your progress, so you can see how your explanations change over time.'}
          </Heading>
          <p className="max-w-prose text-sm text-graphite">
            ThinkTrace gives feedback on practice sessions. It cannot tell you whether you will pass
            an interview.
          </p>
        </div>
        <ButtonLink to={user ? '/practice' : '/signup'} className="self-start lg:self-center">
          {user ? 'Choose a problem' : 'Create an account'}
        </ButtonLink>
      </section>
    </div>
  );
}
