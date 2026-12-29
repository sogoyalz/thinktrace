/**
 * /signup: create an account with a name, an e-mail address and a password, or with Google. Sign-up can be
 * open, by invite code only, or closed (the API's SIGNUP_MODE); the page follows /health.
 * On success the learner is signed in and goes to the page they came for (?next=) or, without one,
 * to onboarding; a link to confirm the address is e-mailed at the same time.
 */
import { type SubmitEvent, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router';
import { Button } from '../../components/ui/Button.tsx';
import { Checkbox } from '../../components/ui/Checkbox.tsx';
import { ErrorSummary } from '../../components/ui/ErrorSummary.tsx';
import { Input, PasswordInput } from '../../components/ui/FormField.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { AuthFrame } from '../../features/auth/AuthFrame.tsx';
import { GoogleButton } from '../../features/auth/GoogleButton.tsx';
import { loginPath, safeNext } from '../../features/auth/paths.ts';
import { useRegister, useSession } from '../../features/auth/session.ts';
import { useSendsEmail, useSiteFlags } from '../../features/auth/siteFlags.ts';
import { browserTimeZone } from '../../features/settings/settings.ts';
import { isApiError } from '../../lib/api/errors.ts';
import {
  type FieldErrors,
  PASSWORD_MIN,
  emailProblem,
  newPasswordProblem,
  problemsIn,
  serverProblems,
  useFormValidation,
} from '../../lib/forms.ts';
import { TERMS_VERSION } from '../../lib/legal.ts';
import { toast } from '../../stores/toasts.ts';

type Field = 'display_name' | 'email' | 'password' | 'invite_code' | 'terms';
const FIELDS: readonly Field[] = ['display_name', 'email', 'password', 'invite_code', 'terms'];
const idFor = (field: Field) => `signup-${field.replace('_', '-')}`;

const NAME_MAX = 60;

export function SignupPage() {
  const flags = useSiteFlags();
  const { user } = useSession();
  const register = useRegister();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const next = safeNext(params.get('next'));
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [inviteCode, setInviteCode] = useState('');
  const [agreed, setAgreed] = useState(false);

  const mode = flags.data?.signup_mode ?? 'open';
  const sendsEmail = useSendsEmail();
  const needsInvite = mode === 'invite';
  const errors: FieldErrors<Field> = {
    display_name:
      name.trim() === ''
        ? 'Enter your name.'
        : name.trim().length > NAME_MAX
          ? `Use at most ${String(NAME_MAX)} characters.`
          : undefined,
    email: emailProblem(email),
    password: newPasswordProblem(password, email),
    invite_code: needsInvite && inviteCode.trim() === '' ? 'Enter your invite code.' : undefined,
    terms: agreed ? undefined : 'Tick the box to agree to the terms of use and the privacy notice.',
  };
  const form = useFormValidation(errors);

  if (register.isSuccess) return null; // on the way to the next page

  if (user !== null) {
    return (
      <AuthFrame
        title="You already have an account"
        intro={<p>You are signed in as {user.email}.</p>}
      >
        <ButtonLink to="/dashboard" className="self-start">
          Go to your dashboard
        </ButtonLink>
      </AuthFrame>
    );
  }

  if (mode === 'closed') {
    return (
      <AuthFrame
        title="Sign-up is closed at the moment"
        intro={<p>New accounts cannot be made right now. If you already have one, sign in.</p>}
      >
        <ButtonLink to="/login" className="self-start">
          Sign in
        </ButtonLink>
      </AuthFrame>
    );
  }

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!form.submit() || register.isPending) return;
    register.mutate(
      {
        display_name: name.trim(),
        email: email.trim(),
        password,
        terms_version: TERMS_VERSION,
        timezone: browserTimeZone(),
        ...(needsInvite ? { invite_code: inviteCode.trim() } : {}),
      },
      {
        onSuccess: (created) => {
          toast.success(
            sendsEmail
              ? `Account created. We sent a link to ${created.email} to confirm it.`
              : 'Account created.',
          );
          // The page they came for, or else the first questions, as after signing in.
          void navigate(next === '/' ? '/onboarding' : next, { replace: true });
        },
        onError: () => {
          form.focusSummary();
        },
      },
    );
  }

  const refused = register.isError ? serverProblems(register.error, FIELDS, idFor) : null;
  const emailTaken = isApiError(register.error) && register.error.code === 'email_taken';

  return (
    <AuthFrame
      title="Create an account"
      intro={
        <p>
          An account keeps your practice sessions and your progress. You choose later whether to
          speak or type your answers.
        </p>
      }
      footer={
        <p>
          Already have an account? <TextLink to={loginPath(next)}>Sign in</TextLink>
        </p>
      }
    >
      {form.showProblems && (
        <ErrorSummary problems={problemsIn(errors, FIELDS, idFor)} focusKey={form.focusKey} />
      )}
      {!form.showProblems && refused !== null && (
        <ErrorSummary
          title="Your account was not created"
          message={refused.message}
          problems={refused.problems}
          focusKey={form.focusKey}
        >
          {emailTaken && (
            <p>
              <TextLink to={loginPath(next)}>Sign in with this address</TextLink>
              {sendsEmail && (
                <>
                  {' '}
                  or <TextLink to="/reset">reset its password</TextLink>
                </>
              )}
              .
            </p>
          )}
        </ErrorSummary>
      )}

      <GoogleButton next={next} divider="below" />
      <form noValidate onSubmit={submit} className="flex flex-col gap-5">
        <Input
          id={idFor('display_name')}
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
        <Input
          id={idFor('email')}
          label="E-mail address"
          hint={
            sendsEmail
              ? 'We send a link here to confirm it is yours.'
              : 'You sign in with it. ThinkTrace sends no e-mail.'
          }
          type="email"
          autoComplete="email"
          inputMode="email"
          spellCheck={false}
          value={email}
          onChange={(event) => {
            setEmail(event.target.value);
          }}
          onBlur={form.touch('email')}
          error={form.shown('email')}
        />
        <PasswordInput
          id={idFor('password')}
          label="Password"
          hint={`At least ${String(PASSWORD_MIN)} characters. A few words in a row are easier to remember than symbols.${sendsEmail ? '' : ' Keep it safe: a forgotten password cannot be reset.'}`}
          autoComplete="new-password"
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
          }}
          onBlur={form.touch('password')}
          error={form.shown('password')}
        />
        {needsInvite && (
          <Input
            id={idFor('invite_code')}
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
          id={idFor('terms')}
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
        <Button type="submit" loading={register.isPending} className="w-full">
          Create account
        </Button>
      </form>
    </AuthFrame>
  );
}
