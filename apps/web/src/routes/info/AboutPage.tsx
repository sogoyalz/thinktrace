import { ExternalLink, TextLink } from '../../components/ui/Link.tsx';
import { REPOSITORY, SITE } from '../../lib/siteFacts.ts';
import { Contact, InfoPage } from './InfoPage.tsx';

export function AboutPage() {
  return (
    <InfoPage title="About ThinkTrace">
      <p>
        ThinkTrace is a place to practise technical interviews the way they really happen: out loud.
        You solve problems in the browser while explaining your reasoning, answer knowledge and
        behavioural questions, and work through short drills. Afterwards you can replay what you
        said, what you wrote and what you ran, side by side.
      </p>
      <h2>What it is not</h2>
      <ul>
        <li>
          It does not predict whether you will pass an interview or get a job. Feedback describes
          what happened in a practice session, nothing more.
        </li>
        <li>
          It does not grade you. Feedback comes from fixed rules that compare words, code and test
          runs. They show you what they found and where. They cannot judge whether your reasoning is
          right.
        </li>
        <li>Your code runs in your own browser, never on ThinkTrace’s servers.</li>
      </ul>
      <h2>Who makes it</h2>
      <p>
        ThinkTrace is an independent student project. {SITE.operator ?? 'One student'} designs,
        builds and runs it alone, without a company behind it. It started from a simple observation:
        many people can solve a problem but struggle to talk through it, and few places let them
        practise that. The source is <ExternalLink href={REPOSITORY}>open on GitHub</ExternalLink>.
      </p>
      <p>
        The problems are original. The lessons, questions and answers were drafted with the help of
        AI, checked by programs, and may still contain mistakes. The voices are computer-made.
      </p>
      <Contact about="questions, ideas and mistakes you found" />
      <p>
        To see what ThinkTrace keeps about you, read the{' '}
        <TextLink to="/privacy">privacy notice</TextLink>.
      </p>
    </InfoPage>
  );
}
