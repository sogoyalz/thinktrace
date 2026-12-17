import { TextLink } from '../../components/ui/Link.tsx';
import { InfoPage, OwnerTodo } from './InfoPage.tsx';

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
        <li>Feedback comes from fixed rules, so the same session always gets the same feedback.</li>
        <li>Your code runs in your own browser, never on ThinkTrace’s servers.</li>
      </ul>
      <h2>Who makes it</h2>
      <OwnerTodo>
        Say who runs ThinkTrace, why, and how people can get in touch. Add credits for the lessons,
        problems and audio.
      </OwnerTodo>
      <p>
        To see what ThinkTrace keeps about you, read the{' '}
        <TextLink to="/privacy">privacy notice</TextLink>.
      </p>
    </InfoPage>
  );
}
