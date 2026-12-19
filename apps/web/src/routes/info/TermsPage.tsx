import { TextLink } from '../../components/ui/Link.tsx';
import { InfoPage, OwnerTodo } from './InfoPage.tsx';

export function TermsPage() {
  return (
    <InfoPage title="Terms of use" legal>
      <h2>What ThinkTrace is for</h2>
      <p>
        ThinkTrace is a tool for practising interviews. Its feedback describes your practice
        sessions. It is not an assessment of your ability, and it does not predict interview results
        or hiring decisions.
      </p>
      <h2>Your account</h2>
      <ul>
        <li>One account is for one person. Keep your password to yourself.</li>
        <li>
          You can stop using ThinkTrace at any time, and delete your account in{' '}
          <TextLink to="/settings">Settings</TextLink>. Download a copy of your data first if you
          want to keep it: a deleted account cannot be brought back.
        </li>
      </ul>
      <OwnerTodo>Set the minimum age for an account (decision D8).</OwnerTodo>
      <h2>Using ThinkTrace fairly</h2>
      <ul>
        <li>Do not try to break, overload or get around the security of the site.</li>
        <li>Do not put other people’s personal details into your answers or recordings.</li>
        <li>Do not copy the lessons, problems or audio to publish elsewhere.</li>
      </ul>
      <h2>What you write and say</h2>
      <p>
        Your code, answers and recordings stay yours. ThinkTrace keeps them only to give you the
        service, as the <TextLink to="/privacy">privacy notice</TextLink> describes.
      </p>
      <OwnerTodo>
        Add who provides ThinkTrace, the limits of its responsibility, how these terms can change,
        the law that applies, and a contact address.
      </OwnerTodo>
    </InfoPage>
  );
}
