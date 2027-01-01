/**
 * Content (/admin/content): the releases, and what is in one. Making a release active shows it to
 * learners; going back is making the one before active again. Content is imported on the server.
 */
import { useState } from 'react';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { Pagination } from '../../components/ui/Pagination.tsx';
import { SearchBox } from '../../components/ui/SearchBox.tsx';
import { Tabs } from '../../components/ui/Tabs.tsx';
import {
  PAGE_SIZE,
  type Release,
  useActivateRelease,
  useReleaseItem,
  useReleaseItems,
  useReleaseModules,
  useReleaseProblem,
  useReleaseProblems,
  useReleases,
} from '../../features/admin/api.ts';
import { count, RELEASE_STATUS, words } from '../../features/admin/labels.ts';
import { Loaded } from '../../features/admin/Loaded.tsx';
import { PageHeading } from '../../features/admin/PageHeading.tsx';
import { Table } from '../../features/admin/Table.tsx';
import { useFilters } from '../../features/admin/useFilters.ts';
import { CodeBlock } from '../../features/questions/CodeBlock.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { formatWhen } from '../../lib/format.ts';
import { toast } from '../../stores/toasts.ts';
import { useSearchText } from '../../lib/useSearchText.ts';

function releaseName(release: Release): string {
  return release.git_commit?.slice(0, 7) ?? release.id.slice(0, 8);
}

/** The numbers a release was counted with at import, by table: {"audio_clips": 2282}. */
function tables(release: Release): Record<string, number> {
  const found: unknown = release.counts.tables;
  return typeof found === 'object' && found !== null ? (found as Record<string, number>) : {};
}

/** How a release differs from the active one, in counts. */
function Changes({ release, active }: { readonly release: Release; readonly active: Release }) {
  const now = tables(active);
  const next = tables(release);
  const changed = Object.keys({ ...now, ...next }).filter((name) => now[name] !== next[name]);
  return (
    <p>
      {changed.length === 0
        ? 'The same number of everything as the active release.'
        : `Against the active release: ${changed
            .map((name) => {
              const by = (next[name] ?? 0) - (now[name] ?? 0);
              return `${words(name).toLowerCase()} ${by > 0 ? '+' : '−'}${count(Math.abs(by))}`;
            })
            .join(', ')}.`}
    </p>
  );
}

function ReleaseCard({
  release,
  active,
  selected,
  onActivate,
  onLook,
}: {
  readonly release: Release;
  readonly active: Release | undefined;
  readonly selected: boolean;
  readonly onActivate: () => void;
  readonly onLook: () => void;
}) {
  const status = RELEASE_STATUS[release.status];
  const name = releaseName(release);
  const holds = tables(release);
  return (
    <li>
      <Card
        as="article"
        title={`Release ${name}`}
        aside={<Badge tone={status.tone}>{status.text}</Badge>}
      >
        <p className="text-sm text-graphite">
          Imported {formatWhen(release.created_at)}
          {release.activated_at !== null &&
            `, last made active ${formatWhen(release.activated_at)}`}
          .
        </p>
        <p>
          {count(holds.problems ?? 0, 'problem')}, {count(holds.content_items ?? 0, 'item')},{' '}
          {count(holds.audio_clips ?? 0, 'clip')}.
        </p>
        {release.status !== 'active' && active && <Changes release={release} active={active} />}
        <div className="flex flex-wrap gap-3">
          <Button variant="secondary" size="sm" aria-pressed={selected} onClick={onLook}>
            Look inside <span className="sr-only">release {name}</span>
          </Button>
          {release.status !== 'active' && (
            <Button size="sm" onClick={onActivate}>
              {release.status === 'retired' ? 'Go back to this release' : 'Make active'}{' '}
              <span className="sr-only">: {name}</span>
            </Button>
          )}
        </div>
      </Card>
    </li>
  );
}

function Json({ label, value }: { readonly label: string; readonly value: unknown }) {
  return <CodeBlock label={label} code={JSON.stringify(value, null, 2)} />;
}

function ItemView({
  releaseId,
  moduleId,
  itemId,
}: {
  readonly releaseId: string;
  readonly moduleId: string;
  readonly itemId: string;
}) {
  return (
    <Loaded query={useReleaseItem(releaseId, moduleId, itemId)} what="the item">
      {(item) => <Json label={`${item.title} as JSON`} value={item.body} />}
    </Loaded>
  );
}

function Items({ releaseId }: { readonly releaseId: string }) {
  const filters = useFilters();
  const module = filters.get('module');
  const search = filters.get('q');
  const [typed, setTyped] = useSearchText(search);
  const [open, setOpen] = useState<{ module: string; id: string; title: string } | null>(null);
  const modules = useReleaseModules(releaseId).data ?? [];
  const items = useReleaseItems(releaseId, {
    page: filters.page,
    ...(module === '' ? {} : { module }),
    ...(search === '' ? {} : { q: search }),
  });
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-end gap-4">
        <div className="w-full sm:w-72">
          <Select
            label="Module"
            required={false}
            options={[
              { value: '', label: 'All modules' },
              ...modules.map((m) => ({
                value: m.id,
                label: `${m.title} (${count(m.item_count)})`,
              })),
            ]}
            value={module}
            onChange={(event) => {
              filters.set({ module: event.target.value });
            }}
          />
        </div>
        <SearchBox
          className="min-w-64 flex-1"
          label="Search items by title or id"
          value={typed}
          onChange={setTyped}
          onSearch={(value) => {
            filters.set({ q: value });
          }}
        />
      </div>
      <Loaded query={items} what="the items">
        {(page) =>
          page.items.length === 0 ? (
            <EmptyState headingLevel={3} title="No items found" />
          ) : (
            <>
              <Table
                caption={count(page.total, 'item')}
                columns={[
                  { label: 'Title' },
                  { label: 'Module' },
                  { label: 'Review' },
                  { label: 'Content' },
                ]}
                rows={page.items.map((item) => ({
                  key: `${item.module_id}/${item.id}`,
                  cells: [
                    item.title,
                    item.module_id,
                    item.review_status === null ? 'Not marked' : words(item.review_status),
                    <Button
                      key="open"
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        setOpen({ module: item.module_id, id: item.id, title: item.title });
                      }}
                    >
                      View <span className="sr-only">{item.title}</span>
                    </Button>,
                  ],
                }))}
              />
              <Pagination
                page={page.page}
                pageSize={PAGE_SIZE}
                total={page.total}
                label="Pages of items"
                onPageChange={filters.setPage}
              />
            </>
          )
        }
      </Loaded>
      <Dialog
        open={open !== null}
        onClose={() => {
          setOpen(null);
        }}
        title={open?.title ?? ''}
      >
        {open && <ItemView releaseId={releaseId} moduleId={open.module} itemId={open.id} />}
      </Dialog>
    </div>
  );
}

function ProblemView({
  releaseId,
  problemId,
}: {
  readonly releaseId: string;
  readonly problemId: string;
}) {
  return (
    <Loaded query={useReleaseProblem(releaseId, problemId)} what="the problem">
      {(problem) => (
        <div className="flex flex-col gap-4">
          <h3 className="text-lg">Tests</h3>
          <Table
            caption="Tests"
            captionHidden
            columns={[
              { label: 'Test' },
              { label: 'Learners see it' },
              { label: 'Input' },
              { label: 'Expected' },
            ]}
            rows={problem.tests.map((test) => ({
              key: test.case_id,
              cells: [
                test.case_id,
                test.visible ? 'Yes' : 'No',
                <code key="input">{JSON.stringify(test.input)}</code>,
                <code key="expected">{JSON.stringify(test.expected)}</code>,
              ],
            }))}
          />
          <h3 className="text-lg">Rubric</h3>
          {problem.rubric === null ? (
            <p>No rubric.</p>
          ) : (
            <Json label="Rubric as JSON" value={problem.rubric} />
          )}
          <h3 className="text-lg">Problem</h3>
          <Json label="Problem as JSON" value={problem.body} />
        </div>
      )}
    </Loaded>
  );
}

function Problems({ releaseId }: { readonly releaseId: string }) {
  const [open, setOpen] = useState<{ id: string; title: string } | null>(null);
  return (
    <>
      <Loaded query={useReleaseProblems(releaseId)} what="the problems">
        {(problems) => (
          <Table
            caption={count(problems.length, 'problem')}
            columns={[
              { label: 'Problem' },
              { label: 'Level' },
              { label: 'Tests shown', number: true },
              { label: 'Tests hidden', number: true },
              { label: 'Review' },
              { label: 'Rubric review' },
              { label: 'Content' },
            ]}
            rows={problems.map((problem) => ({
              key: problem.id,
              cells: [
                problem.title,
                words(problem.difficulty),
                problem.visible_tests,
                problem.hidden_tests,
                words(problem.review_status),
                problem.rubric_review_status === null
                  ? 'No rubric'
                  : words(problem.rubric_review_status),
                <Button
                  key="open"
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    setOpen({ id: problem.id, title: problem.title });
                  }}
                >
                  View <span className="sr-only">{problem.title}</span>
                </Button>,
              ],
            }))}
          />
        )}
      </Loaded>
      <Dialog
        open={open !== null}
        onClose={() => {
          setOpen(null);
        }}
        title={open?.title ?? ''}
      >
        {open && <ProblemView releaseId={releaseId} problemId={open.id} />}
      </Dialog>
    </>
  );
}

export function AdminContentPage() {
  const filters = useFilters();
  const releases = useReleases();
  const activate = useActivateRelease();
  const [asked, setAsked] = useState<Release | null>(null);
  const close = () => {
    setAsked(null);
  };
  return (
    <>
      <PageHeading title="Content">
        A new release is imported on the server with <code>thinktrace-api import-content</code> and
        waits here until you make it active.
      </PageHeading>
      <Loaded query={releases} what="the releases">
        {(all) => {
          const active = all.find((release) => release.status === 'active');
          const inside = all.find((release) => release.id === filters.get('release')) ?? active;
          if (all.length === 0) return <EmptyState title="No content has been imported" />;
          return (
            <>
              <ul className="grid gap-4 xl:grid-cols-2">
                {all.map((release) => (
                  <ReleaseCard
                    key={release.id}
                    release={release}
                    active={active}
                    selected={release.id === inside?.id}
                    onActivate={() => {
                      activate.reset();
                      setAsked(release);
                    }}
                    onLook={() => {
                      filters.set({ release: release.id });
                    }}
                  />
                ))}
              </ul>
              {inside && (
                <section aria-labelledby="inside" className="flex flex-col gap-4">
                  <h2 id="inside" className="text-2xl">
                    In release {releaseName(inside)}
                  </h2>
                  <Tabs
                    key={inside.id}
                    label="Kinds of content"
                    items={[
                      { id: 'items', label: 'Items', content: <Items releaseId={inside.id} /> },
                      {
                        id: 'problems',
                        label: 'Problems',
                        content: <Problems releaseId={inside.id} />,
                      },
                    ]}
                  />
                </section>
              )}
            </>
          );
        }}
      </Loaded>
      <Dialog
        open={asked !== null}
        onClose={close}
        title={asked === null ? '' : `Make release ${releaseName(asked)} active?`}
        description="Learners see it at once. Practice sessions already started keep the content they began with."
        footer={
          <>
            <Button variant="secondary" onClick={close}>
              Cancel
            </Button>
            <Button
              loading={activate.isPending}
              onClick={() => {
                if (asked === null) return;
                activate.mutate(asked.id, {
                  onSuccess: () => {
                    toast.success(`Release ${releaseName(asked)} is active.`);
                    close();
                  },
                });
              }}
            >
              Make active
            </Button>
          </>
        }
      >
        {activate.isError && (
          <p role="alert" className="text-bad">
            {messageFor(activate.error)}
          </p>
        )}
      </Dialog>
    </>
  );
}
