/** Admin overview (/admin): what needs attention first, then people and practice in numbers. */
import { Card } from '../../components/ui/Card.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { type Overview, useOverview } from '../../features/admin/api.ts';
import { DayTable } from '../../features/admin/DayTable.tsx';
import { count } from '../../features/admin/labels.ts';
import { Loaded } from '../../features/admin/Loaded.tsx';
import { PageHeading } from '../../features/admin/PageHeading.tsx';
import { useSiteFlags } from '../../features/auth/siteFlags.ts';
import { formatWhen } from '../../lib/format.ts';

const SIGNUP = { open: 'open', invite: 'by invitation', closed: 'closed' } as const;

/** What is wrong with the worker, after "Background jobs". */
const WORKER_TROUBLE = {
  ok: 'run',
  stopped: 'have stopped: the worker is not running',
  stuck: 'are stuck: one has been due for an hour',
} as const;

function Attention({ overview }: { readonly overview: Overview }) {
  const waiting = [
    [overview.failed_jobs, 'failed job', '/admin/jobs?status=failed'],
    [overview.reported_clips, 'reported clip', '/admin/clip-reports'],
    [overview.open_disputes, 'open dispute', '/admin/disputes'],
    [overview.staged_releases, 'staged content release', '/admin/content'],
  ] as const;
  const some = waiting.filter(([number]) => number > 0);
  const workerTrouble = overview.worker !== 'ok';
  return (
    <Card title="Needs attention">
      {some.length === 0 && !workerTrouble ? (
        <p>Nothing is waiting for you.</p>
      ) : (
        <ul className="flex flex-col gap-2">
          {workerTrouble && (
            <li>
              <TextLink to="/admin/jobs">
                Background jobs {WORKER_TROUBLE[overview.worker]}
              </TextLink>
            </li>
          )}
          {some.map(([number, word, to]) => (
            <li key={to}>
              <TextLink to={to}>{count(number, word)}</TextLink>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function SiteState({ overview }: { readonly overview: Overview }) {
  const flags = useSiteFlags().data;
  const { release } = overview;
  return (
    <Card title="The site now">
      <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1.5">
        <dt className="text-graphite">Content</dt>
        <dd>
          {release === null
            ? 'No active release'
            : `Release ${release.git_commit?.slice(0, 7) ?? release.id.slice(0, 8)}` +
              (release.activated_at === null
                ? ''
                : `, active since ${formatWhen(release.activated_at)}`)}
        </dd>
        <dt className="text-graphite">Worker</dt>
        <dd>
          {overview.worker_seen_at === null
            ? 'not running'
            : `last seen ${formatWhen(overview.worker_seen_at)}`}
        </dd>
        {flags && (
          <>
            <dt className="text-graphite">Sign-up</dt>
            <dd>{SIGNUP[flags.signup_mode]}</dd>
            <dt className="text-graphite">Audio</dt>
            <dd>{flags.audio_public ? 'for everyone' : 'admins and testers only'}</dd>
            <dt className="text-graphite">Maintenance</dt>
            <dd>{flags.maintenance ? 'on: only admins can use the site' : 'off'}</dd>
          </>
        )}
      </dl>
      <TextLink to="/admin/flags">Change switches</TextLink>
    </Card>
  );
}

export function AdminOverviewPage() {
  return (
    <>
      <PageHeading title="Overview" />
      <Loaded query={useOverview()} what="the overview">
        {(overview) => (
          <>
            <div className="grid gap-4 md:grid-cols-2">
              <Attention overview={overview} />
              <SiteState overview={overview} />
            </div>
            <p className="max-w-prose text-lg">
              {count(overview.users, 'account')}. In the last 7 days, {count(overview.new_users)}{' '}
              joined and {count(overview.active_users)} practised.{' '}
              <TextLink to="/admin/users">See users</TextLink>
            </p>
            <DayTable days={overview.days} />
          </>
        )}
      </Loaded>
    </>
  );
}
