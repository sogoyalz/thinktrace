import { TextLink } from '../../components/ui/Link.tsx';
import { InfoPage, OwnerTodo } from './InfoPage.tsx';

export function PrivacyPage() {
  return (
    <InfoPage title="Privacy" legal>
      <p>
        This page says what ThinkTrace keeps about you, why, and what you can do about it, in plain
        words.
      </p>
      <h2>What ThinkTrace keeps</h2>
      <ul>
        <li>
          Your account: your name, your e-mail address, and your password stored only as a one-way
          hash that cannot be turned back into the password.
        </li>
        <li>Your settings and your answers from the getting-started questions.</li>
        <li>Which notices you agreed to, and when.</li>
        <li>
          Your sign-ins: a scrambled form of your internet address, and the description your browser
          sends of itself (its name, version and system), to keep your account safe.
        </li>
        <li>
          Your practice: the code you write, your typed answers, your progress, and the feedback
          made from them. Fixed rules on our own server make that feedback.
        </li>
        <li>
          Recordings of your voice, only if you agree to keep them. You can stop at any time in
          Settings. Until a recording has been sent, it is kept in your browser on this device.
        </li>
        <li>
          The text of your recordings, only if you agree to that too. It is made on our own server,
          and deleted with the recording.
        </li>
        <li>
          A security log of sign-ins and account changes. It never contains passwords or the
          contents of your answers.
        </li>
      </ul>
      <h2>What ThinkTrace does not do</h2>
      <ul>
        <li>No advertising, and no selling or sharing of your data for advertising.</li>
        <li>No third-party trackers or analytics.</li>
        <li>Your recordings and answers are not shown to other learners or to admins.</li>
      </ul>
      <h2>E-mail</h2>
      <p>ThinkTrace e-mails you only to confirm your address and to reset your password.</p>
      <OwnerTodo>Name the e-mail provider once it is chosen (decision D6).</OwnerTodo>
      <h2>Where your data is kept, and for how long</h2>
      <OwnerTodo>
        Name the hosting providers and the country where data is stored (decision D2), and say how
        long recordings are kept (decision D8). Until you delete them, they are kept.
      </OwnerTodo>
      <h2>Your choices</h2>
      <ul>
        <li>
          Change what ThinkTrace does in <TextLink to="/settings">Settings</TextLink>, including
          whether recordings are kept.
        </li>
        <li>
          Downloading a copy of your data and deleting your account will be added to Settings before
          ThinkTrace opens to everyone.
        </li>
      </ul>
      <OwnerTodo>
        Add who is responsible for your data, how to contact them, and your rights under the law
        that applies.
      </OwnerTodo>
    </InfoPage>
  );
}
