import { useState } from 'react';
import { Badge } from '../../components/ui/Badge.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { ResendVerification } from '../auth/ResendVerification.tsx';
import type { User } from '../auth/session.ts';
import { useSendsEmail } from '../auth/siteFlags.ts';
import { ChangeEmailButton } from './ChangeEmailButton.tsx';
import { ChangeNameButton } from './ChangeNameButton.tsx';

export function AccountCard({ user }: { readonly user: User }) {
  const [sentTo, setSentTo] = useState<string | null>(null);
  const sendsEmail = useSendsEmail();
  return (
    <Card title="Your account">
      <dl className="grid gap-x-6 gap-y-2 sm:grid-cols-[auto_1fr]">
        <dt className="font-semibold">Name</dt>
        <dd className="[overflow-wrap:anywhere]">{user.display_name}</dd>
        <dt className="font-semibold">E-mail</dt>
        <dd className="flex flex-wrap items-center gap-2 [overflow-wrap:anywhere]">
          {user.email}
          {user.email_verified ? (
            <Badge tone="success">Confirmed</Badge>
          ) : (
            sendsEmail && <Badge tone="warning">Not confirmed yet</Badge>
          )}
        </dd>
      </dl>
      <div className="flex flex-wrap gap-2">
        <ChangeNameButton name={user.display_name} />
        {sendsEmail && <ChangeEmailButton user={user} onSent={setSentTo} />}
      </div>
      <p role="status" className={sentTo === null ? 'sr-only' : '[overflow-wrap:anywhere]'}>
        {sentTo !== null && sentTo.toLowerCase() !== user.email.toLowerCase() && (
          <>
            Open the link we sent to <strong>{sentTo}</strong> to finish the change. It works for 30
            minutes.
          </>
        )}
      </p>
      {sendsEmail && !user.email_verified && (
        <div className="flex flex-col gap-2">
          <p>Confirm your address with the link we e-mailed you. It works for 30 minutes.</p>
          <ResendVerification size="sm" />
        </div>
      )}
      {sendsEmail ? (
        <p>
          {!user.has_password && 'You sign in with Google. '}
          <TextLink to="/reset">
            {user.has_password ? 'Change your password' : 'Choose a password as well'}
          </TextLink>{' '}
          <span className="text-graphite">(we e-mail you a link to choose a new one)</span>
        </p>
      ) : (
        <p className="text-graphite">
          {user.has_password
            ? 'ThinkTrace sends no e-mail, so your address and password cannot be changed here.'
            : 'You sign in with Google.'}
        </p>
      )}
    </Card>
  );
}
