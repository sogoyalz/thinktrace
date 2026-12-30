/** Lets the learner say that a finding is wrong, and shows what became of that. */
import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { Textarea } from '../../components/ui/FormField.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { toast } from '../../stores/toasts.ts';
import { type Finding, useDispute } from './api.ts';

const MAX_REASON = 1000;

const DISPUTE_WORDS = {
  open: 'You said this is wrong. Nobody has looked at it yet.',
  accepted: 'You said this is wrong, and we agree. It no longer counts on your dashboard.',
  rejected: 'You said this is wrong. We looked at it and kept it as it is.',
} as const;

export function Dispute({
  finding,
  sessionId,
}: {
  readonly finding: Finding;
  readonly sessionId: string;
}) {
  const dispute = useDispute(sessionId);
  const [asking, setAsking] = useState(false);
  const [reason, setReason] = useState('');
  const [missing, setMissing] = useState(false);
  const { criterion_name: name, dispute_status: status } = finding;

  function send() {
    const words = reason.trim();
    setMissing(words === '');
    if (words === '') return;
    dispute.mutate(
      { id: finding.id, reason: words },
      {
        onSuccess: () => {
          setAsking(false);
          toast.success('Thank you. We will look at it.');
        },
      },
    );
  }

  return (
    <>
      {status !== 'none' && (
        <p className="text-sm text-graphite">
          {DISPUTE_WORDS[status]}
          {finding.dispute_reason !== null && ` Your reason: ${finding.dispute_reason}`}
        </p>
      )}
      {(status === 'none' || status === 'open') && (
        <Button
          variant="ghost"
          size="sm"
          className="-ml-3 self-start"
          onClick={() => {
            dispute.reset();
            setReason(finding.dispute_reason ?? '');
            setMissing(false);
            setAsking(true);
          }}
        >
          {status === 'open' ? 'Change your reason' : 'This is wrong'}
          <span className="sr-only">: {name}</span>
        </Button>
      )}
      <Dialog
        open={asking}
        onClose={() => {
          setAsking(false);
        }}
        title="What is wrong with this feedback?"
        description={`About ${name.toLowerCase()}. An admin reads your reason, but cannot see your answers.`}
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => {
                setAsking(false);
              }}
            >
              Cancel
            </Button>
            <Button loading={dispute.isPending} onClick={send}>
              Send
            </Button>
          </>
        }
      >
        <Textarea
          label="Your reason"
          rows={4}
          maxLength={MAX_REASON}
          value={reason}
          error={missing ? 'Say what is wrong.' : undefined}
          onChange={(event) => {
            setReason(event.target.value);
          }}
        />
        {dispute.isError && (
          <p role="alert" className="flex items-start gap-2 font-semibold text-bad">
            <Icon name="alert" className="mt-0.5 shrink-0" />
            {messageFor(dispute.error)}
          </p>
        )}
      </Dialog>
    </>
  );
}
