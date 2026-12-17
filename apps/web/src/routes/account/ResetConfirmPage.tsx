/**
 * /reset/confirm: the page the reset e-mail links to (/reset/confirm#token=…). The learner
 * chooses a new password; the API then signs the account out everywhere, so they sign in again.
 */
import { type SubmitEvent, useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { Button } from '../../components/ui/Button.tsx';
import { ErrorSummary } from '../../components/ui/ErrorSummary.tsx';
import { PasswordInput } from '../../components/ui/FormField.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { AuthFrame } from '../../features/auth/AuthFrame.tsx';
import { tokenFromHash, useResetPassword } from '../../features/auth/session.ts';
import { isApiError } from '../../lib/api/errors.ts';
import {
  type FieldErrors,
  PASSWORD_MIN,
  newPasswordProblem,
  problemsIn,
  serverProblems,
  useFormValidation,
} from '../../lib/forms.ts';

type Field = 'password';
const FIELDS: readonly Field[] = ['password'];
const idFor = (field: Field) => `new-${field}`;

export function ResetConfirmPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const [token] = useState(() => tokenFromHash(location.hash));
  const reset = useResetPassword();
  const [password, setPassword] = useState('');

  useEffect(() => {
    if (location.hash !== '') {
      void navigate({ pathname: location.pathname, search: location.search }, { replace: true });
    }
  }, [location.hash, location.pathname, location.search, navigate]);

  const errors: FieldErrors<Field> = { password: newPasswordProblem(password) };
  const form = useFormValidation(errors);

  if (token === null) {
    return (
      <AuthFrame
        title="Choose a new password"
        intro={
          <p>
            This page needs the link from your e-mail. Open the newest reset e-mail and use its
            link, or ask for a new one.
          </p>
        }
      >
        <ButtonLink to="/reset" className="self-start">
          Ask for a new link
        </ButtonLink>
      </AuthFrame>
    );
  }

  if (reset.isSuccess) {
    return (
      <AuthFrame title="Your password is changed">
        <p className="flex items-start gap-2">
          <Icon name="check" className="mt-0.5 shrink-0 text-ok" />
          <span>
            Sign in with your new password. For safety, every device that was signed in has been
            signed out.
          </span>
        </p>
        <ButtonLink to="/login" className="self-start">
          Sign in
        </ButtonLink>
      </AuthFrame>
    );
  }

  const linkExpired = isApiError(reset.error) && reset.error.code === 'invalid_token';

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (token === null || !form.submit() || reset.isPending) return;
    reset.mutate(
      { token, password },
      {
        onError: () => {
          form.focusSummary();
        },
      },
    );
  }

  const refused = reset.isError ? serverProblems(reset.error, FIELDS, idFor) : null;

  return (
    <AuthFrame title="Choose a new password">
      {form.showProblems && (
        <ErrorSummary problems={problemsIn(errors, FIELDS, idFor)} focusKey={form.focusKey} />
      )}
      {!form.showProblems && refused !== null && (
        <ErrorSummary
          title="Your password was not changed"
          message={refused.message}
          problems={refused.problems}
          focusKey={form.focusKey}
        >
          {linkExpired && (
            <p>
              <TextLink to="/reset">Ask for a new link</TextLink>
            </p>
          )}
        </ErrorSummary>
      )}
      <form noValidate onSubmit={submit} className="flex flex-col gap-5">
        <PasswordInput
          id={idFor('password')}
          label="New password"
          hint={`At least ${String(PASSWORD_MIN)} characters. Use Show to check what you typed.`}
          autoComplete="new-password"
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
          }}
          onBlur={form.touch('password')}
          error={form.shown('password')}
        />
        <Button type="submit" loading={reset.isPending} className="self-start">
          Change password
        </Button>
      </form>
    </AuthFrame>
  );
}
