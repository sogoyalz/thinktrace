/** Setting up an authenticator app: password, QR code, a first code back, then recovery codes. */
import { type SubmitEvent, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { PasswordInput } from '../../components/ui/FormField.tsx';
import { ERROR_TEXT } from '../../components/ui/styles.ts';
import { messageFor } from '../../lib/api/errors.ts';
import { SignInAgain } from '../account/SignInAgain.tsx';
import { asksToSignInAgain } from '../account/api.ts';
import type { User } from '../auth/session.ts';
import { CodeForm } from './CodeForm.tsx';
import { QrCode } from './QrCode.tsx';
import { RecoveryCodes } from './RecoveryCodes.tsx';
import { type AppSetUp, useReadAgain, useSetUpApp, useTurnOn } from './api.ts';

export function SetUp({ user }: { readonly user: User }) {
  const setUp = useSetUpApp();
  const turnOn = useTurnOn();
  const readAgain = useReadAgain();
  const [password, setPassword] = useState('');
  const [problem, setProblem] = useState<string>();
  const [signInAgain, setSignInAgain] = useState(false);
  const [app, setApp] = useState<AppSetUp>();
  const [codes, setCodes] = useState<readonly string[]>();

  async function begin(event: SubmitEvent) {
    event.preventDefault();
    if (setUp.isPending) return;
    if (user.has_password && password === '') {
      setProblem('Enter your password.');
      return;
    }
    try {
      setApp(await setUp.mutateAsync(user.has_password ? password : null));
      setPassword('');
    } catch (error) {
      if (asksToSignInAgain(error)) setSignInAgain(true);
      else setProblem(messageFor(error));
    }
  }

  if (codes !== undefined) return <RecoveryCodes codes={codes} onKept={() => void readAgain()} />;
  if (app !== undefined) {
    return (
      <div className="flex flex-col gap-4">
        <p>Scan this with an authenticator app on your phone, then enter the code it shows.</p>
        <QrCode rows={app.qr} label="QR code for your authenticator app" />
        <details>
          <summary className="cursor-pointer text-pen">You cannot scan it?</summary>
          <p className="mt-2">
            Enter this key in the app:{' '}
            <code className="[overflow-wrap:anywhere]">{app.key.match(/.{1,4}/g)?.join(' ')}</code>
          </p>
        </details>
        <CodeForm
          action="Turn it on"
          hint="The six digits in the app. They change every half minute."
          onCode={async (code) => {
            setCodes((await turnOn.mutateAsync(code)).recovery_codes);
          }}
        />
      </div>
    );
  }
  return (
    <form noValidate onSubmit={(event) => void begin(event)} className="flex flex-col gap-4">
      {user.has_password ? (
        <PasswordInput
          label="Your password"
          autoComplete="current-password"
          value={password}
          error={problem}
          onChange={(event) => {
            setPassword(event.target.value);
            setProblem(undefined);
          }}
        />
      ) : (
        problem !== undefined && (
          <p role="alert" className={ERROR_TEXT}>
            {problem}
          </p>
        )
      )}
      {signInAgain && <SignInAgain />}
      <Button type="submit" className="self-start" loading={setUp.isPending}>
        Set up an app
      </Button>
    </form>
  );
}
