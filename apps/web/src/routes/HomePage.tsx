/**
 * The front page: what ThinkTrace is, an example replay (the idea the product is built on),
 * the three ways to use it, and sign-up. It makes no promise about interview results.
 */
import { Card } from '../components/ui/Card.tsx';
import { ButtonLink, TextLink } from '../components/ui/Link.tsx';
import { useSession } from '../features/auth/session.ts';
import { ReplayDemo } from '../features/home/ReplayDemo.tsx';

const WAYS = [
  {
    title: 'Learn',
    to: '/learn',
    text: 'Read or listen to lessons and worked interviews that show how a clear explanation sounds.',
  },
  {
    title: 'Practise',
    to: '/practice',
    text: 'Solve a problem in the editor and say what you are thinking as you go, out loud or in writing.',
  },
  {
    title: 'Review',
    to: '/demos',
    text: 'Replay a session with your code, your words and your test runs on one timeline, with feedback on each part.',
  },
] as const;

export function HomePage() {
  const { user } = useSession();
  return (
    <div className="flex flex-col gap-14">
      <section className="flex max-w-3xl flex-col items-start gap-5 pt-4">
        <h1 className="text-3xl sm:text-[3.25rem] sm:leading-[1.05]">
          Practise explaining your code while you write it.
        </h1>
        <p className="max-w-prose text-lg text-graphite">
          Coding interviews ask you to think out loud. ThinkTrace gives you problems, lessons and
          drills for that, then shows you what you said, what you wrote and when.
        </p>
        <div className="flex flex-wrap items-center gap-4">
          {user ? (
            <ButtonLink to="/dashboard">Go to your dashboard</ButtonLink>
          ) : (
            <>
              <ButtonLink to="/signup">Create an account</ButtonLink>
              <TextLink to="/practice">Look at the problems first</TextLink>
            </>
          )}
        </div>
      </section>

      <section aria-labelledby="replay-heading" className="flex flex-col gap-4">
        <div className="flex max-w-prose flex-col gap-2">
          <h2 id="replay-heading" className="text-2xl">
            Afterwards, see your thinking
          </h2>
          <p className="text-graphite">
            This is a made-up session, one minute long. Press Play, or pick a moment on the
            timeline, to see what was said next to the code and the test results at that moment.
          </p>
        </div>
        <ReplayDemo />
      </section>

      <section aria-labelledby="ways-heading" className="flex flex-col gap-4">
        <h2 id="ways-heading" className="text-2xl">
          Three ways to use it
        </h2>
        <div className="grid gap-4 md:grid-cols-3">
          {WAYS.map((way) => (
            <Card key={way.title} title={way.title} headingLevel={3} as="article">
              <p className="text-graphite">{way.text}</p>
              <TextLink to={way.to} className="mt-auto font-semibold">
                Open {way.title}
              </TextLink>
            </Card>
          ))}
        </div>
      </section>

      {!user && (
        <section
          aria-labelledby="start-heading"
          className="flex flex-col items-start gap-3 border-t border-rule pt-8"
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
