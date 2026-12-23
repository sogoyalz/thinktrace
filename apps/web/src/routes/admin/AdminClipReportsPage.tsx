/** Clip reports (/admin/clip-reports): what learners said is wrong with a clip, clip by clip. */
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { Pagination } from '../../components/ui/Pagination.tsx';
import {
  PAGE_SIZE,
  type ReportedClip,
  useAnswerReports,
  useClipReports,
} from '../../features/admin/api.ts';
import { count, REPORT_REASON } from '../../features/admin/labels.ts';
import { Loaded } from '../../features/admin/Loaded.tsx';
import { PageHeading } from '../../features/admin/PageHeading.tsx';
import { useFilters } from '../../features/admin/useFilters.ts';
import { HearClip } from '../../features/questions/HearClip.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { formatWhen } from '../../lib/format.ts';
import { useLastPage } from '../../lib/useLastPage.ts';
import { toast } from '../../stores/toasts.ts';

const STATUSES = ['open', 'resolved', 'dismissed'] as const;

function ReportCard({ clip }: { readonly clip: ReportedClip }) {
  const answer = useAnswerReports();

  function close(status: 'resolved' | 'dismissed') {
    answer.mutate(
      { id: clip.asset_id, status },
      {
        onSuccess: (done) => {
          toast.success(
            `${status === 'resolved' ? 'Resolved' : 'Dismissed'} ${count(done.answered, 'report')}.`,
          );
        },
      },
    );
  }

  return (
    <li>
      <Card as="article" title={clip.asset_id} aside={clip.group_title}>
        <p className="max-w-prose text-lg">
          {clip.display_text ?? 'This clip is not in the active content release.'}
        </p>
        {clip.display_text !== null && (
          <HearClip clipId={clip.asset_id} label="Play" name={clip.asset_id} reportable={false} />
        )}
        <ul className="flex flex-col gap-1.5">
          {clip.reports.map((report, at) => (
            <li key={`${report.created_at}-${String(at)}`}>
              <span className="font-semibold">{REPORT_REASON[report.reason]}</span>
              {report.note !== null && `: ${report.note}`}{' '}
              <span className="text-sm text-graphite">{formatWhen(report.created_at)}</span>
            </li>
          ))}
        </ul>
        {answer.isError && (
          <p role="alert" className="text-bad">
            Not saved. {messageFor(answer.error)}
          </p>
        )}
        <div className="flex flex-wrap items-center gap-3">
          {clip.status === 'open' && (
            <>
              <Button
                disabled={answer.isPending}
                onClick={() => {
                  close('resolved');
                }}
              >
                Resolve <span className="sr-only">the reports about {clip.asset_id}</span>
              </Button>
              <Button
                variant="secondary"
                disabled={answer.isPending}
                onClick={() => {
                  close('dismissed');
                }}
              >
                Dismiss <span className="sr-only">the reports about {clip.asset_id}</span>
              </Button>
            </>
          )}
          <TextLink to={`/admin/clips?q=${encodeURIComponent(clip.asset_id)}`}>
            Review <span className="sr-only">{clip.asset_id}</span>
          </TextLink>
        </div>
      </Card>
    </li>
  );
}

export function AdminClipReportsPage() {
  const filters = useFilters();
  const status = filters.choice('status', STATUSES) ?? 'open';
  const reports = useClipReports(status, filters.page);
  useLastPage(reports.data, filters.replacePage);
  return (
    <>
      <PageHeading title="Clip reports">
        Problems that learners reported with audio clips. Resolve them once the clip is dealt with,
        or dismiss them if nothing is wrong.
      </PageHeading>
      <div className="w-full sm:w-64">
        <Select
          label="Show"
          required={false}
          options={[
            { value: 'open', label: 'Open' },
            { value: 'resolved', label: 'Resolved' },
            { value: 'dismissed', label: 'Dismissed' },
          ]}
          value={status}
          onChange={(event) => {
            filters.set({ status: event.target.value });
          }}
        />
      </div>
      <Loaded query={reports} what="the reports">
        {(page) =>
          page.items.length === 0 ? (
            <EmptyState title={status === 'open' ? 'No open reports' : `No ${status} reports`} />
          ) : (
            <>
              <ul className="flex flex-col gap-4">
                {page.items.map((clip) => (
                  <ReportCard key={clip.asset_id} clip={clip} />
                ))}
              </ul>
              <Pagination
                page={page.page}
                pageSize={PAGE_SIZE}
                total={page.total}
                label="Pages of reported clips"
                onPageChange={filters.setPage}
              />
            </>
          )
        }
      </Loaded>
    </>
  );
}
