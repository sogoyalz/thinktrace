/**
 * Says when recordings are still on this device: the connection is down, or the server refused
 * one (no space left, for example). Says nothing while all is well.
 */
import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { recordingUploads, useRecordingUploads } from './uploads.ts';

function count(number: number): string {
  return number === 1 ? 'One recording is' : `${String(number)} recordings are`;
}

interface PendingNoticeProps {
  /** Only this session's recordings. */
  readonly sessionId?: string;
  /** Only this recording. */
  readonly recordingId?: string;
}

export function PendingNotice({ sessionId, recordingId }: PendingNoticeProps) {
  const { pending, waiting } = useRecordingUploads();
  const [sure, setSure] = useState(false);
  const mine = pending.filter(
    (item) =>
      (sessionId === undefined || item.session_id === sessionId) &&
      (recordingId === undefined || item.id === recordingId),
  );
  const refused = mine.filter((item) => item.refused !== null);
  const reason = refused[0]?.refused;
  const stuck = waiting && mine.length > 0;
  return (
    <div role="status" className="empty:hidden">
      {reason != null ? (
        <div className="flex flex-col items-start gap-3 rounded-control border border-warn bg-warn-soft p-3 text-sm">
          <p className="flex items-start gap-2">
            <Icon name="alert" className="mt-0.5 shrink-0" />
            <span>
              {count(refused.length)} only on this device, because ThinkTrace could not take it.{' '}
              {reason}
            </span>
          </p>
          <div className="flex flex-wrap gap-3">
            <Button
              size="sm"
              variant="secondary"
              onClick={() => {
                recordingUploads.retry();
              }}
            >
              Try again
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                if (!sure) {
                  setSure(true);
                  return;
                }
                setSure(false);
                for (const item of refused) void recordingUploads.discard(item.id);
              }}
            >
              {sure ? 'Yes, delete it from this device' : 'Delete it from this device'}
            </Button>
          </div>
        </div>
      ) : (
        stuck && (
          <p className="flex items-start gap-2 rounded-control border border-warn bg-warn-soft p-3 text-sm">
            <Icon name="alert" className="mt-0.5 shrink-0" />
            <span>
              Not connected. {count(mine.length)} kept on this device and will be sent when the
              connection is back.
            </span>
          </p>
        )
      )}
    </div>
  );
}
