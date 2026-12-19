import { useQueryClient } from '@tanstack/react-query';
import { type SubmitEvent, useId, useState } from 'react';
import { useNavigate } from 'react-router';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { PasswordInput } from '../../components/ui/FormField.tsx';
import { forgetCsrfToken } from '../../lib/api/client.ts';
import { messageFor } from '../../lib/api/errors.ts';
import { toast } from '../../stores/toasts.ts';
import { type User, switchUser } from '../auth/session.ts';
import { useDeleteAccount } from './api.ts';

export function DeleteAccountCard({ user }: { readonly user: User }) {
  const client = useQueryClient();
  const navigate = useNavigate();
  const remove = useDeleteAccount();
  const formId = useId();
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState('');
  const [problem, setProblem] = useState<string>();

  function close() {
    setOpen(false);
    setPassword('');
    setProblem(undefined);
  }

  async function confirm(event: SubmitEvent) {
    event.preventDefault();
    if (password === '') {
      setProblem('Enter your password to delete your account.');
      return;
    }
    try {
      await remove.mutateAsync(password);
    } catch (error) {
      setProblem(messageFor(error));
      return;
    }
    // The account is gone, so nothing in this browser can be sent or opened any more.
    await import('./deviceData.ts')
      .then((device) => device.clearDeviceData(user.id))
      .catch(() => undefined);
    forgetCsrfToken();
    switchUser(client, null);
    toast.success('Your account and everything in it are deleted.');
    void navigate('/');
  }

  return (
    <Card title="Delete your account">
      <p>
        This deletes your account, code, answers, recordings, their text, feedback and progress, for
        good. Nobody can bring them back. If you want to keep any of it, make a copy first.
      </p>
      <Button
        variant="danger"
        className="self-start"
        onClick={() => {
          setOpen(true);
        }}
      >
        Delete your account
      </Button>
      <Dialog
        open={open}
        onClose={close}
        title="Delete your account?"
        description={`Everything kept for ${user.email} is deleted now, and this cannot be undone.`}
        footer={
          <>
            <Button variant="ghost" onClick={close}>
              Keep my account
            </Button>
            <Button variant="danger" type="submit" form={formId} loading={remove.isPending}>
              Delete everything
            </Button>
          </>
        }
      >
        <form id={formId} noValidate onSubmit={(event) => void confirm(event)}>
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
        </form>
      </Dialog>
    </Card>
  );
}
