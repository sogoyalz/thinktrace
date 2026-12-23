/** Jobs (/admin/jobs): background work, what failed and why, with retry and cancel. */
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { Pagination } from '../../components/ui/Pagination.tsx';
import { type Job, PAGE_SIZE, useChangeJob, useJobs } from '../../features/admin/api.ts';
import { count, JOB_STATUS, jobName } from '../../features/admin/labels.ts';
import { Loaded } from '../../features/admin/Loaded.tsx';
import { PageHeading } from '../../features/admin/PageHeading.tsx';
import { useFilters } from '../../features/admin/useFilters.ts';
import { messageFor } from '../../lib/api/errors.ts';
import { formatWhen } from '../../lib/format.ts';
import { useLastPage } from '../../lib/useLastPage.ts';
import { toast } from '../../stores/toasts.ts';

const STATUSES = ['queued', 'running', 'failed', 'cancelled', 'done'] as const;

function JobRow({ job }: { readonly job: Job }) {
  const change = useChangeJob();
  const status = JOB_STATUS[job.status];
  const name = jobName(job.kind);

  function act(action: 'retry' | 'cancel') {
    change.mutate(
      { id: job.id, action },
      {
        onSuccess: () => {
          toast.success(action === 'retry' ? 'Queued again.' : 'Cancelled.');
        },
        onError: (error) => {
          toast.error(messageFor(error));
        },
      },
    );
  }

  return (
    <li className="flex flex-wrap items-start justify-between gap-3 rounded-panel border border-rule bg-surface p-4">
      <div className="flex min-w-0 flex-col gap-1">
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="text-lg">{name}</h2>
          <Badge tone={status.tone}>{status.text}</Badge>
        </div>
        <p className="text-sm text-graphite">
          Try {job.attempts} of {job.max_attempts}. Changed {formatWhen(job.updated_at)}.
        </p>
        {job.error_code !== null && (
          <p className="max-w-prose">
            <code className="rounded-control bg-sunken px-1.5 py-0.5">{job.error_code}</code>{' '}
            {job.error_detail}
          </p>
        )}
      </div>
      {(job.can_retry || job.can_cancel) && (
        <Button
          variant="secondary"
          size="sm"
          loading={change.isPending}
          onClick={() => {
            act(job.can_retry ? 'retry' : 'cancel');
          }}
        >
          {job.can_retry ? 'Try again' : 'Cancel'}{' '}
          <span className="sr-only">
            : {name}, {formatWhen(job.updated_at)}
          </span>
        </Button>
      )}
    </li>
  );
}

export function AdminJobsPage() {
  const filters = useFilters();
  const status = filters.choice('status', STATUSES);
  const jobs = useJobs(status, filters.page);
  useLastPage(jobs.data, filters.replacePage);
  return (
    <>
      <PageHeading title="Jobs">
        Work the server does in the background: preparing recordings, writing feedback and deleting
        files. Finished jobs are kept for a week.
      </PageHeading>
      <div className="flex flex-wrap items-end gap-4">
        <div className="w-full sm:w-64">
          <Select
            label="Show"
            required={false}
            options={[
              { value: '', label: 'All jobs' },
              ...STATUSES.map((value) => ({ value, label: JOB_STATUS[value].text })),
            ]}
            value={status ?? ''}
            onChange={(event) => {
              filters.set({ status: event.target.value });
            }}
          />
        </div>
        <Button
          variant="secondary"
          loading={jobs.isFetching}
          onClick={() => {
            void jobs.refetch();
          }}
        >
          Refresh
        </Button>
      </div>
      <Loaded query={jobs} what="the jobs">
        {(page) => (
          <>
            <p role="status">
              {count(page.counts.queued)} waiting, {count(page.counts.running)} running,{' '}
              {count(page.counts.failed)} failed.
            </p>
            {page.items.length === 0 ? (
              <EmptyState title="No jobs here" />
            ) : (
              <ul className="flex flex-col gap-3">
                {page.items.map((job) => (
                  <JobRow key={job.id} job={job} />
                ))}
              </ul>
            )}
            <Pagination
              page={page.page}
              pageSize={PAGE_SIZE}
              total={page.total}
              label="Pages of jobs"
              onPageChange={filters.setPage}
            />
          </>
        )}
      </Loaded>
    </>
  );
}
