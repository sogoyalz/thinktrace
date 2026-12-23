/** Is the API up? Kept from the first version of the site, now behind the footer's "System status" link. */
import { useEffect, useState } from 'react';
import { Band } from '../components/ui/Band.tsx';
import { API_BASE_URL } from '../lib/config.ts';
import { type ApiStatus, fetchHealth } from '../lib/health.ts';

function statusText(status: ApiStatus): string {
  switch (status.state) {
    case 'checking':
      return 'Checking the API…';
    case 'ok':
      return `The API is running (version ${status.version}).`;
    case 'unreachable':
      return 'The API is unreachable. When working locally, start it with scripts/dev.sh.';
  }
}

export function StatusPage({ apiBaseUrl = API_BASE_URL }: { readonly apiBaseUrl?: string }) {
  const [status, setStatus] = useState<ApiStatus>({ state: 'checking' });

  useEffect(() => {
    const controller = new AbortController();
    fetchHealth(apiBaseUrl, controller.signal).then(setStatus, () => {
      // Aborted because the page closed; nothing to update.
    });
    return () => {
      controller.abort();
    };
  }, [apiBaseUrl]);

  return (
    <div className="flex max-w-prose flex-col gap-4">
      <Band>
        <h1 className="text-4xl">System status</h1>
      </Band>
      <p role="status" className="flex items-center gap-2 font-semibold">
        <span
          aria-hidden="true"
          className={
            status.state === 'ok'
              ? 'size-3 rounded-full bg-ok'
              : status.state === 'unreachable'
                ? 'size-3 rounded-full bg-bad'
                : 'size-3 rounded-full bg-edge'
          }
        />
        {statusText(status)}
      </p>
    </div>
  );
}
