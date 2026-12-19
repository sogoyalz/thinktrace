/** "Send a new link" for a signed-in learner whose address is not confirmed yet. */
import { Button } from '../../components/ui/Button.tsx';
import type { ButtonVariant } from '../../components/ui/styles.ts';
import { messageFor } from '../../lib/api/errors.ts';
import { useRequestVerification } from './session.ts';

interface ResendVerificationProps {
  readonly variant?: ButtonVariant;
  readonly size?: 'sm' | 'md';
}

export function ResendVerification({
  variant = 'secondary',
  size = 'md',
}: ResendVerificationProps) {
  const resend = useRequestVerification();
  return (
    <div className="flex flex-col items-start gap-2">
      <Button
        variant={variant}
        size={size}
        loading={resend.isPending}
        onClick={() => {
          resend.mutate();
        }}
      >
        Send a new link
      </Button>
      <p role="status" className="text-sm empty:-mt-2">
        {resend.isSuccess && 'A new link is on its way. It works for 30 minutes.'}
        {resend.isError && (
          <span className="font-semibold text-bad">{messageFor(resend.error)}</span>
        )}
      </p>
    </div>
  );
}
