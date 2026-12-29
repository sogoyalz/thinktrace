/**
 * Whether the session's work has reached the server. "Saving" and "Saved" change all the time,
 * so screen readers are told only when something needs attention: the work is waiting on this
 * device, or the server refused it.
 */
import { useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Button } from '../../../components/ui/Button.tsx';
import { Icon, Spinner } from '../../../components/ui/Icon.tsx';
import { noticeSignedOut } from '../../auth/session.ts';
import type { UploadState } from '../recorder/uploader.ts';
import { refusedName, signedOut, stoppedReason, UNSTORED, waitingReason } from './saveMessages.ts';

export function SignInToSave({
  size = 'md',
  onRetry,
}: {
  readonly size?: 'sm' | 'md';
  /** For somebody who has signed in again in another tab. */
  readonly onRetry: () => void;
}) {
  const client = useQueryClient();
  const [asking, setAsking] = useState(false);
  async function signIn() {
    setAsking(true);
    // The page behind this one then leads to sign in, and back here.
    if (!(await noticeSignedOut(client))) onRetry();
    setAsking(false);
  }
  return (
    <Button
      size={size}
      loading={asking}
      onClick={() => {
        void signIn();
      }}
    >
      Sign in to save it
    </Button>
  );
}

interface SaveStatusProps {
  readonly upload: UploadState;
  readonly onRetry: () => void;
  /** Go on without the one thing that could not be saved. */
  readonly onLeaveOut: () => void;
}

function announcement(upload: UploadState): string {
  if (upload.kind === 'unstored') return UNSTORED;
  if (upload.kind === 'waiting') {
    return `${waitingReason(upload.error)} Your work is kept on this device and will be sent as soon as that works again.`;
  }
  if (upload.kind === 'stopped') return stoppedReason(upload);
  return '';
}

export function SaveStatus({ upload, onRetry, onLeaveOut }: SaveStatusProps) {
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
      {upload.kind === 'unstored' && (
        <span className="flex items-center gap-1.5 font-semibold text-bad">
          <Icon name="alert" />
          Newest edits not saved
        </span>
      )}
      {upload.kind === 'stopped' && (
        <>
          <span className="flex items-center gap-1.5 font-semibold text-bad">
            <Icon name="alert" />
            Not saved
          </span>
          {signedOut(upload) ? (
            <SignInToSave size="sm" onRetry={onRetry} />
          ) : (
            <Button size="sm" variant="secondary" onClick={onRetry}>
              Try saving again
            </Button>
          )}
          {upload.remedy === 'event' && (
            <Button size="sm" variant="ghost" onClick={onLeaveOut}>
              Leave out {refusedName(upload.refused)}
            </Button>
          )}
        </>
      )}
      <span role="status" className="sr-only">
        {announcement(upload)}
      </span>
    </div>
  );
}
