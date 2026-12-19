/** Audio budget (/admin/budget): the numbers from the repository's files. Read only. */
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { useBudget } from '../../features/admin/api.ts';
import { count, words } from '../../features/admin/labels.ts';
import { Loaded } from '../../features/admin/Loaded.tsx';
import { PageHeading } from '../../features/admin/PageHeading.tsx';
import { Table } from '../../features/admin/Table.tsx';

export function AdminBudgetPage() {
  return (
    <>
      <PageHeading title="Audio budget">
        Read from the project&rsquo;s files when content was last imported. Nothing here asks the
        audio provider or spends credits.
      </PageHeading>
      <Loaded query={useBudget()} what="the budget">
        {({ budget }) =>
          budget === null ? (
            <EmptyState title="No budget numbers yet">
              They arrive with the next content import.
            </EmptyState>
          ) : (
            <>
              <p className="max-w-prose text-lg">
                {budget.used === null
                  ? `Up to ${count(budget.cap)} credits were approved.`
                  : `${count(budget.used)} of ${count(budget.cap)} approved credits are used, which leaves ${count(budget.cap - budget.used)}.`}{' '}
                The plan kept {count(budget.reserve)} back as a reserve.
              </p>
              {budget.status.length > 0 && (
                <Table
                  caption={budget.as_of ?? 'Current state'}
                  columns={[{ label: 'Item' }, { label: 'Value' }]}
                  rows={budget.status.map((row) => ({
                    key: row.item,
                    cells: [row.item, row.value],
                  }))}
                />
              )}
              <Table
                caption="Most credits planned for each category"
                columns={[{ label: 'Category' }, { label: 'Credits', number: true }]}
                rows={Object.entries(budget.categories)
                  .toSorted(([, a], [, b]) => b - a)
                  .map(([name, credits]) => ({ key: name, cells: [words(name), count(credits)] }))}
              />
            </>
          )
        }
      </Loaded>
    </>
  );
}
