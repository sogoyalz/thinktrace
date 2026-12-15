export const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8765';

export type ApiStatus =
  | { readonly state: 'checking' }
  | { readonly state: 'ok'; readonly version: string }
  | { readonly state: 'unreachable' };

function isHealthBody(body: unknown): body is { status: 'ok'; version: string } {
  if (typeof body !== 'object' || body === null) return false;
  const record = body as Record<string, unknown>;
  return record.status === 'ok' && typeof record.version === 'string';
}

/**
 * Ask the local API whether it is up. Never throws for network or shape problems:
 * the page must keep working (and say so) when the API is not running.
 * Aborts are re-thrown so callers can ignore results from unmounted components.
 */
export async function fetchHealth(baseUrl: string, signal: AbortSignal): Promise<ApiStatus> {
  try {
    const response = await fetch(`${baseUrl}/health`, { signal });
    if (!response.ok) return { state: 'unreachable' };
    const body: unknown = await response.json();
    return isHealthBody(body) ? { state: 'ok', version: body.version } : { state: 'unreachable' };
  } catch (error) {
    if (signal.aborted) throw error;
    return { state: 'unreachable' };
  }
}
