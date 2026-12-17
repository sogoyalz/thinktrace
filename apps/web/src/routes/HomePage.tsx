/** The front page. A first version: Step 7 adds the replay demo and final wording. */
import { Card } from '../components/ui/Card.tsx';
import { ButtonLink, TextLink } from '../components/ui/Link.tsx';
import { useSession } from '../features/auth/session.ts';

const WAYS = [
  {
    title: 'Learn',
    to: '/learn',
    text: 'Read or listen to lessons and worked interviews that show how a good explanation sounds.',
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
    <div className="flex flex-col gap-12">
      <section className="flex max-w-3xl flex-col items-start gap-5 pt-4">
        <h1 className="text-3xl sm:text-[3.25rem] sm:leading-[1.05]">
          Practise explaining your code while you write it.
        </h1>
        <p className="max-w-prose text-lg text-graphite">
          Coding interviews ask you to think out loud. ThinkTrace gives you problems, lessons and
          drills for that, and shows you afterwards what you said, what you wrote and when.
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

      <p className="max-w-prose text-sm text-graphite">
        ThinkTrace gives feedback on practice sessions. It cannot tell you whether you will pass an
        interview.
      </p>
    </div>
  );
}
