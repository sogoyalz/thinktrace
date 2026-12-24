/** Practice (/admin/sessions): how much the site is used, in counts only. */
import { Select } from '../../components/ui/FormField.tsx';
import { useStats } from '../../features/admin/api.ts';
import { DayTable } from '../../features/admin/DayTable.tsx';
import { count, words } from '../../features/admin/labels.ts';
import { Loaded } from '../../features/admin/Loaded.tsx';
import { PageHeading } from '../../features/admin/PageHeading.tsx';
import { Table } from '../../features/admin/Table.tsx';
import { useFilters } from '../../features/admin/useFilters.ts';
import { MODE_LABELS } from '../../features/practice/labels.ts';

const DAYS = ['7', '30', '90'] as const;

function modeName(mode: string): string {
  return mode in MODE_LABELS ? MODE_LABELS[mode as keyof typeof MODE_LABELS].name : words(mode);
}

export function AdminSessionsPage() {
  const filters = useFilters();
  const days = filters.choice('days', DAYS) ?? '30';
  return (
    <>
      <PageHeading title="Practice">
        Counts only. What learners wrote, said or recorded is private and is not shown to admins.
      </PageHeading>
      <div className="w-full sm:w-64">
        <Select
          label="Period"
          required={false}
          options={DAYS.map((value) => ({ value, label: `Last ${value} days` }))}
          value={days}
          onChange={(event) => {
            filters.set({ days: event.target.value });
          }}
        />
      </div>
      <Loaded query={useStats(Number(days))} what="the numbers">
        {(stats) => (
          <>
            {stats.modes.length === 0 && stats.modules.length === 0 && (
              <p>Nobody practised in this period.</p>
            )}
            {stats.modes.length > 0 && (
              <Table
                caption="Practice sessions"
                columns={[
                  { label: 'Kind' },
                  { label: 'Started', number: true },
                  { label: 'Finished', number: true },
                  { label: 'Solved', number: true },
                  { label: 'Average length', number: true },
                ]}
                rows={stats.modes.map((mode) => ({
                  key: mode.mode,
                  cells: [
                    modeName(mode.mode),
                    count(mode.started),
                    `${count(mode.finished)} (${String(Math.round((mode.finished / mode.started) * 100))}%)`,
                    count(mode.solved),
                    mode.average_minutes === null
                      ? 'None yet'
                      : `${String(mode.average_minutes)} min`,
                  ],
                }))}
              />
            )}
            {stats.modules.length > 0 && (
              <Table
                caption="Answers to questions and drills"
                columns={[
                  { label: 'Set' },
                  { label: 'Answers', number: true },
                  { label: 'Average own rating (0 to 3)', number: true },
                ]}
                rows={stats.modules.map((module) => ({
                  key: module.module_id,
                  cells: [
                    module.title,
                    count(module.attempts),
                    module.average_rating === null ? 'Not rated' : String(module.average_rating),
                  ],
                }))}
              />
            )}
            {stats.feedback.length > 0 && (
              <Table
                caption="What feedback found"
                columns={[
                  { label: 'Part of the interview' },
                  { label: 'Signs found', number: true },
                  { label: 'Some signs', number: true },
                  { label: 'Not checked', number: true },
                  { label: 'Check this', number: true },
                  { label: 'Not observed', number: true },
                ]}
                rows={stats.feedback.map((row) => ({
                  key: row.criterion_id,
                  cells: [
                    row.name,
                    ...[row.found, row.partly, row.unchecked, row.conflict, row.not_observed].map(
                      (n) => count(n),
                    ),
                  ],
                }))}
              />
            )}
            <DayTable days={stats.by_day} />
          </>
        )}
      </Loaded>
    </>
  );
}
