/**
 * /verify: the page the confirmation e-mail links to (/verify#token=…). The token is read once,
 * removed from the address bar, and sent to the API. Without a token, the page explains where
 * the link is and offers a new one.
 */
import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { AuthFrame } from '../../features/auth/AuthFrame.tsx';
import { ResendVerification } from '../../features/auth/ResendVerification.tsx';
import { tokenFromHash, useSession, useVerifyEmail } from '../../features/auth/session.ts';
import { useSendsEmail } from '../../features/auth/siteFlags.ts';
import { isApiError } from '../../lib/api/errors.ts';

export function VerifyPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const [token] = useState(() => tokenFromHash(location.hash));
  const { user } = useSession();
  const sendsEmail = useSendsEmail();
  const verify = useVerifyEmail(token);

  // Take the token out of the address bar, so it is not kept in history or shared by accident.
  useEffect(() => {
    if (location.hash !== '') {
      void navigate({ pathname: location.pathname, search: location.search }, { replace: true });
    }
  }, [location.hash, location.pathname, location.search, navigate]);

  if (token === null) {
    if (user?.email_verified) {
      return (
        <AuthFrame title="Your e-mail address is confirmed">
          <ButtonLink to="/dashboard" className="self-start">
            Go to your dashboard
          </ButtonLink>
        </AuthFrame>
      );
    }
    if (!sendsEmail) {
      return (
        <AuthFrame title="There is nothing to confirm">
          <p>ThinkTrace does not send e-mail. Your account works without confirming its address.</p>
          <ButtonLink to={user ? '/dashboard' : '/login'} className="self-start">
            {user ? 'Go to your dashboard' : 'Sign in'}
          </ButtonLink>
        </AuthFrame>
      );
    }
    return (
      <AuthFrame
        title="Confirm your e-mail address"
        intro={
          <>
            <p>
              We sent a link to {user ? user.email : 'your e-mail address'}. Open it on this device
              to confirm the address. The link works for 30 minutes.
            </p>
            <p>If you cannot find the e-mail, look in your spam folder.</p>
          </>
        }
      >
        {user ? (
          <ResendVerification />
        ) : (
          <p>
            To ask for a new link, <TextLink to="/login?next=/verify">sign in</TextLink> first.
          </p>
        )}
      </AuthFrame>
    );
  }

  if (verify.isPending) {
    return (
      <AuthFrame title="Confirming your e-mail address">
        <Skeleton label="Confirming your e-mail address" lines={2} />
      </AuthFrame>
    );
  }

  if (verify.isError) {
    const expired = isApiError(verify.error) && verify.error.code === 'invalid_token';
    if (!expired) {
      return (
        <AuthFrame title="Confirm your e-mail address">
          <ErrorState
            title="Your address was not confirmed"
            error={verify.error}
            onRetry={() => void verify.refetch()}
          />
        </AuthFrame>
      );
    }
    return (
      <AuthFrame
        title="This link no longer works"
        intro={<p>Links work once, for 30 minutes. Ask for a new one and use the newest e-mail.</p>}
      >
        {user ? (
          user.email_verified ? (
            <p>Your address is already confirmed, so there is nothing more to do.</p>
          ) : (
            <ResendVerification variant="primary" />
          )
        ) : (
          <p>
            <TextLink to="/login?next=/verify">Sign in</TextLink> to ask for a new link.
          </p>
        )}
      </AuthFrame>
    );
  }

  return (
    <AuthFrame title="Your e-mail address is confirmed">
      <p className="flex items-center gap-2 font-semibold text-ok">
        <Icon name="check" />
        Thank you. Your account is ready.
      </p>
      <ButtonLink to={user ? '/dashboard' : '/login'} className="self-start">
        {user ? 'Go to your dashboard' : 'Sign in'}
      </ButtonLink>
    </AuthFrame>
  );
}
