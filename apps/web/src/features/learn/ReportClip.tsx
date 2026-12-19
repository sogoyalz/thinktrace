/** "Report a problem with this audio": what is wrong with a clip, in one short form. */
import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { Textarea } from '../../components/ui/FormField.tsx';
import { RadioGroup } from '../../components/ui/RadioGroup.tsx';
import { api, call } from '../../lib/api/client.ts';
import { messageFor } from '../../lib/api/errors.ts';
import type { components } from '../../lib/api/schema.ts';
import { toast } from '../../stores/toasts.ts';
import { useSession } from '../auth/session.ts';

type Reason = components['schemas']['ClipReportIn']['reason'];

const REASONS = [
  { value: 'wrong_word', label: 'Wrong or missing words' },
  { value: 'quality', label: 'Hard to hear, or it sounds wrong' },
  { value: 'other', label: 'Something else' },
] as const;

export function ReportClip({ clipId }: { readonly clipId: string }) {
  const { user } = useSession();
  // The clip the dialog was opened for: a lesson may move on while it is open.
  const [target, setTarget] = useState<string | null>(null);
  const [reason, setReason] = useState<Reason | null>(null);
  const [note, setNote] = useState('');
  const [missing, setMissing] = useState(false);
  const report = useMutation({
    mutationFn: (body: { clip: string; reason: Reason; note: string }) =>
      call(
        api.POST('/api/v1/audio/{asset_id}/report', {
          params: { path: { asset_id: body.clip } },
          body: { reason: body.reason, note: body.note.trim() || null },
        }),
      ),
  });
  if (user === null) return null;
  const close = () => {
    setTarget(null);
  };
  return (
    <>
      <Button
        variant="ghost"
        size="sm"
        className="self-start"
        onClick={() => {
          setReason(null);
          setNote('');
          setMissing(false);
          report.reset();
          setTarget(clipId);
        }}
      >
        Report a problem with this audio
      </Button>
      <Dialog
        open={target !== null}
        onClose={close}
        title="What is wrong with this audio?"
        footer={
          <>
            <Button variant="secondary" onClick={close}>
              Cancel
            </Button>
            <Button
              loading={report.isPending}
              onClick={() => {
                if (target === null) return;
                if (reason === null) {
                  setMissing(true);
                  return;
                }
                report.mutate(
                  { clip: target, reason, note },
                  {
                    onSuccess: () => {
                      toast.success('Report sent. Thank you.');
                      close();
                    },
                  },
                );
              }}
            >
              Send report
            </Button>
          </>
        }
      >
        <div className="flex flex-col gap-4">
          <RadioGroup
            legend="The problem"
            options={REASONS}
            value={reason}
            onChange={(value) => {
              setReason(value);
              setMissing(false);
            }}
            error={missing ? 'Choose what is wrong.' : undefined}
          />
          <Textarea
            label="Details"
            optional
            rows={3}
            maxLength={500}
            value={note}
            onChange={(event) => {
              setNote(event.target.value);
            }}
          />
          {report.isError && (
            <p role="alert" className="text-bad">
              Your report was not sent. {messageFor(report.error)}
            </p>
          )}
        </div>
      </Dialog>
    </>
  );
}
