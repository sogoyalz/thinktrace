/** The replay library (/demos): example sessions that can be replayed step by step. */
import { useState } from 'react';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { type DemoSummary, useDemos } from '../../features/review/api.ts';
import { DEMO_KINDS } from '../../features/review/demoLabels.ts';
import { formatMinutes } from '../../lib/format.ts';

/** "All Subsets: strong model interview" -> "All Subsets". */
function problemName(demo: DemoSummary): string {
  return demo.title.split(':')[0] ?? demo.title;
}

function DemoList({ demos }: { readonly demos: readonly DemoSummary[] }) {
  return (
    <ul className="grid gap-x-6 sm:grid-cols-2 lg:grid-cols-3">
      {demos.map((demo) => (
        <li
          key={demo.id}
          className="flex items-baseline justify-between gap-3 border-b border-rule py-3"
        >
          <TextLink to={`/demos/${demo.id}`}>{problemName(demo)}</TextLink>
          <span className="text-sm whitespace-nowrap text-graphite">
            {formatMinutes(demo.duration_ms)}
          </span>
        </li>
      ))}
    </ul>
  );
}

export function DemosPage() {
  const demos = useDemos();
  const [kind, setKind] = useState('');
  const shown = DEMO_KINDS.filter(({ category }) => kind === '' || category === kind);
  return (
    <div className="flex flex-col gap-8">
      <div className="flex max-w-prose flex-col gap-2">
        <h1 className="text-3xl">Replay library</h1>
        <p>
          Example interviews you can play, pause and move through. The words, the code and the tests
          stay together, as they do when you replay your own sessions.
        </p>
      </div>
      {demos.isPending ? (
        <Skeleton label="Loading the examples" lines={6} />
      ) : demos.isError ? (
        <ErrorState
          title="The examples could not be loaded"
          error={demos.error}
          onRetry={() => {
            void demos.refetch();
          }}
        />
      ) : demos.data.items.length === 0 ? (
        <EmptyState title="No examples yet">They arrive with the site’s content.</EmptyState>
      ) : (
        <>
          <div className="w-full sm:w-72">
            <Select
              label="Show"
              required={false}
              options={[
                { value: '', label: 'All examples' },
                ...DEMO_KINDS.map(({ category, name }) => ({ value: category, label: name })),
              ]}
              value={kind}
              onChange={(event) => {
                setKind(event.target.value);
              }}
            />
          </div>
          {shown.map(({ category, name, about }) => {
            const items = demos.data.items.filter((demo) => demo.category === category);
            return (
              items.length > 0 && (
                <section key={category} aria-labelledby={category} className="flex flex-col gap-3">
                  <h2 id={category} className="text-xl">
                    {name}
                  </h2>
                  <p>{about}</p>
                  <DemoList demos={items} />
                </section>
              )
            );
          })}
        </>
      )}
    </div>
  );
}
