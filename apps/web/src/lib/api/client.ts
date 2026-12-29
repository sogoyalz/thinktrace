/**
 * The typed API client. Paths, parameters and bodies come from the API's OpenAPI schema
 * (`pnpm gen:api` writes schema.ts), so the two sides cannot drift apart.
 *
 * - Sends the session cookie with every request (credentials: 'include').
 * - Adds X-CSRF-Token to POST, PUT, PATCH and DELETE. The token comes from GET /auth/csrf
 *   and is kept in memory; if the API says it is no longer valid, the request is retried once
 *   with a fresh one.
 * - `call()` returns the data or throws an ApiError (lib/api/errors.ts).
 */

import createClient from 'openapi-fetch';
import { API_BASE_URL } from '../config.ts';
import { ApiError, errorFromResponse, networkError } from './errors.ts';
import type { paths } from './schema.ts';

export const CSRF_HEADER = 'X-CSRF-Token';
const CSRF_PATH = '/api/v1/auth/csrf';
const MUTATING = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);

type Fetch = (input: Request) => Promise<Response>;

/**
 * Ends a request that gets no answer: on a dead network one can otherwise hang for minutes, and
 * the page would go on saying that it is saving. A large body gets more time, at 8 KB a second.
 */
export function patience(bytes = 0): AbortSignal {
  return AbortSignal.timeout(15_000 + Math.ceil(bytes / 8));
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return (await response.json()) as unknown;
  } catch {
    return null;
  }
}

class CsrfToken {
  private value: string | null = null;
  private pending: Promise<string> | null = null;
  private readonly baseUrl: string;
  private readonly fetchImpl: Fetch;

  constructor(baseUrl: string, fetchImpl: Fetch) {
    this.baseUrl = baseUrl;
    this.fetchImpl = fetchImpl;
  }

  get(): Promise<string> {
    if (this.value !== null) return Promise.resolve(this.value);
    this.pending ??= this.load().finally(() => {
      this.pending = null;
    });
    return this.pending;
  }

  forget(): void {
    this.value = null;
  }

  private async load(): Promise<string> {
    const response = await this.fetchImpl(
      new Request(`${this.baseUrl}${CSRF_PATH}`, { credentials: 'include', signal: patience() }),
    );
    const body = await readJson(response);
    if (!response.ok) throw errorFromResponse(response, body);
    const token =
      typeof body === 'object' && body !== null && 'csrf_token' in body ? body.csrf_token : null;
    if (typeof token !== 'string') {
      throw new ApiError({
        kind: 'server',
        status: response.status,
        code: 'bad_csrf_response',
        message: 'Something went wrong on our side. Try again.',
        retryable: true,
      });
    }
    this.value = token;
    return token;
  }
}

async function isCsrfFailure(response: Response): Promise<boolean> {
  if (response.status !== 403) return false;
  const body = await readJson(response.clone());
  return (
    typeof body === 'object' &&
    body !== null &&
    'error' in body &&
    typeof body.error === 'object' &&
    body.error !== null &&
    'code' in body.error &&
    body.error.code === 'csrf_failed'
  );
}

export interface ApiClientOptions {
  readonly baseUrl?: string;
  readonly fetch?: Fetch;
}

export function createApiClient(options: ApiClientOptions = {}) {
  const baseUrl = options.baseUrl ?? API_BASE_URL;
  const fetchImpl: Fetch = options.fetch ?? ((input) => globalThis.fetch(input));
  const csrf = new CsrfToken(baseUrl, fetchImpl);

  const send: Fetch = async (request) => {
    if (!MUTATING.has(request.method)) return fetchImpl(request);
    const spare = request.clone();
    const first = new Request(request, { credentials: 'include' });
    first.headers.set(CSRF_HEADER, await csrf.get());
    const response = await fetchImpl(first);
    if (!(await isCsrfFailure(response))) return response;
    csrf.forget();
    const retry = new Request(spare, { credentials: 'include' });
    retry.headers.set(CSRF_HEADER, await csrf.get());
    return fetchImpl(retry);
  };

  const client = createClient<paths>({ baseUrl, credentials: 'include', fetch: send });
  return {
    client,
    forgetCsrfToken: () => {
      csrf.forget();
    },
  };
}

const shared = createApiClient();

/** The app's client. Use with call(): `await call(api.GET('/api/v1/modules'))`. */
export const api = shared.client;

/** After signing out, the next change asks for a new CSRF token. */
export const forgetCsrfToken = shared.forgetCsrfToken;

interface FetchResult<D> {
  readonly data?: D;
  readonly error?: unknown;
  readonly response: Response;
}

/** The response data, or an ApiError: kind, status, code, the API's message and any field problems. */
export async function call<D>(request: Promise<FetchResult<D>>): Promise<D> {
  let result: FetchResult<D>;
  try {
    result = await request;
  } catch (cause) {
    if (cause instanceof ApiError) throw cause;
    if (cause instanceof DOMException && cause.name === 'AbortError') throw cause;
    throw networkError(cause);
  }
  if (result.response.ok) return result.data as D;
  throw errorFromResponse(result.response, result.error ?? null);
}
