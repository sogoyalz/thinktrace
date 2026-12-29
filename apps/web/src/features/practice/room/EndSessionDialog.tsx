/**
 * Asks before ending a session. Ending sends what is left and closes the session; while there
 * is no connection it waits, and says so, and the learner can go back to work instead.
 */
import { Button } from '../../../components/ui/Button.tsx';
import { Dialog } from '../../../components/ui/Dialog.tsx';
import { Icon } from '../../../components/ui/Icon.tsx';
import { SignInToSave } from './SaveStatus.tsx';
import type { UploadState } from '../recorder/uploader.ts';
import { leaveOutMeaning, signedOut, waitingReason } from './saveMessages.ts';

interface EndSessionDialogProps {
  readonly open: boolean;
  readonly onClose: () => void;
  readonly onConfirm: () => void;
  readonly ending: boolean;
  readonly upload: UploadState;
  /** End without the work that the server refuses. */
  readonly onLeaveOut: () => void;
  readonly onRetry: () => void;
  readonly error: string | null;
  /** A solution can be submitted in this mode, but none has been. */
  readonly notSubmitted: boolean;
}

export function EndSessionDialog({
  open,
  onClose,
  onConfirm,
  ending,
  upload,
  onLeaveOut,
  onRetry,
  error,
  notSubmitted,
}: EndSessionDialogProps) {
  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="End this session?"
      description="Your code, notes, runs and any recordings are saved to your history. You cannot change them after the session ends."
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Keep working
          </Button>
          <Button onClick={onConfirm} loading={ending}>
            End session
          </Button>
        </>
      }
    >
      {notSubmitted && (
        <p>You have not submitted a solution. You can still end the session without one.</p>
      )}
      <div role="status">
        {ending && upload.kind === 'waiting' && (
          <p className="flex items-start gap-2">
            <Icon name="alert" className="mt-0.5 shrink-0 text-warn" />
            {waitingReason(upload.error)} Your work is kept on this device. The session ends as soon
            as it has been sent, or you can keep working and end it later.
          </p>
        )}
      </div>
      {error !== null && (
        <p role="alert" className="flex items-start gap-2 font-semibold text-bad">
          <Icon name="alert" className="mt-0.5 shrink-0" />
          {error}
        </p>
      )}
      {error !== null && signedOut(upload) && (
        <p>
          <SignInToSave onRetry={onRetry} />
        </p>
      )}
      {error !== null && upload.kind === 'stopped' && upload.remedy !== null && (
        <div className="flex flex-col items-start gap-2">
          <p>{leaveOutMeaning(upload)}</p>
          <Button variant="secondary" onClick={onLeaveOut}>
            End without it
          </Button>
        </div>
      )}
    </Dialog>
  );
}
