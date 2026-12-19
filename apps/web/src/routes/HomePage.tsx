/**
 * The front page: what ThinkTrace is, an example replay (the idea the product is built on),
 * what is inside, and sign-up. It makes no promise about interview results.
 */
import { ButtonLink, RowLink, TextLink } from '../components/ui/Link.tsx';
import { LIST, ROW } from '../components/ui/styles.ts';
import { useSession } from '../features/auth/session.ts';
import { ReplayDemo } from '../features/home/ReplayDemo.tsx';
import { cx } from '../lib/cx.ts';

const INSIDE = [
  {
    title: 'Lessons',
    to: '/learn',
    text: 'A sixteen-chapter course, short lessons on one idea at a time, and worked interviews told three ways.',
  },
  {
    title: 'Practice problems',
    to: '/practice',
    text: 'Solve a problem in the editor, run the tests and explain your thinking, out loud or in writing.',
  },
  {
    title: 'Interview simulator',
    to: '/simulator',
    text: 'A full mock interview. The interviewer responds to what you do and moves you through each stage.',
  },
  {
    title: 'Questions',
    to: '/questions',
    text: 'Operating systems, databases, networks, system design and your own projects. Answer, then check the key points.',
  },
  {
    title: 'Drills',
    to: '/drills',
    text: 'Short exercises for one skill: finding a bug, giving the cost, asking the right question first.',
  },
  {
    title: 'Replay library',
    to: '/demos',
    text: 'Example sessions to play back, with the words, the code and the tests on one timeline.',
  },
] as const;

export function HomePage() {
  const { user } = useSession();
  return (
    <div className="flex flex-col gap-16">
      <div className="flex flex-col gap-10">
        <section className="grid gap-x-12 gap-y-6 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)] lg:items-end">
          <h1 className="text-[2.25rem] leading-[1.08] tracking-[-0.03em] sm:text-[3.25rem]">
            Practise explaining your code while you write it.
          </h1>
          <div className="flex flex-col items-start gap-5">
            <p className="max-w-prose text-lg text-graphite">
              Coding interviews ask you to think out loud. ThinkTrace gives you problems, lessons
              and drills for that, then shows you what you said, what you wrote and when.
            </p>
            <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
              {user ? (
                <ButtonLink to="/dashboard">Go to your dashboard</ButtonLink>
              ) : (
                <>
                  <ButtonLink to="/signup">Create an account</ButtonLink>
                  <TextLink to="/practice" className="font-semibold">
                    Look at the problems first
                  </TextLink>
                </>
              )}
            </div>
          </div>
        </section>

        <section aria-labelledby="replay-heading" className="flex flex-col gap-4">
          <div className="flex flex-col gap-x-6 gap-y-1 lg:flex-row lg:items-baseline">
            <h2 id="replay-heading" className="shrink-0 text-xl">
              Afterwards, see your thinking
            </h2>
            <p className="text-graphite">
              A made-up session, one minute long. Press Play, or pick a moment on the timeline.
            </p>
          </div>
          <ReplayDemo startAt="notice" />
        </section>
      </div>

      <section aria-labelledby="inside-heading" className="flex flex-col gap-5">
        <h2 id="inside-heading" className="text-2xl">
          What you can practise
        </h2>
        <ul className={LIST}>
          {INSIDE.map((item) => (
            <li
              key={item.title}
              className={cx(ROW, 'grid gap-x-8 gap-y-1 md:grid-cols-[14rem_minmax(0,1fr)]')}
            >
              <h3 className="text-lg">
                <RowLink to={item.to}>{item.title}</RowLink>
              </h3>
              <p className="text-graphite">{item.text}</p>
            </li>
          ))}
        </ul>
      </section>

      {!user && (
        <section
          aria-labelledby="start-heading"
          className="flex flex-col items-start gap-3 rounded-panel bg-pen-soft p-6 sm:p-8"
        >
          <h2 id="start-heading" className="text-2xl">
            Start with one problem
          </h2>
          <p className="max-w-prose text-graphite">
            An account keeps your sessions and your progress, so you can see how your explanations
            change over time.
          </p>
          <ButtonLink to="/signup">Create an account</ButtonLink>
        </section>
      )}

      <p className="max-w-prose text-sm text-graphite">
        ThinkTrace gives feedback on practice sessions. It cannot tell you whether you will pass an
        interview.
      </p>
    </div>
  );
}
