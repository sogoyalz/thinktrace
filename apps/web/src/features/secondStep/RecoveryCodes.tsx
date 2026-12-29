/** The ten recovery codes, shown this one time. */
import { useEffect, useRef } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { toast } from '../../stores/toasts.ts';

interface RecoveryCodesProps {
  readonly codes: readonly string[];
  readonly onKept: () => void;
}

export function RecoveryCodes({ codes, onKept }: RecoveryCodesProps) {
  const start = useRef<HTMLParagraphElement>(null);
  useEffect(() => {
    start.current?.focus(); // The form before it is gone, with the button that was pressed.
  }, []);
  return (
    <div className="flex flex-col gap-4">
      <p ref={start} tabIndex={-1} className="focus:outline-none">
        <strong>Keep these recovery codes somewhere other than your phone.</strong> Each works once
        in place of a code from your app. They are not shown again.
      </p>
      <ul aria-label="Recovery codes" className="grid gap-x-8 gap-y-1 font-mono sm:grid-cols-2">
        {codes.map((code) => (
          <li key={code}>{code}</li>
        ))}
      </ul>
      <div className="flex flex-wrap gap-3">
        <Button onClick={onKept}>I have kept them</Button>
        <Button
          variant="secondary"
          onClick={() => {
            navigator.clipboard.writeText(codes.join('\n')).then(
              () => toast.success('The recovery codes are copied.'),
              () => toast.error('Copying did not work. Select the codes and copy them yourself.'),
            );
          }}
        >
          Copy the codes
        </Button>
      </div>
    </div>
  );
}
