/**
 * History (/history): the learner's practice sessions, newest first. Sessions still open can be
 * continued, finished ones reviewed, and any session can be deleted. The page that prepares a
 * review links here with ?finished=<id>, and that session is marked in the list.
 */
import { useState } from 'react';
import { useSearchParams } from 'react-router';
import { Badge } from '../components/ui/Badge.tsx';
import { Button } from '../components/ui/Button.tsx';
import { Dialog } from '../components/ui/Dialog.tsx';
import { EmptyState } from '../components/ui/EmptyState.tsx';
import { ErrorState } from '../components/ui/ErrorState.tsx';
import { Select } from '../components/ui/FormField.tsx';
import { Icon } from '../components/ui/Icon.tsx';
import { ButtonLink, TextLink } from '../components/ui/Link.tsx';
import { PageHeader } from '../components/ui/PageHeader.tsx';
import { Pagination } from '../components/ui/Pagination.tsx';
import { Skeleton } from '../components/ui/Skeleton.tsx';
import { LIST } from '../components/ui/styles.ts';
import { type SessionOut, useDeleteSession, useSessions } from '../features/practice/api.ts';
import { againPath, MODE_LABELS, STATUS_LABELS } from '../features/practice/labels.ts';
import { browserDrafts } from '../features/practice/recorder/drafts.ts';
import { deviceOutbox } from '../features/practice/recorder/outbox.ts';
import { PendingNotice } from '../features/recordings/PendingNotice.tsx';
import { SessionRecordings } from '../features/recordings/SessionRecordings.tsx';
import { recordingUploads } from '../features/recordings/uploads.ts';
import { STAGE_LABELS } from '../features/simulator/labels.ts';
import { messageFor } from '../lib/api/errors.ts';
import { cx } from '../lib/cx.ts';
import { formatMinutes, formatWhen } from '../lib/format.ts';
import { useLastPage } from '../lib/useLastPage.ts';
import { toast } from '../stores/toasts.ts';

type StatusFilter = 'active' | 'finished';
const PAGE_SIZE = 20;

function readStatus(value: string | null): StatusFilter | null {
  return value === 'active' || value === 'finished' ? value : null;
}

function plural(count: number, word: string): string {
  return `${String(count)} ${word}${count === 1 ? '' : 's'}`;
}

/** What happened in the session, in one line. */
function outcome(session: SessionOut): string | null {
  const summary = session.result_summary;
  if (summary === null) return null;
  const parts: string[] = [];
  const { interview } = summary;
  if (interview) {
    const stage = STAGE_LABELS[interview.stage]?.name ?? interview.stage;
    if (interview.stage === 'done') parts.push('Interview finished');
    else if (interview.steps === 0) parts.push('Interview not started');
    else parts.push(`Ended during the ${stage.toLowerCase()} stage`);
  }
  const last = summary.last_submit;
  if (last !== null) {
    parts.push(
      last.passed === last.total
        ? `Solved: passed all ${plural(last.total, 'test')}`
        : `Last submission passed ${String(last.passed)} of ${plural(last.total, 'test')}`,
    );
  } else if (session.mode !== 'explain_only') {
    parts.push('Not submitted');
  }
  if (summary.runs > 0) parts.push(plural(summary.runs, 'run'));
  if (summary.hints_revealed > 0) parts.push(plural(summary.hints_revealed, 'hint') + ' opened');
  return parts.length === 0 ? null : `${parts.join('. ')}.`;
}

function SessionRow({
  session,
  justFinished,
  onDelete,
}: {
  readonly session: SessionOut;
  readonly justFinished: boolean;
  readonly onDelete: (session: SessionOut) => void;
}) {
  const active = session.status === 'active';
  const result = outcome(session);
  const started = session.started_at ?? session.created_at;
  return (
    <li
      className={cx(
        'grid gap-3 px-4 py-4 first:rounded-t-panel last:rounded-b-panel sm:px-5 md:grid-cols-[minmax(0,1fr)_auto] md:items-center md:gap-6',
        justFinished && 'bg-pen-soft',
      )}
    >
      <div className="flex min-w-0 flex-col gap-0.5">
        <h2 className="text-base">{session.problem_title}</h2>
        <p className="text-sm text-graphite">
          {MODE_LABELS[session.mode].name}. Started {formatWhen(started)}
          {session.duration_ms !== null && <>. Took {formatMinutes(session.duration_ms)}</>}.
        </p>
        {result !== null && <p className="text-sm">{result}</p>}
        {justFinished && <p className="font-semibold">You just finished this session.</p>}
      </div>
      <div className="flex flex-wrap items-center gap-3 md:justify-end">
        <Badge tone={active ? 'mark' : session.result_summary?.solved ? 'success' : 'neutral'}>
          {active ? STATUS_LABELS.active : (STATUS_LABELS[session.status] ?? session.status)}
        </Badge>
        {active ? (
          <ButtonLink to={`/practice/session/${session.id}`} size="sm">
            Continue
          </ButtonLink>
        ) : (
          <>
            <ButtonLink to={`/review/${session.id}`} size="sm" variant="secondary">
              Review <span className="sr-only">the session on {session.problem_title}</span>
            </ButtonLink>
            <TextLink to={againPath(session)} className="text-sm font-semibold">
              Practise again
            </TextLink>
          </>
        )}
        <Button
          variant="ghost"
          size="sm"
          onClick={() => {
            onDelete(session);
          }}
        >
          Delete <span className="sr-only">the session on {session.problem_title}</span>
        </Button>
      </div>
      {!active && (
        <SessionRecordings
          sessionId={session.id}
          count={session.recording_count}
          title={session.problem_title}
        />
      )}
    </li>
  );
}

export function HistoryPage() {
  const [params, setParams] = useSearchParams();
  const status = readStatus(params.get('status'));
  const pageNumber = Math.max(1, Number.parseInt(params.get('page') ?? '1', 10) || 1);
  const finished = params.get('finished');
  const sessions = useSessions({
    page: pageNumber,
    ...(status === null ? {} : { status }),
  });
  const remove = useDeleteSession();
  const [deleting, setDeleting] = useState<SessionOut | null>(null);

  function update(changes: Record<string, string | null>, replace = false) {
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        for (const [key, value] of Object.entries(changes)) {
          if (value === null || value === '' || (key === 'page' && value === '1')) next.delete(key);
          else next.set(key, value);
        }
        if (!('page' in changes)) next.delete('page');
        return next;
      },
      { replace },
    );
  }
  useLastPage(sessions.data, (page) => {
    update({ page: String(page) }, true);
  });

  function confirmDelete() {
    if (deleting === null) return;
    const target = deleting;
    remove.mutate(target.id, {
      onSuccess: () => {
        setDeleting(null);
        // Anything this device still kept for the session goes too.
        browserDrafts.clear(target.id);
        deviceOutbox()
          .then((outbox) => outbox.clear(target.id))
          .catch(() => undefined);
        recordingUploads.forgetSession(target.id).catch(() => undefined);
        if (finished === target.id) update({ finished: null });
        toast.success(`Deleted the session on ${target.problem_title}.`);
      },
    });
  }

  const data = sessions.data;
  const finishedSession = data?.items.find((item) => item.id === finished);

  return (
    <div className="flex flex-col gap-8">
      <PageHeader title="History" art="sessions">
        <p>Your practice sessions, newest first.</p>
      </PageHeader>

      {finished !== null && (
        <p
          role="status"
          className="flex items-start gap-2 rounded-panel border border-ok bg-ok-soft p-4"
        >
          <Icon name="check" className="mt-0.5 shrink-0 text-ok" />
          <span>
            Session saved.
            {finishedSession && ` It is marked in the list below.`}
          </span>
        </p>
      )}

      <PendingNotice />

      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="w-full sm:w-64">
          <Select
            label="Show"
            required={false}
            options={[
              { value: '', label: 'All sessions' },
              { value: 'active', label: 'In progress' },
              { value: 'finished', label: 'Finished' },
            ]}
            value={status ?? ''}
            onChange={(event) => {
              update({ status: event.target.value });
            }}
          />
        </div>
        <p role="status" className="text-sm text-graphite">
          {data === undefined ? '' : data.total === 0 ? '' : plural(data.total, 'session')}
        </p>
      </div>

      {sessions.isPending ? (
        <Skeleton label="Loading your sessions" lines={6} />
      ) : sessions.isError ? (
        <ErrorState
          title="Your sessions could not be loaded"
          error={sessions.error}
          onRetry={() => {
            void sessions.refetch();
          }}
        />
      ) : data === undefined || data.items.length === 0 ? (
        status === null ? (
          <EmptyState
            title="No sessions yet"
            action={<ButtonLink to="/practice">Choose a problem</ButtonLink>}
          >
            Practice sessions you start appear here, with their code, notes and test results.
          </EmptyState>
        ) : (
          <EmptyState
            title={status === 'active' ? 'No sessions in progress' : 'No finished sessions'}
            action={
              <Button
                variant="secondary"
                onClick={() => {
                  update({ status: null });
                }}
              >
                Show all sessions
              </Button>
            }
          />
        )
      ) : (
        <>
          <ul className={LIST}>
            {data.items.map((session) => (
              <SessionRow
                key={session.id}
                session={session}
                justFinished={session.id === finished}
                onDelete={(target) => {
                  remove.reset();
                  setDeleting(target);
                }}
              />
            ))}
          </ul>
          <Pagination
            page={data.page}
            pageSize={PAGE_SIZE}
            total={data.total}
            label="Pages of sessions"
            onPageChange={(page) => {
              update({ page: String(page) });
            }}
          />
        </>
      )}

      <Dialog
        open={deleting !== null}
        onClose={() => {
          setDeleting(null);
        }}
        title="Delete this session?"
        {...(deleting === null
          ? {}
          : {
              description: `This deletes your session on ${deleting.problem_title}: its code, notes, test results and recordings. It cannot be undone.`,
            })}
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => {
                setDeleting(null);
              }}
            >
              Keep it
            </Button>
            <Button variant="danger" loading={remove.isPending} onClick={confirmDelete}>
              Delete session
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
