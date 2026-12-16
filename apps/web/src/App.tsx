import { useEffect, useState } from 'react';
import { type ApiStatus, DEFAULT_API_BASE_URL, fetchHealth } from './health.ts';

interface AppProps {
  /** Omitted or undefined falls back to DEFAULT_API_BASE_URL. */
  readonly apiBaseUrl?: string | undefined;
}

function statusText(status: ApiStatus): string {
  switch (status.state) {
    case 'checking':
      return 'Checking the local API…';
    case 'ok':
      return `Local API is running (version ${status.version}).`;
    case 'unreachable':
      return 'Local API is unreachable. Start it with scripts/dev.sh.';
  }
}

export function App({ apiBaseUrl = DEFAULT_API_BASE_URL }: AppProps) {
  const [status, setStatus] = useState<ApiStatus>({ state: 'checking' });

  useEffect(() => {
    const controller = new AbortController();
    fetchHealth(apiBaseUrl, controller.signal).then(setStatus, () => {
      // Aborted because the component unmounted; nothing to update.
    });
    return () => {
      controller.abort();
    };
  }, [apiBaseUrl]);

  return (
    <main>
      <h1>ThinkTrace</h1>
      <p>Practice explaining your reasoning out loud while you solve a problem.</p>
      <p role="status">{statusText(status)}</p>
    </main>
  );
}
