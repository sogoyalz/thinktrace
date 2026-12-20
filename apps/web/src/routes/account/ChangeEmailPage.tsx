/**
 * /change-email: the page the link to a new address opens (/change-email#token=…). The token is
 * read once, removed from the address bar, and sent to the API.
 */
import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { AuthFrame } from '../../features/auth/AuthFrame.tsx';
import { tokenFromHash, useConfirmEmailChange, useSession } from '../../features/auth/session.ts';
import { isApiError } from '../../lib/api/errors.ts';

export function ChangeEmailPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const [token] = useState(() => tokenFromHash(location.hash));
  const { user } = useSession();
  const change = useConfirmEmailChange(token);

  // Take the token out of the address bar, so it is not kept in history or shared by accident.
  useEffect(() => {
    if (location.hash !== '') {
      void navigate({ pathname: location.pathname, search: location.search }, { replace: true });
    }
  }, [location.hash, location.pathname, location.search, navigate]);

  const settings = (
    <p>
      To ask for a link, go to <TextLink to="/settings">Settings</TextLink> and choose “Change your
      e-mail”.
    </p>
  );
  if (token === null) {
    return <AuthFrame title="Change your e-mail address">{settings}</AuthFrame>;
  }
  if (change.isPending) {
    return (
      <AuthFrame title="Changing your e-mail address">
        <Skeleton label="Changing your e-mail address" lines={2} />
      </AuthFrame>
    );
  }
  if (change.isError) {
    if (isApiError(change.error) && change.error.code === 'invalid_token') {
      return (
        <AuthFrame
          title="This link no longer works"
          intro={<p>Links work once, for 30 minutes. Your address has not changed.</p>}
        >
          {settings}
        </AuthFrame>
      );
    }
    return (
      <AuthFrame title="Change your e-mail address">
        <ErrorState
          title="Your address was not changed"
          error={change.error}
          onRetry={() => void change.refetch()}
        />
      </AuthFrame>
    );
  }
  return (
    <AuthFrame
      title="Your e-mail address is changed"
      intro={
        <p className="[overflow-wrap:anywhere]">
          From now on, sign in with <strong>{change.data.email}</strong>.
        </p>
      }
    >
      <ButtonLink to={user ? '/settings' : '/login'} className="self-start">
        {user ? 'Go to Settings' : 'Sign in'}
      </ButtonLink>
    </AuthFrame>
  );
}
