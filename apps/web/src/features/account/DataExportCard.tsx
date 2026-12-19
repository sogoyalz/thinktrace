import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { Checkbox } from '../../components/ui/Checkbox.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { buttonClasses } from '../../components/ui/styles.ts';
import { messageFor } from '../../lib/api/errors.ts';
import { formatMegabytes, formatWhen } from '../../lib/format.ts';
import { exportUrl, isBeingMade, useExports, useStartExport } from './api.ts';

export function DataExportCard() {
  const exports = useExports();
  const start = useStartExport();
  const [includeAudio, setIncludeAudio] = useState(true);
  const latest = exports.data?.[0];
  const making = isBeingMade(latest) || start.isPending;
  return (
    <Card title="A copy of your data">
      <p>
        Download everything ThinkTrace keeps about you: your account, code, answers, recordings,
        their text, feedback and progress. It is one ZIP file that any computer can open.
      </p>
      {exports.isPending ? (
        <Skeleton label="Loading your copies" lines={1} />
      ) : exports.isError ? (
        <ErrorState
          headingLevel={3}
          title="Your copies did not load"
          error={exports.error}
          onRetry={() => void exports.refetch()}
        />
      ) : (
        <>
          <div role="status">
            {making ? (
              <p>
                Making your copy. It can take a few minutes, and you can leave this page: it will be
                here when you come back.
              </p>
            ) : latest?.status === 'ready' && latest.expires_at !== null ? (
              <p>
                Your copy from {formatWhen(latest.created_at)} is ready (
                {formatMegabytes(latest.bytes ?? 0)}, {latest.include_audio ? 'with' : 'without'}{' '}
                recordings). It is deleted on {formatWhen(latest.expires_at)}.
              </p>
            ) : latest?.status === 'failed' ? (
              <p className="font-semibold text-bad">
                Your copy could not be made. Try again, and tell us if it keeps happening.
              </p>
            ) : null}
            {start.isError && <p className="font-semibold text-bad">{messageFor(start.error)}</p>}
          </div>
          {!making && latest?.status === 'ready' && (
            <a href={exportUrl(latest.id)} className={buttonClasses('primary', 'md', 'self-start')}>
              Download your copy
            </a>
          )}
          <Checkbox
            label="Include the sound of my recordings"
            hint="The file is larger and takes longer to make."
            checked={includeAudio}
            onChange={(event) => {
              setIncludeAudio(event.target.checked);
            }}
          />
          <Button
            variant="secondary"
            className="self-start"
            loading={making}
            onClick={() => {
              start.mutate(includeAudio);
            }}
          >
            {latest?.status === 'ready' ? 'Make a new copy' : 'Make a copy'}
          </Button>
        </>
      )}
      <p className="text-sm text-graphite">
        Answers to chapter exercises, and answers you have not saved, are only in your browser, so
        they are not in the copy.{' '}
        <TextLink to="/privacy">Read what ThinkTrace keeps and why</TextLink>
      </p>
    </Card>
  );
}
