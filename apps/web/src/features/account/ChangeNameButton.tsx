import { type SubmitEvent, useId, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { Input } from '../../components/ui/FormField.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { toast } from '../../stores/toasts.ts';
import { useChangeName } from './api.ts';

export function ChangeNameButton({ name }: { readonly name: string }) {
  const change = useChangeName();
  const formId = useId();
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState(name);
  const [problem, setProblem] = useState<string>();

  function close() {
    setOpen(false);
    setProblem(undefined);
  }

  async function save(event: SubmitEvent) {
    event.preventDefault();
    if (value.trim() === '') {
      setProblem('Enter a name.');
      return;
    }
    try {
      await change.mutateAsync(value.trim());
    } catch (error) {
      setProblem(messageFor(error));
      return;
    }
    close();
    toast.success('Your name is changed.');
  }

  return (
    <>
      <Button
        size="sm"
        variant="secondary"
        onClick={() => {
          setValue(name);
          setOpen(true);
        }}
      >
        Change your name
      </Button>
      <Dialog
        open={open}
        onClose={close}
        title="Change your name"
        footer={
          <>
            <Button variant="ghost" onClick={close}>
              Cancel
            </Button>
            <Button type="submit" form={formId} loading={change.isPending}>
              Save name
            </Button>
          </>
        }
      >
        <form id={formId} noValidate onSubmit={(event) => void save(event)}>
          <Input
            label="Your name"
            autoComplete="name"
            maxLength={60}
            value={value}
            error={problem}
            onChange={(event) => {
              setValue(event.target.value);
              setProblem(undefined);
            }}
          />
        </form>
      </Dialog>
    </>
  );
}
