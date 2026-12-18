/**
 * Whether the session's work has reached the server. "Saving" and "Saved" change all the time,
 * so screen readers are told only when something needs attention: the work is waiting on this
 * device, or the server refused it.
 */
import { Button } from '../../../components/ui/Button.tsx';
import { Icon, Spinner } from '../../../components/ui/Icon.tsx';
import type { UploadState } from '../recorder/uploader.ts';

interface SaveStatusProps {
  readonly upload: UploadState;
  readonly onRetry: () => void;
}

function announcement(upload: UploadState): string {
  if (upload.kind === 'waiting') {
    return 'Not connected. Your work is kept on this device and will be sent when the connection is back.';
  }
  if (upload.kind === 'stopped') return `Your work could not be saved. ${upload.error.message}`;
  return '';
}

export function SaveStatus({ upload, onRetry }: SaveStatusProps) {
  return (
    <div className="flex items-center gap-2 text-sm">
      {upload.kind === 'saved' && (
        <span className="flex items-center gap-1.5 text-graphite">
          <Icon name="check" className="text-ok" />
          Saved
        </span>
      )}
      {upload.kind === 'saving' && (
        <span className="flex items-center gap-1.5 text-graphite">
          <Spinner size={16} />
          Saving…
        </span>
      )}
      {upload.kind === 'waiting' && (
        <span className="flex items-center gap-1.5 font-semibold text-ink">
          <Icon name="alert" className="text-warn" />
          Kept on this device
        </span>
      )}
      {upload.kind === 'stopped' && (
        <>
          <span className="flex items-center gap-1.5 font-semibold text-bad">
            <Icon name="alert" />
            Not saved
          </span>
          <Button size="sm" variant="secondary" onClick={onRetry}>
            Try saving again
          </Button>
        </>
      )}
      <span role="status" className="sr-only">
        {announcement(upload)}
      </span>
    </div>
  );
}
