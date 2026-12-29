/**
 * /google: where the API sends people when they come back from Google. Whoever has an account
 * goes straight on. Somebody new chooses a name and agrees to the terms, and somebody whose
 * address already has an account types its password once, to connect the two.
 */
import { type SubmitEvent, useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router';
import { Button } from '../../components/ui/Button.tsx';
import { Checkbox } from '../../components/ui/Checkbox.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { ErrorSummary } from '../../components/ui/ErrorSummary.tsx';
import { Input, PasswordInput } from '../../components/ui/FormField.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { AuthFrame } from '../../features/auth/AuthFrame.tsx';
import { GoogleButton } from '../../features/auth/GoogleButton.tsx';
import { useGoogleLink, useGooglePending, useGoogleSignup } from '../../features/auth/google.ts';
import { safeNext, signupPath } from '../../features/auth/paths.ts';
import { useSession } from '../../features/auth/session.ts';
import { useSendsEmail, useSiteFlags } from '../../features/auth/siteFlags.ts';
import { useDestination } from '../../features/auth/useDestination.ts';
import { browserTimeZone } from '../../features/settings/settings.ts';
import { isApiError } from '../../lib/api/errors.ts';
import {
  type FieldErrors,
  problemsIn,
  serverProblems,
  useFormValidation,
} from '../../lib/forms.ts';
import { TERMS_VERSION } from '../../lib/legal.ts';
import { toast } from '../../stores/toasts.ts';

const NAME_MAX = 60;

export function GooglePage() {
  const session = useSession();
  const [params] = useSearchParams();
  const next = safeNext(params.get('next'));
  const destination = useDestination();
  const navigate = useNavigate();
  const signedIn = session.user !== null;
  const pending = useGooglePending(session.status === 'success' && !signedIn);

  // Also after either form below: both sign the learner in.
  useEffect(() => {
    if (!signedIn) return undefined;
    let left = false;
    void destination(next).then((to) => {
      if (!left) void navigate(to, { replace: true });
    });
    return () => {
      left = true;
    };
  }, [signedIn, destination, next, navigate]);

  if (session.status === 'error')
    return (
      <ErrorState
        title="We could not check your sign-in"
        error={session.error}
        onRetry={session.retry}
      />
    );
  if (pending.isError)
    return (
      <ErrorState
        title="We could not check your sign-in"
        error={pending.error}
        onRetry={() => void pending.refetch()}
      />
    );
  if (signedIn || pending.data === undefined)
    return <Skeleton label="Signing you in" className="py-6" />;

  const { step, email, display_name: name } = pending.data;
  if (step === 'signup') return <NewAccount email={email ?? ''} name={name ?? ''} next={next} />;
  if (step === 'link') return <ConnectAccount email={email ?? ''} next={next} />;
  return <StartAgain next={next} />;
}

function StartAgain({ next }: { readonly next: string }) {
  return (
    <AuthFrame
      title="Continue with Google"
      intro={
        <p>Nothing is waiting here. It may have taken too long. You can simply start again.</p>
      }
      footer={
        <p>
          <TextLink to="/login">Sign in with your e-mail address</TextLink>
        </p>
      }
    >
      <GoogleButton next={next} />
    </AuthFrame>
  );
}

/** Too late: the API has forgotten what Google said, so the only way on is through Google. */
function tookTooLong(error: unknown): boolean {
  return isApiError(error) && (error.code === 'google_expired' || error.code === 'email_taken');
}

interface StepProps {
  readonly email: string;
  readonly next: string;
}

type NewField = 'display_name' | 'invite_code' | 'terms';
const NEW_FIELDS: readonly NewField[] = ['display_name', 'invite_code', 'terms'];
const newId = (field: NewField) => `google-${field.replace('_', '-')}`;

function NewAccount({ email, name: suggested, next }: StepProps & { readonly name: string }) {
  const flags = useSiteFlags();
  const sendsEmail = useSendsEmail();
  const signup = useGoogleSignup();
  const [name, setName] = useState(suggested);
  const [inviteCode, setInviteCode] = useState('');
  const [agreed, setAgreed] = useState(false);

  const needsInvite = flags.data?.signup_mode === 'invite';
  const errors: FieldErrors<NewField> = {
    display_name:
      name.trim() === ''
        ? 'Enter your name.'
        : name.trim().length > NAME_MAX
          ? `Use at most ${String(NAME_MAX)} characters.`
          : undefined,
    invite_code: needsInvite && inviteCode.trim() === '' ? 'Enter your invite code.' : undefined,
    terms: agreed ? undefined : 'Tick the box to agree to the terms of use and the privacy notice.',
  };
  const form = useFormValidation(errors);
  const refused = signup.isError ? serverProblems(signup.error, NEW_FIELDS, newId) : null;

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!form.submit() || signup.isPending) return;
    signup.mutate(
      {
        display_name: name.trim(),
        terms_version: TERMS_VERSION,
        timezone: browserTimeZone(),
        ...(needsInvite ? { invite_code: inviteCode.trim() } : {}),
      },
      {
        onSuccess: (created) => {
          toast.success(
            created.email_verified || !sendsEmail
              ? 'Account created.'
              : `Account created. We sent a link to ${created.email} to confirm it.`,
          );
        },
        onError: () => {
          form.focusSummary();
        },
      },
    );
  }

  return (
    <AuthFrame
      title="Create your account"
      intro={
        <p className="[overflow-wrap:anywhere]">
          You are signed in to Google as <strong>{email}</strong>. ThinkTrace has no account for
          this address yet.
        </p>
      }
      footer={
        <p>
          Not the address you want?{' '}
          <TextLink to={signupPath(next)}>Create an account another way</TextLink>
        </p>
      }
    >
      {form.showProblems && (
        <ErrorSummary problems={problemsIn(errors, NEW_FIELDS, newId)} focusKey={form.focusKey} />
      )}
      {!form.showProblems && refused !== null && (
        <ErrorSummary
          title="Your account was not created"
          message={refused.message}
          problems={refused.problems}
          focusKey={form.focusKey}
        >
          {tookTooLong(signup.error) && <GoogleButton next={next} />}
        </ErrorSummary>
      )}
      <form noValidate onSubmit={submit} className="flex flex-col gap-5">
        <Input
          id={newId('display_name')}
          label="Your name"
          hint="Shown only to you, on your dashboard. A first name is enough."
          autoComplete="name"
          maxLength={NAME_MAX + 20}
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
          onBlur={form.touch('display_name')}
          error={form.shown('display_name')}
        />
        {needsInvite && (
          <Input
            id={newId('invite_code')}
            label="Invite code"
            hint="ThinkTrace is open to invited people for now. The code is in your invitation."
            autoComplete="off"
            spellCheck={false}
            value={inviteCode}
            onChange={(event) => {
              setInviteCode(event.target.value);
            }}
            onBlur={form.touch('invite_code')}
            error={form.shown('invite_code')}
          />
        )}
        <Checkbox
          id={newId('terms')}
          label="I agree to the terms of use and the privacy notice"
          hint={
            <>
              Read the <TextLink to="/terms">terms of use</TextLink> and the{' '}
              <TextLink to="/privacy">privacy notice</TextLink>.
            </>
          }
          checked={agreed}
          onChange={(event) => {
            setAgreed(event.target.checked);
          }}
          onBlur={form.touch('terms')}
          error={form.shown('terms')}
        />
        <Button type="submit" loading={signup.isPending} className="w-full">
          Create account
        </Button>
      </form>
    </AuthFrame>
  );
}

type ConnectField = 'password';
const CONNECT_FIELDS: readonly ConnectField[] = ['password'];
const connectId = (field: ConnectField) => `google-${field}`;

function ConnectAccount({ email, next }: StepProps) {
  const link = useGoogleLink();
  const [password, setPassword] = useState('');
  const errors: FieldErrors<ConnectField> = {
    password: password === '' ? 'Enter your ThinkTrace password.' : undefined,
  };
  const form = useFormValidation(errors);
  const refused = link.isError ? serverProblems(link.error, CONNECT_FIELDS, connectId) : null;

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!form.submit() || link.isPending) return;
    link.mutate(password, {
      onSuccess: () => {
        toast.success('Google is connected. Next time, it signs you in.');
      },
      onError: () => {
        form.focusSummary();
      },
    });
  }

  return (
    <AuthFrame
      title="Connect Google to your account"
      intro={
        <p className="[overflow-wrap:anywhere]">
          <strong>{email}</strong> already has a ThinkTrace account. Enter its password once to show
          that it is yours. After that, Google signs you in.
        </p>
      }
      footer={
        <p>
          <TextLink to="/reset">Forgot your password?</TextLink> Choose a new one, then continue
          with Google again.
        </p>
      }
    >
      {form.showProblems && (
        <ErrorSummary
          problems={problemsIn(errors, CONNECT_FIELDS, connectId)}
          focusKey={form.focusKey}
        />
      )}
      {!form.showProblems && refused !== null && (
        <ErrorSummary
          title="Google is not connected yet"
          message={refused.message}
          problems={refused.problems}
          focusKey={form.focusKey}
        >
          {tookTooLong(link.error) && <GoogleButton next={next} />}
        </ErrorSummary>
      )}
      <form noValidate onSubmit={submit} className="flex flex-col gap-5">
        {/* Tells password managers which account this is. */}
        <input hidden name="username" autoComplete="username" value={email} readOnly />
        <PasswordInput
          id={connectId('password')}
          label="Your ThinkTrace password"
          hint="Not your Google password. ThinkTrace never asks for that one."
          autoComplete="current-password"
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
          }}
          onBlur={form.touch('password')}
          error={form.shown('password')}
        />
        <Button type="submit" loading={link.isPending} className="w-full">
          Connect and sign in
        </Button>
      </form>
    </AuthFrame>
  );
}
