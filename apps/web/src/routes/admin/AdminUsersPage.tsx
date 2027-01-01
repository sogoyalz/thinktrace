/** Users (/admin/users): find an account, change its role, suspend it or resend its link. */
import { useState } from 'react';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { Pagination } from '../../components/ui/Pagination.tsx';
import { SearchBox } from '../../components/ui/SearchBox.tsx';
import {
  type AdminUser,
  PAGE_SIZE,
  useChangeUser,
  useResendVerification,
  useUsers,
} from '../../features/admin/api.ts';
import { count } from '../../features/admin/labels.ts';
import { Loaded } from '../../features/admin/Loaded.tsx';
import { PageHeading } from '../../features/admin/PageHeading.tsx';
import { useFilters } from '../../features/admin/useFilters.ts';
import { useSession } from '../../features/auth/session.ts';
import { useSendsEmail } from '../../features/auth/siteFlags.ts';
import { messageFor } from '../../lib/api/errors.ts';
import { formatWhen } from '../../lib/format.ts';
import { useLastPage } from '../../lib/useLastPage.ts';
import { toast } from '../../stores/toasts.ts';
import { useSearchText } from '../../lib/useSearchText.ts';

type Action = 'make-admin' | 'make-learner' | 'suspend' | 'reactivate';

const ACTIONS: Readonly<
  Record<Action, { title: string; text: string; button: string; done: string; change: object }>
> = {
  'make-admin': {
    title: 'Make this person an admin?',
    text: 'Admins can see every account, change the site and make other admins.',
    button: 'Make admin',
    done: 'is now an admin.',
    change: { role: 'admin' },
  },
  'make-learner': {
    title: 'Remove admin access?',
    text: 'They keep their account and their practice.',
    button: 'Remove admin access',
    done: 'is no longer an admin.',
    change: { role: 'learner' },
  },
  suspend: {
    title: 'Suspend this account?',
    text: 'They are signed out everywhere and cannot sign in. Their work is kept.',
    button: 'Suspend',
    done: 'is suspended.',
    change: { status: 'suspended' },
  },
  reactivate: {
    title: 'Let this person back in?',
    text: 'They can sign in again with the same password.',
    button: 'Reactivate',
    done: 'can sign in again.',
    change: { status: 'active' },
  },
};

function UserRow({
  user,
  self,
  onAct,
}: {
  readonly user: AdminUser;
  readonly self: boolean;
  readonly onAct: (action: Action, user: AdminUser) => void;
}) {
  const resend = useResendVerification();
  const sendsEmail = useSendsEmail();
  const name = <span className="sr-only">{user.email}</span>;
  const act = (action: Action) => () => {
    onAct(action, user);
  };
  return (
    <li className="flex flex-col gap-3 rounded-panel border border-rule bg-surface p-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <h2 className="text-lg break-all">{user.email}</h2>
        {user.role === 'admin' && <Badge tone="info">Admin</Badge>}
        {user.status !== 'active' && <Badge tone="danger">Suspended</Badge>}
        {!user.email_verified && <Badge tone="warning">E-mail not confirmed</Badge>}
      </div>
      <p className="text-sm text-graphite">
        {user.display_name}. Joined {formatWhen(user.created_at)}.
      </p>
      {self ? (
        <p className="text-graphite">This is you. Another admin has to change your account.</p>
      ) : (
        <div className="flex flex-wrap gap-3">
          {user.role === 'admin' ? (
            <Button variant="secondary" size="sm" onClick={act('make-learner')}>
              Remove admin access {name}
            </Button>
          ) : (
            <Button variant="secondary" size="sm" onClick={act('make-admin')}>
              Make admin {name}
            </Button>
          )}
          {user.status === 'active' ? (
            <Button variant="secondary" size="sm" onClick={act('suspend')}>
              Suspend {name}
            </Button>
          ) : (
            <Button variant="secondary" size="sm" onClick={act('reactivate')}>
              Reactivate {name}
            </Button>
          )}
          {sendsEmail && !user.email_verified && user.status === 'active' && (
            <Button
              variant="ghost"
              size="sm"
              loading={resend.isPending}
              onClick={() => {
                resend.mutate(user.id, {
                  onSuccess: () => {
                    toast.success(`Sent a new link to ${user.email}.`);
                  },
                  onError: (error) => {
                    toast.error(`The link was not sent. ${messageFor(error)}`);
                  },
                });
              }}
            >
              Send a new confirmation link {name}
            </Button>
          )}
        </div>
      )}
    </li>
  );
}

export function AdminUsersPage() {
  const filters = useFilters();
  const search = filters.get('q');
  const status = filters.choice('status', ['active', 'suspended'] as const);
  const [typed, setTyped] = useSearchText(search);
  const [pending, setPending] = useState<{ action: Action; user: AdminUser } | null>(null);
  const me = useSession().user;
  const change = useChangeUser();
  const users = useUsers({
    page: filters.page,
    ...(search === '' ? {} : { q: search }),
    ...(status === null ? {} : { status }),
  });
  useLastPage(users.data, filters.replacePage);
  const asked = pending && ACTIONS[pending.action];

  function confirm() {
    if (pending === null || asked === null) return;
    change.mutate(
      { id: pending.user.id, ...asked.change },
      {
        onSuccess: () => {
          toast.success(`${pending.user.email} ${asked.done}`);
          setPending(null);
        },
      },
    );
  }

  return (
    <>
      <PageHeading title="Users" />
      <div className="flex flex-wrap items-end gap-4">
        <SearchBox
          className="min-w-64 flex-1"
          label="Search by e-mail or name"
          value={typed}
          onChange={setTyped}
          onSearch={(value) => {
            filters.set({ q: value });
          }}
        />
        <div className="w-full sm:w-48">
          <Select
            label="Show"
            required={false}
            options={[
              { value: '', label: 'All accounts' },
              { value: 'active', label: 'Active' },
              { value: 'suspended', label: 'Suspended' },
            ]}
            value={status ?? ''}
            onChange={(event) => {
              filters.set({ status: event.target.value });
            }}
          />
        </div>
      </div>
      <Loaded query={users} what="the accounts">
        {(page) =>
          page.items.length === 0 ? (
            <EmptyState title="No accounts found">Try another name or address.</EmptyState>
          ) : (
            <>
              <p role="status" className="text-graphite">
                {count(page.total, 'account')}
              </p>
              <ul className="flex flex-col gap-3">
                {page.items.map((user) => (
                  <UserRow
                    key={user.id}
                    user={user}
                    self={user.id === me?.id}
                    onAct={(action, target) => {
                      change.reset();
                      setPending({ action, user: target });
                    }}
                  />
                ))}
              </ul>
              <Pagination
                page={page.page}
                pageSize={PAGE_SIZE}
                total={page.total}
                label="Pages of accounts"
                onPageChange={filters.setPage}
              />
            </>
          )
        }
      </Loaded>
      <Dialog
        open={pending !== null}
        onClose={() => {
          setPending(null);
        }}
        title={asked?.title ?? ''}
        {...(asked ? { description: asked.text } : {})}
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => {
                setPending(null);
              }}
            >
              Cancel
            </Button>
            <Button loading={change.isPending} onClick={confirm}>
              {asked?.button}
            </Button>
          </>
        }
      >
        <p className="font-semibold break-all">{pending?.user.email}</p>
        {change.isError && (
          <p role="alert" className="text-bad">
            {messageFor(change.error)}
          </p>
        )}
      </Dialog>
    </>
  );
}
