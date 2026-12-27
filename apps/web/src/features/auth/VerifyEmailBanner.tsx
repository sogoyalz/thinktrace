/**
 * A reminder at the top of every page while a signed-in learner's address is unconfirmed.
 * Left out on /verify and /settings, which say the same thing in full.
 */
import { useLocation } from 'react-router';
import { Icon } from '../../components/ui/Icon.tsx';
import { ResendVerification } from './ResendVerification.tsx';
import { useSession } from './session.ts';
import { useSendsEmail } from './siteFlags.ts';

const PAGES_WITH_THEIR_OWN = ['/verify', '/settings'];

export function VerifyEmailBanner() {
  const { user } = useSession();
  const { pathname } = useLocation();
  const sendsEmail = useSendsEmail();
  if (
    !sendsEmail ||
    user === null ||
    user.email_verified ||
    PAGES_WITH_THEIR_OWN.includes(pathname)
  )
    return null;
  return (
    <section
      aria-label="Confirm your e-mail address"
      className="mb-8 flex flex-col gap-2 rounded-panel bg-warn-soft px-4 py-3 text-sm text-ink sm:flex-row sm:items-center sm:justify-between sm:py-2"
    >
      <p className="flex items-start gap-2">
        <Icon name="info" className="mt-0.5 shrink-0 text-warn" />
        <span>
          Confirm your e-mail address: open the link we sent to{' '}
          <strong className="[overflow-wrap:anywhere]">{user.email}</strong>.
        </span>
      </p>
      <ResendVerification size="sm" />
    </section>
  );
}
