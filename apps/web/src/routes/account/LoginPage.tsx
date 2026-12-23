/**
 * /login: sign in with e-mail and password, or with Google. Sessions last 30 days, so there is no "remember
 * me". Afterwards the learner goes back to where they were heading (?next=), or to onboarding
 * if they have not finished it, or to the dashboard.
 */
import { type SubmitEvent, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router';
import { Button } from '../../components/ui/Button.tsx';
import { ErrorSummary } from '../../components/ui/ErrorSummary.tsx';
import { Input, PasswordInput } from '../../components/ui/FormField.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { AuthFrame } from '../../features/auth/AuthFrame.tsx';
import { GoogleButton } from '../../features/auth/GoogleButton.tsx';
import { googleProblem } from '../../features/auth/google.ts';
import { safeNext, signupPath } from '../../features/auth/paths.ts';
import { useSession, useSignIn } from '../../features/auth/session.ts';
import { useDestination } from '../../features/auth/useDestination.ts';
import {
  type FieldErrors,
  emailProblem,
  problemsIn,
  serverProblems,
  useFormValidation,
} from '../../lib/forms.ts';

type Field = 'email' | 'password';
const FIELDS: readonly Field[] = ['email', 'password'];
const idFor = (field: Field) => `login-${field}`;

export function LoginPage() {
  const { user } = useSession();
  const signIn = useSignIn();
  const destination = useDestination();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const next = safeNext(params.get('next'));
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  const errors: FieldErrors<Field> = {
    email: emailProblem(email),
    password: password === '' ? 'Enter your password.' : undefined,
  };
  const form = useFormValidation(errors);

  if (signIn.isSuccess) return <Skeleton label="Signing you in" className="py-6" />;

  if (user !== null) {
    return (
      <AuthFrame title="You are signed in" intro={<p>You are signed in as {user.email}.</p>}>
        <ButtonLink to={next === '/' ? '/dashboard' : next} className="self-start">
          {next === '/' ? 'Go to your dashboard' : 'Continue'}
        </ButtonLink>
      </AuthFrame>
    );
  }

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!form.submit() || signIn.isPending) return;
    signIn.mutate(
      { email: email.trim(), password },
      {
        onSuccess: () => {
          void destination(next).then((to) => navigate(to, { replace: true }));
        },
        onError: () => {
          form.focusSummary();
        },
      },
    );
  }

  // Why Google sent them back here, until they try something else.
  const google = signIn.isIdle ? googleProblem(params.get('google')) : null;
  const refused = signIn.isError ? serverProblems(signIn.error, FIELDS, idFor) : null;

  return (
    <AuthFrame
      title="Sign in"
      intro={
        next === '/' ? undefined : (
          <p>The page you chose needs an account. It opens once you are signed in.</p>
        )
      }
      footer={
        <>
          <p>
            New to ThinkTrace? <TextLink to={signupPath(next)}>Create an account</TextLink>
          </p>
          <p>
            <TextLink to="/reset">Forgot your password?</TextLink>
          </p>
        </>
      }
    >
      {form.showProblems && (
        <ErrorSummary problems={problemsIn(errors, FIELDS, idFor)} focusKey={form.focusKey} />
      )}
      {!form.showProblems && refused !== null && (
        <ErrorSummary
          title="You are not signed in"
          message={refused.message}
          problems={refused.problems}
          focusKey={form.focusKey}
        />
      )}
      {!form.showProblems && google !== null && (
        <ErrorSummary title="You are not signed in" message={google} focusKey={1} />
      )}
      <form noValidate onSubmit={submit} className="flex flex-col gap-5">
        <Input
          id={idFor('email')}
          label="E-mail address"
          type="email"
          autoComplete="username"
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
          autoComplete="current-password"
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
          }}
          onBlur={form.touch('password')}
          error={form.shown('password')}
        />
        <Button type="submit" loading={signIn.isPending} className="w-full">
          Sign in
        </Button>
      </form>
      <GoogleButton next={next} divider="above" />
    </AuthFrame>
  );
}
