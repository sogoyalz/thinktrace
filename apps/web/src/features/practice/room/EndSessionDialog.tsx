/**
 * Asks before ending a session. Ending sends what is left and closes the session; while there
 * is no connection it waits, and says so, and the learner can go back to work instead.
 */
import { Button } from '../../../components/ui/Button.tsx';
import { Dialog } from '../../../components/ui/Dialog.tsx';
import { Icon } from '../../../components/ui/Icon.tsx';

interface EndSessionDialogProps {
  readonly open: boolean;
  readonly onClose: () => void;
  readonly onConfirm: () => void;
  readonly ending: boolean;
  /** Ending is waiting for the connection to come back. */
  readonly waiting: boolean;
  readonly error: string | null;
  /** A solution can be submitted in this mode, but none has been. */
  readonly notSubmitted: boolean;
}

export function EndSessionDialog({
  open,
  onClose,
  onConfirm,
  ending,
  waiting,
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
        {ending && waiting && (
          <p className="flex items-start gap-2">
            <Icon name="alert" className="mt-0.5 shrink-0 text-warn" />
            Not connected. Your work is kept on this device. The session ends as soon as it has been
            sent, or you can keep working and end it later.
          </p>
        )}
      </div>
      {error !== null && (
        <p role="alert" className="flex items-start gap-2 font-semibold text-bad">
          <Icon name="alert" className="mt-0.5 shrink-0" />
          {error}
        </p>
      )}
    </Dialog>
  );
}
