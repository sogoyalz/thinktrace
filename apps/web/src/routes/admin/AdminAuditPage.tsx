/** Audit log (/admin/audit): sign-ins, account changes and everything admins changed. */
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { Pagination } from '../../components/ui/Pagination.tsx';
import { SearchBox } from '../../components/ui/SearchBox.tsx';
import { PAGE_SIZE, useAudit } from '../../features/admin/api.ts';
import { words } from '../../features/admin/labels.ts';
import { Loaded } from '../../features/admin/Loaded.tsx';
import { PageHeading } from '../../features/admin/PageHeading.tsx';
import { Table } from '../../features/admin/Table.tsx';
import { useFilters } from '../../features/admin/useFilters.ts';
import { formatWhen } from '../../lib/format.ts';
import { useSearchText } from '../../lib/useSearchText.ts';

const KINDS = [
  { value: '', label: 'Everything' },
  { value: 'admin.', label: 'Changes by admins' },
  { value: 'auth.', label: 'Signing in and out' },
  { value: 'account.', label: 'Changes to own account' },
] as const;

/** {"from": "unheard", "to": "ok"} -> "from unheard, to ok". */
function detail(details: Readonly<Record<string, unknown>>): string {
  return Object.entries(details)
    .map(
      ([key, value]) =>
        `${key.replaceAll('_', ' ')} ${value === null ? 'none' : typeof value === 'string' ? value : JSON.stringify(value)}`,
    )
    .join(', ');
}

export function AdminAuditPage() {
  const filters = useFilters();
  const target = filters.get('target');
  const [typed, setTyped] = useSearchText(target);
  const kind = filters.choice(
    'action',
    KINDS.map((choice) => choice.value),
  );
  return (
    <>
      <PageHeading title="Audit log">Newest first. Entries cannot be changed here.</PageHeading>
      <div className="flex flex-wrap items-end gap-4">
        <div className="w-full sm:w-64">
          <Select
            label="Show"
            required={false}
            options={KINDS}
            value={kind ?? ''}
            onChange={(event) => {
              filters.set({ action: event.target.value });
            }}
          />
        </div>
        <SearchBox
          className="min-w-64 flex-1"
          label="Exact id of what was changed"
          value={typed}
          onChange={setTyped}
          onSearch={(value) => {
            filters.set({ target: value });
          }}
        />
      </div>
      <Loaded query={useAudit(kind ?? '', target, filters.page)} what="the audit log">
        {(page) =>
          page.items.length === 0 ? (
            <EmptyState title="No entries found" />
          ) : (
            <>
              <Table
                caption="Audit entries"
                captionHidden
                columns={[
                  { label: 'What happened' },
                  { label: 'When' },
                  { label: 'Who' },
                  { label: 'To what' },
                  { label: 'Details' },
                ]}
                rows={page.items.map((entry) => ({
                  key: entry.id,
                  cells: [
                    words(entry.action.replace(/^[a-z]+\./, '')),
                    <span key="when" className="whitespace-nowrap">
                      {formatWhen(entry.created_at)}
                    </span>,
                    entry.actor_email ?? 'Not signed in',
                    entry.target_type === null ? (
                      ''
                    ) : (
                      <span key="what">
                        {words(entry.target_type)}{' '}
                        <span className="font-mono text-sm break-all text-graphite">
                          {entry.target_id}
                        </span>
                      </span>
                    ),
                    detail(entry.details),
                  ],
                }))}
              />
              <Pagination
                page={page.page}
                pageSize={PAGE_SIZE}
                total={page.total}
                label="Pages of the audit log"
                onPageChange={filters.setPage}
              />
            </>
          )
        }
      </Loaded>
    </>
  );
}
