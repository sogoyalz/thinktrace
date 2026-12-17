/** Stands in for a page that a later build step makes. Says plainly that it is not built yet. */
import { useMatches } from 'react-router';
import { isRouteHandle } from '../app/handle.ts';
import { EmptyState } from '../components/ui/EmptyState.tsx';
import { ButtonLink } from '../components/ui/Link.tsx';

export function PlaceholderPage() {
  const matches = useMatches();
  const handle = matches.map((match) => match.handle).findLast(isRouteHandle);
  const title = handle?.title ?? 'Coming soon';
  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-3xl">{title}</h1>
      <EmptyState
        title="This page is not built yet"
        action={
          <ButtonLink to="/" variant="secondary">
            Go to the home page
          </ButtonLink>
        }
      >
        {handle?.placeholder ? (
          <p>
            {handle.placeholder.summary} It arrives in build step {handle.placeholder.step}.
          </p>
        ) : (
          <p>It arrives in a later build step.</p>
        )}
      </EmptyState>
    </div>
  );
}
