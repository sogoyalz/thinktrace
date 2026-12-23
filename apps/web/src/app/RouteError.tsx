/**
 * What shows when a page fails to load or throws. Inside the layout (RouteError) the header
 * and footer stay usable; RootError covers a failure of the layout itself.
 */
import { isRouteErrorResponse, useRouteError } from 'react-router';
import { ButtonLink } from '../components/ui/Link.tsx';
import { messageFor } from '../lib/api/errors.ts';

function describe(error: unknown): { title: string; message: string } {
  if (isRouteErrorResponse(error)) {
    if (error.status === 404)
      return { title: 'Page not found', message: 'There is no page at this address.' };
    return {
      title: 'This page did not load',
      message: `The server answered ${String(error.status)}. Try again in a moment.`,
    };
  }
  if (
    error instanceof Error &&
    /dynamically imported module|Importing a module script failed/i.test(error.message)
  ) {
    return {
      title: 'ThinkTrace was updated',
      message:
        'This page changed since you opened the site. Reload the page to get the new version.',
    };
  }
  return { title: 'Something went wrong on this page', message: messageFor(error) };
}

function ErrorBody({ error }: { readonly error: unknown }) {
  const { title, message } = describe(error);
  return (
    <div className="flex max-w-prose flex-col items-start gap-4">
      <h1 className="text-3xl">{title}</h1>
      <p>{message}</p>
      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          onClick={() => {
            window.location.reload();
          }}
          className="inline-flex min-h-11 items-center rounded-control border border-transparent bg-act px-4 font-semibold text-on-act hover:bg-act-strong"
        >
          Reload the page
        </button>
        <ButtonLink to="/" variant="secondary">
          Go to the home page
        </ButtonLink>
      </div>
    </div>
  );
}

export function RouteError() {
  return <ErrorBody error={useRouteError()} />;
}

export function RootError() {
  return (
    <main className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6">
      <ErrorBody error={useRouteError()} />
    </main>
  );
}
