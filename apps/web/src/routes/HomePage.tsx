/**
 * The front page: what ThinkTrace is, the four steps of practising with it, an example replay (the
 * idea the product is built on), what is inside, and sign-up. Two answers to listen to come first. It makes no promise about interview
 * results.
 */
import { type ReactNode, lazy } from 'react';
import { WhenNear } from '../components/WhenNear.tsx';
import { Icon } from '../components/ui/Icon.tsx';
import { ButtonLink, TextLink } from '../components/ui/Link.tsx';
import { Skeleton } from '../components/ui/Skeleton.tsx';
import { useSession } from '../features/auth/session.ts';
import { Numbers } from '../features/home/Numbers.tsx';
import { WeakAndStrong } from '../features/home/WeakAndStrong.tsx';
import { cx } from '../lib/cx.ts';
import { loudness } from '../lib/voice.ts';

const Inside = lazy(async () => ({
  default: (await import('../features/home/Inside.tsx')).Inside,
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
  return (
    <li className="flex flex-col gap-5 rounded-panel border border-rule bg-surface p-5">
      <div className="flex flex-col gap-1.5">
        <h3 className="flex items-center gap-2.5 text-lg">
          <span
            aria-hidden="true"
            className="inline-flex size-7 items-center justify-center rounded-full bg-mark text-sm text-on-mark"
          >
            {number}
          </span>
          {title}
        </h3>
        <p className="text-sm text-graphite">{text}</p>
      </div>
      <div aria-hidden="true" className="mt-auto text-sm">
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
            className={cx('w-1 shrink-0 rounded-full', bar < 8 ? 'bg-voice' : 'bg-edge')}
            style={{ height: `${String(24 * loudness(bar))}px` }}
          />
        ))}
      </div>
      <p className="rounded-control bg-bad-soft px-3 py-2">
        <span className="font-semibold text-bad">Weak</span> “I’ll just use a hash map.”
      </p>
      <p className="rounded-control bg-ok-soft px-3 py-2">
        <span className="font-semibold text-ok">Strong</span> “I need fast lookups by value, so I’ll
        keep a hash map.”
      </p>
    </div>
  );
}

function Speak() {
  const bubble = 'max-w-[92%] rounded-panel px-3 py-2';
  return (
    <div className="flex flex-col gap-2">
      <p className={cx(bubble, 'self-start rounded-bl-sm bg-sunken')}>
        What would it cost in time and memory?
      </p>
      <p className={cx(bubble, 'self-end rounded-br-sm bg-act text-on-act')}>
        Quadratic time, because I try every pair.
      </p>
      <p className={cx(bubble, 'self-start rounded-bl-sm bg-sunken')}>
        Can we do better than that?
      </p>
    </div>
  );
}

function Write() {
  const line = 'block px-3 whitespace-pre-wrap';
  return (
    <div className="flex flex-col gap-2.5">
      <div className="rounded-control bg-sunken py-2.5 font-mono text-[0.8125rem] leading-relaxed">
        <span className={line}>{'seen = {}'}</span>
        <span className={line}>{'for i, n in enumerate(nums):'}</span>
        <span className={cx(line, 'bg-mark text-on-mark')}>{'  if target - n in seen:'}</span>
        <span className={line}>{'    return [seen[target-n], i]'}</span>
      </div>
      <div className="flex flex-wrap gap-1.5 font-semibold">
        {['Test 1', 'Test 2', 'Test 3'].map((test) => (
          <span key={test} className="rounded-control bg-ok-soft px-2 py-0.5 text-ok">
            {test}
          </span>
        ))}
      </div>
    </div>
  );
}

function LookBack() {
  const moments = [
    ['0:08', 'You asked about repeats', 'bg-voice'],
    ['0:21', 'You gave the cost', 'bg-voice'],
    ['0:34', 'You wrote the loop', 'bg-code'],
    ['0:52', 'All tests passed', 'bg-test'],
  ] as const;
  return (
    <ul className="divide-y divide-rule">
      {moments.map(([at, what, colour]) => (
        <li key={at} className="flex items-center gap-2.5 py-2 first:pt-0 last:pb-0">
          <span className={cx('size-2 shrink-0 rounded-full', colour)} />
          <span className="min-w-0 flex-1">{what}</span>
          <span className="text-graphite tabular-nums">{at}</span>
        </li>
      ))}
    </ul>
  );
}

/** A part of the page: its heading, a word about it at the other end of the line, and its panel. */
function Section({
  id,
  title,
  note,
  children,
}: {
  readonly id: string;
  readonly title: string;
  readonly note: string;
  readonly children: ReactNode;
}) {
  return (
    <section aria-labelledby={id} className="flex flex-col gap-5">
      <div className="flex flex-col gap-x-8 gap-y-1 sm:flex-row sm:items-end sm:justify-between">
        <h2 id={id} className="text-3xl">
          {title}
        </h2>
        <p className="max-w-[44ch] text-graphite sm:text-right">{note}</p>
      </div>
      {children}
    </section>
  );
}

export function HomePage() {
  const { user } = useSession();
  return (
    <div className="flex flex-col gap-20 pb-10 sm:gap-28">
      <div className="flex flex-col gap-10 sm:gap-14">
        <div className="flex flex-col items-center gap-5 pt-6 text-center sm:pt-12">
          <h1 className="max-w-[15em] text-5xl">
            Practise explaining your code while you write it.
          </h1>
          <p className="max-w-[52ch] text-lg text-graphite">
            Coding interviews ask you to think out loud. Hear how that sounds, try it yourself, then
            look back at what you said and wrote.
          </p>
        </div>

        <WeakAndStrong />
        <div className="flex flex-wrap justify-center gap-3">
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

        <section
          aria-labelledby="steps-heading"
          className="rounded-dialog border border-rule bg-paper p-3 sm:p-5"
        >
          <h2 id="steps-heading" className="sr-only">
            How you practise
          </h2>
          <ol className="grid gap-3 sm:grid-cols-2 sm:gap-4 xl:grid-cols-4">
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
              <LookBack />
            </Step>
          </ol>
        </section>

        <Numbers />
      </div>

      <Section
        id="inside-heading"
        title="What you can practise"
        note="Open any lesson and read any problem. To solve problems and answer questions you need an account, which keeps your work."
      >
        <div className="min-h-[34rem] rounded-dialog border border-rule bg-paper p-3 sm:p-6">
          <WhenNear fallback={<Skeleton label="Loading the lists" lines={7} />}>
            <Inside />
          </WhenNear>
        </div>
      </Section>

      <Section
        id="replay-heading"
        title="Afterwards, see your thinking"
        note="A made-up session, one minute long. Press Play, or pick a moment on the timeline."
      >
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
      </Section>

      <section
        aria-labelledby="start-heading"
        className="flex flex-col items-center gap-4 rounded-dialog border border-rule bg-paper px-5 py-14 text-center sm:py-20"
      >
        <h2 id="start-heading" className="text-4xl">
          Start with one problem
        </h2>
        <p className="max-w-[56ch] text-graphite">
          {user
            ? 'Pick one you have not done, and say your plan before you type.'
            : 'An account keeps your sessions and your progress, so you can see how your explanations change over time.'}
        </p>
        <ButtonLink to={user ? '/practice' : '/signup'} className="mt-2">
          {user ? 'Choose a problem' : 'Create an account'}
        </ButtonLink>
        <p className="mt-6 max-w-prose text-sm text-graphite">
          ThinkTrace gives feedback on practice sessions. It cannot tell you whether you will pass
          an interview.
        </p>
      </section>
    </div>
  );
}
