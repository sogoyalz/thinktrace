/**
 * For somebody who only signs in with Google, and so has no password to type: before the account
 * is deleted or moved to another address, they sign in once more.
 */
import { TextLink } from '../../components/ui/Link.tsx';
import { GoogleButton } from '../auth/GoogleButton.tsx';

export function SignInAgain() {
  return (
    <div role="alert" className="flex flex-col gap-3">
      <p>
        To be sure it is you, sign in with Google once more, then come back here within 10 minutes.
        You can also <TextLink to="/reset">choose a password</TextLink> and use that.
      </p>
      <GoogleButton next="/settings" />
    </div>
  );
}
