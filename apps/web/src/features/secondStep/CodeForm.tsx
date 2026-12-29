/** One field for a code from the authenticator app, or a recovery code. */
import { type SubmitEvent, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Input } from '../../components/ui/FormField.tsx';
import type { ButtonVariant } from '../../components/ui/styles.ts';
import { messageFor } from '../../lib/api/errors.ts';

interface CodeFormProps {
  readonly action: string;
  readonly hint: string;
  readonly variant?: ButtonVariant;
  /** Resolves when the code was taken; whatever it throws is shown at the field. */
  readonly onCode: (code: string) => Promise<unknown>;
  readonly onCancel?: () => void;
}

export function CodeForm({ action, hint, variant = 'primary', onCode, onCancel }: CodeFormProps) {
  const [code, setCode] = useState('');
  const [problem, setProblem] = useState<string>();
  const [busy, setBusy] = useState(false);

  async function submit(event: SubmitEvent) {
    event.preventDefault();
    if (busy) return;
    if (code.replaceAll(/[\s-]/g, '').length < 6) {
      setProblem('Enter the six digits your app shows now.');
      return;
    }
    setBusy(true);
    try {
      await onCode(code);
    } catch (error) {
      setProblem(messageFor(error));
      setCode(''); // It does not work a second time.
    } finally {
      setBusy(false);
    }
  }

  return (
    <form noValidate onSubmit={(event) => void submit(event)} className="flex flex-col gap-4">
      <Input
        label="Code"
        hint={hint}
        error={problem}
        value={code}
        autoComplete="one-time-code"
        autoCapitalize="none"
        autoCorrect="off"
        spellCheck={false}
        maxLength={40}
        className="max-w-60 font-mono"
        onChange={(event) => {
          setCode(event.target.value);
          setProblem(undefined);
        }}
      />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" variant={variant} loading={busy}>
          {action}
        </Button>
        {onCancel && (
          <Button variant="ghost" onClick={onCancel}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  );
}
