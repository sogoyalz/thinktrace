/** What a page shows while something loads, when that fails, and once it is there. */
import type { UseQueryResult } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';

interface LoadedProps<D> {
  readonly query: UseQueryResult<D>;
  /** "the jobs", for "Loading the jobs". */
  readonly what: string;
  readonly children: (data: D) => ReactNode;
}

export function Loaded<D>({ query, what, children }: LoadedProps<D>) {
  if (query.isPending) return <Skeleton label={`Loading ${what}`} lines={6} />;
  if (query.isError) {
    return (
      <ErrorState
        title={`Could not load ${what}`}
        error={query.error}
        onRetry={() => {
          void query.refetch();
        }}
      />
    );
  }
  return children(query.data);
}
