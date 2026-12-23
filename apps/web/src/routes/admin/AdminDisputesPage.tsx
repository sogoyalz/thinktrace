/**
 * Disputes (/admin/disputes): feedback a learner says is wrong. Admins see which part of the
 * feedback it is and the reason given, not the learner's answer or who they are.
 */
import { levelWord } from '../../features/dashboard/labels.ts';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { Pagination } from '../../components/ui/Pagination.tsx';
import {
  type Dispute,
  PAGE_SIZE,
  useAnswerDispute,
  useDisputes,
} from '../../features/admin/api.ts';
import { Loaded } from '../../features/admin/Loaded.tsx';
import { PageHeading } from '../../features/admin/PageHeading.tsx';
import { useFilters } from '../../features/admin/useFilters.ts';
import { messageFor } from '../../lib/api/errors.ts';
import { formatWhen } from '../../lib/format.ts';
import { useLastPage } from '../../lib/useLastPage.ts';
import { toast } from '../../stores/toasts.ts';

const STATUSES = ['open', 'accepted', 'rejected'] as const;

function DisputeCard({ dispute }: { readonly dispute: Dispute }) {
  const answer = useAnswerDispute();

  function send(status: 'accepted' | 'rejected') {
    answer.mutate(
      { id: dispute.finding_id, status },
      {
        onSuccess: () => {
          toast.success(
            status === 'accepted' ? 'Agreed with the learner.' : 'Kept the feedback as it is.',
          );
        },
      },
    );
  }

  const level = dispute.level === null ? 'From earlier rules' : levelWord(dispute.level);
  return (
    <li>
      <Card as="article" title={dispute.criterion} aside={<Badge>{level}</Badge>}>
        <p className="text-sm text-graphite">
          {dispute.problem_title !== null && `${dispute.problem_title}. `}
          {formatWhen(dispute.updated_at)}
        </p>
        <p className="max-w-prose">{dispute.reason ?? 'No reason given.'}</p>
        {answer.isError && (
          <p role="alert" className="text-bad">
            Not saved. {messageFor(answer.error)}
          </p>
        )}
        <div className="flex flex-wrap gap-3">
          {dispute.status !== 'accepted' && (
            <Button
              disabled={answer.isPending}
              onClick={() => {
                send('accepted');
              }}
            >
              Agree <span className="sr-only">that {dispute.criterion} was rated wrongly</span>
            </Button>
          )}
          {dispute.status !== 'rejected' && (
            <Button
              variant="secondary"
              disabled={answer.isPending}
              onClick={() => {
                send('rejected');
              }}
            >
              Keep the feedback <span className="sr-only">on {dispute.criterion}</span>
            </Button>
          )}
        </div>
      </Card>
    </li>
  );
}

export function AdminDisputesPage() {
  const filters = useFilters();
  const status = filters.choice('status', STATUSES) ?? 'open';
  const disputes = useDisputes(status, filters.page);
  useLastPage(disputes.data, filters.replacePage);
  return (
    <>
      <PageHeading title="Disputes">
        Feedback that learners say is wrong. If you agree, it stops counting on their dashboard.
        Their answers are private and are not shown here.
      </PageHeading>
      <div className="w-full sm:w-64">
        <Select
          label="Show"
          required={false}
          options={[
            { value: 'open', label: 'Open' },
            { value: 'accepted', label: 'Agreed' },
            { value: 'rejected', label: 'Feedback kept' },
          ]}
          value={status}
          onChange={(event) => {
            filters.set({ status: event.target.value });
          }}
        />
      </div>
      <Loaded query={disputes} what="the disputes">
        {(page) =>
          page.items.length === 0 ? (
            <EmptyState title={status === 'open' ? 'No open disputes' : 'None here'} />
          ) : (
            <>
              <ul className="flex flex-col gap-4">
                {page.items.map((dispute) => (
                  <DisputeCard key={dispute.finding_id} dispute={dispute} />
                ))}
              </ul>
              <Pagination
                page={page.page}
                pageSize={PAGE_SIZE}
                total={page.total}
                label="Pages of disputes"
                onPageChange={filters.setPage}
              />
            </>
          )
        }
      </Loaded>
    </>
  );
}
