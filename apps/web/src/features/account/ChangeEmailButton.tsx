/** Asks for the new address and the password. The address changes when the e-mailed link is opened. */
import { type SubmitEvent, useId, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { Input, PasswordInput } from '../../components/ui/FormField.tsx';
import { isApiError, messageFor } from '../../lib/api/errors.ts';
import type { User } from '../auth/session.ts';
import { SignInAgain } from './SignInAgain.tsx';
import { asksToSignInAgain, useRequestEmailChange } from './api.ts';

interface Problems {
  readonly email?: string;
  readonly password?: string;
}

interface ChangeEmailButtonProps {
  readonly user: User;
  /** Called with the new address once the link is on its way. */
  readonly onSent: (email: string) => void;
}

export function ChangeEmailButton({ user, onSent }: ChangeEmailButtonProps) {
  const request = useRequestEmailChange();
  const formId = useId();
  const [open, setOpen] = useState(false);
  const [address, setAddress] = useState('');
  const [password, setPassword] = useState('');
  const [problems, setProblems] = useState<Problems>({});
  const [signInAgain, setSignInAgain] = useState(false);

  function close() {
    setOpen(false);
    setAddress('');
    setPassword('');
    setProblems({});
    setSignInAgain(false);
  }

  async function send(event: SubmitEvent) {
    event.preventDefault();
    const wanted = address.trim();
    const found: Problems = {
      ...(/^\S+@\S+\.\S+$/.test(wanted)
        ? {}
        : { email: 'Enter an e-mail address, such as name@example.com.' }),
      ...(user.has_password && password === '' ? { password: 'Enter your password.' } : {}),
    };
    setProblems(found);
    if (Object.keys(found).length > 0) return;
    try {
      await request.mutateAsync({
        email: wanted,
        ...(user.has_password ? { password } : {}),
      });
    } catch (error) {
      if (asksToSignInAgain(error)) {
        setSignInAgain(true);
        return;
      }
      const about = isApiError(error) && error.code === 'wrong_password' ? 'password' : 'email';
      setProblems({ [about]: messageFor(error) });
      return;
    }
    close();
    onSent(wanted);
  }

  return (
    <>
      <Button
        size="sm"
        variant="secondary"
        onClick={() => {
          setOpen(true);
        }}
      >
        Change your e-mail
      </Button>
      <Dialog
        open={open}
        onClose={close}
        title="Change your e-mail address"
        description={`We send a link to the new address. Until you open it, you keep signing in with ${user.has_password ? user.email : 'Google'}.`}
        footer={
          <>
            <Button variant="ghost" onClick={close}>
              Cancel
            </Button>
            <Button type="submit" form={formId} loading={request.isPending}>
              Send the link
            </Button>
          </>
        }
      >
        <form
          id={formId}
          noValidate
          className="flex flex-col gap-4"
          onSubmit={(event) => void send(event)}
        >
          <Input
            label="New e-mail address"
            type="email"
            autoComplete="email"
            maxLength={254}
            value={address}
            error={problems.email}
            onChange={(event) => {
              setAddress(event.target.value);
              setProblems({});
            }}
          />
          {user.has_password && (
            <PasswordInput
              label="Your password"
              autoComplete="current-password"
              value={password}
              error={problems.password}
              onChange={(event) => {
                setPassword(event.target.value);
                setProblems({});
              }}
            />
          )}
          {signInAgain && <SignInAgain />}
        </form>
      </Dialog>
    </>
  );
}
