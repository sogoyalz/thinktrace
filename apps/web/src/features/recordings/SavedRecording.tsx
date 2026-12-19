/** One recording the server has: play it, or delete it. */
import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { spokenDuration } from '../../lib/format.ts';
import { toast } from '../../stores/toasts.ts';
import { type Recording, recordingUrl, useDeleteRecording, useRecording } from './api.ts';
import { Playback } from './Playback.tsx';

function StatusText({ recording }: { readonly recording: Recording }) {
  if (recording.status === 'uploading') {
    return <p className="text-graphite">Not all of this recording has arrived yet.</p>;
  }
  if (recording.status === 'processing') {
    return <p className="text-graphite">Getting this recording ready to play…</p>;
  }
  return (
    <p className="flex items-start gap-2">
      <Icon name="alert" className="mt-0.5 shrink-0 text-warn" />
      {recording.failure === 'not_playable'
        ? 'This recording holds no sound that can be played.'
        : 'This recording could not be prepared for playing. It is still kept.'}
    </p>
  );
}

interface SavedRecordingProps {
  readonly recording: Recording;
  /** "Recording 2", "Your spoken answer". */
  readonly label: string;
}

export function SavedRecording({ recording: listed, label }: SavedRecordingProps) {
  const latest = useRecording(listed).data;
  const recording = listed.status === 'processing' ? latest : listed;
  const remove = useDeleteRecording();
  const [asking, setAsking] = useState(false);
  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <p className="font-semibold">
          {label}
          {recording.duration_ms !== null && (
            <span className="font-normal text-graphite">
              {' '}
              ({spokenDuration(recording.duration_ms)})
            </span>
          )}
        </p>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => {
            remove.reset();
            setAsking(true);
          }}
        >
          Delete <span className="sr-only">{label}</span>
        </Button>
      </div>
      {recording.status === 'final' ? (
        <Playback src={recordingUrl(recording.id)} label={label} />
      ) : (
        <StatusText recording={recording} />
      )}
      <Dialog
        open={asking}
        onClose={() => {
          setAsking(false);
        }}
        title="Delete this recording?"
        description="Only the recording is deleted. It cannot be undone."
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => {
                setAsking(false);
              }}
            >
              Keep it
            </Button>
            <Button
              variant="danger"
              loading={remove.isPending}
              onClick={() => {
                remove.mutate(recording.id, {
                  onSuccess: () => {
                    setAsking(false);
                    toast.success('Deleted the recording.');
                  },
                });
              }}
            >
              Delete recording
            </Button>
          </>
        }
      >
        {remove.isError && (
          <p role="alert" className="flex items-start gap-2 font-semibold text-bad">
            <Icon name="alert" className="mt-0.5 shrink-0" />
            {messageFor(remove.error)}
          </p>
        )}
      </Dialog>
    </div>
  );
}
