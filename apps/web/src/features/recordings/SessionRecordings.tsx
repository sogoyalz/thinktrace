/** A finished session's recordings, closed until the learner asks for them. */
import { useState } from 'react';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { useSessionRecordings } from './api.ts';
import { SavedRecording } from './SavedRecording.tsx';

function List({ sessionId }: { readonly sessionId: string }) {
  const recordings = useSessionRecordings(sessionId);
  if (recordings.isPending) return <Skeleton label="Loading the recordings" lines={2} />;
  if (recordings.isError) {
    return (
      <ErrorState
        headingLevel={3}
        title="The recordings could not be loaded"
        error={recordings.error}
        onRetry={() => {
          void recordings.refetch();
        }}
      />
    );
  }
  return (
    <ol aria-label="Recordings, in the order you made them" className="flex flex-col gap-4">
      {recordings.data.map((recording, at) => (
        <li key={recording.id}>
          <SavedRecording recording={recording} label={`Recording ${String(at + 1)}`} />
        </li>
      ))}
    </ol>
  );
}

interface SessionRecordingsProps {
  readonly sessionId: string;
  readonly count: number;
  /** For screen readers: which session. */
  readonly title: string;
}

export function SessionRecordings({ sessionId, count, title }: SessionRecordingsProps) {
  const [open, setOpen] = useState(false);
  if (count === 0) return null;
  return (
    <details
      className="sm:col-span-2"
      onToggle={(event) => {
        setOpen(event.currentTarget.open);
      }}
    >
      <summary className="cursor-pointer font-semibold text-pen">
        {count === 1 ? '1 recording' : `${String(count)} recordings`}
        <span className="sr-only"> of your session on {title}</span>
      </summary>
      <div className="mt-3">{open && <List sessionId={sessionId} />}</div>
    </details>
  );
}
