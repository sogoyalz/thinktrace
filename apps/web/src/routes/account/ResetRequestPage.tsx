/**
 * /reset: ask for a link to choose a new password. The answer is the same whether or not an
 * account uses the address, so the page cannot be used to find out who has an account.
 */
import { type SubmitEvent, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { ErrorSummary } from '../../components/ui/ErrorSummary.tsx';
import { Input } from '../../components/ui/FormField.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { AuthFrame } from '../../features/auth/AuthFrame.tsx';
import { useRequestReset } from '../../features/auth/session.ts';
import { useSendsEmail } from '../../features/auth/siteFlags.ts';
import {
  type FieldErrors,
  emailProblem,
  problemsIn,
  serverProblems,
  useFormValidation,
} from '../../lib/forms.ts';

type Field = 'email';
const FIELDS: readonly Field[] = ['email'];
const idFor = (field: Field) => `reset-${field}`;

export function ResetRequestPage() {
  const request = useRequestReset();
  const sendsEmail = useSendsEmail();
  const [email, setEmail] = useState('');
  const errors: FieldErrors<Field> = { email: emailProblem(email) };
  const form = useFormValidation(errors);

  const footer = (
    <p>
      Remembered it? <TextLink to="/login">Sign in</TextLink>
    </p>
  );

  if (!sendsEmail) {
    return (
      <AuthFrame title="Your password cannot be reset here" footer={footer}>
        <p>
          ThinkTrace does not send e-mail, so it cannot send you a link to choose a new password.
          Look in your browser or password manager: it may have saved the one you use.
        </p>
        <p>
          If it is lost, you can <TextLink to="/signup">create another account</TextLink> with a
          different address.
        </p>
      </AuthFrame>
    );
  }

  if (request.isSuccess) {
    return (
      <AuthFrame title="Check your e-mail" footer={footer}>
        <div role="status" className="flex flex-col gap-3">
          <p className="flex items-start gap-2">
            <Icon name="check" className="mt-0.5 shrink-0 text-ok" />
            <span>{request.data.message}</span>
          </p>
          <p className="text-graphite">
            The link works once, for 30 minutes. If nothing arrives, look in your spam folder.
          </p>
          <Button
            variant="secondary"
            className="self-start"
            onClick={() => {
              request.reset();
            }}
          >
            Ask again
          </Button>
        </div>
      </AuthFrame>
    );
  }

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!form.submit() || request.isPending) return;
    request.mutate(email.trim(), {
      onError: () => {
        form.focusSummary();
      },
    });
  }

  const refused = request.isError ? serverProblems(request.error, FIELDS, idFor) : null;

  return (
    <AuthFrame
      title="Reset your password"
      intro={
        <p>
          Enter the address you signed up with. We will e-mail you a link to choose a new password.
        </p>
      }
      footer={footer}
    >
      {form.showProblems && (
        <ErrorSummary problems={problemsIn(errors, FIELDS, idFor)} focusKey={form.focusKey} />
      )}
      {!form.showProblems && refused !== null && (
        <ErrorSummary
          title="The link was not sent"
          message={refused.message}
          problems={refused.problems}
          focusKey={form.focusKey}
        />
      )}
      <form noValidate onSubmit={submit} className="flex flex-col gap-5">
        <Input
          id={idFor('email')}
          label="E-mail address"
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
        <Button type="submit" loading={request.isPending} className="w-full">
          Send the link
        </Button>
      </form>
    </AuthFrame>
  );
}
