import { CSRF_HEADER, call, createApiClient, patience } from './client.ts';
import { ApiError } from './errors.ts';

const BASE = 'http://api.test';

interface Seen {
  method: string;
  path: string;
  csrf: string | null;
  credentials: RequestCredentials;
}

function fakeServer(respond: (request: Request, seen: Seen[]) => Response | Promise<Response>) {
  const seen: Seen[] = [];
  const fetch = vi.fn(async (request: Request) => {
    const entry = {
      method: request.method,
      path: new URL(request.url).pathname,
      csrf: request.headers.get(CSRF_HEADER),
      credentials: request.credentials,
    };
    seen.push(entry);
    return respond(request, seen);
  });
  return { seen, client: createApiClient({ baseUrl: BASE, fetch }) };
}

const csrfFailure = () =>
  Response.json(
    { error: { code: 'csrf_failed', message: 'Reload the page and try again.', retryable: false } },
    { status: 403 },
  );

describe('createApiClient', () => {
  it('reads without asking for a CSRF token', async () => {
    const { seen, client } = fakeServer(() => Response.json([]));
    await call(client.client.GET('/api/v1/modules'));
    expect(seen).toEqual([
      { method: 'GET', path: '/api/v1/modules', csrf: null, credentials: 'include' },
    ]);
  });

  it('adds the CSRF token to changes and fetches it only once', async () => {
    let tokens = 0;
    const { seen, client } = fakeServer((request) => {
      if (request.url.endsWith('/auth/csrf'))
        return Response.json({ csrf_token: `token-${String(++tokens)}` });
      return new Response(null, { status: 204 });
    });
    await call(client.client.POST('/api/v1/auth/logout'));
    await call(client.client.POST('/api/v1/auth/logout'));
    expect(seen.map((s) => `${s.method} ${s.path} ${s.csrf ?? '-'}`)).toEqual([
      'GET /api/v1/auth/csrf -',
      'POST /api/v1/auth/logout token-1',
      'POST /api/v1/auth/logout token-1',
    ]);
    expect(seen.every((s) => s.credentials === 'include')).toBe(true);
  });

  it('retries once with a new token when the API rejects the old one', async () => {
    let tokens = 0;
    const { seen, client } = fakeServer((request) => {
      if (request.url.endsWith('/auth/csrf'))
        return Response.json({ csrf_token: `token-${String(++tokens)}` });
      return request.headers.get(CSRF_HEADER) === 'token-1'
        ? csrfFailure()
        : Response.json({ theme: 'dark' });
    });
    const data = await call(
      client.client.PATCH('/api/v1/me/settings', { body: { theme: 'dark' } }),
    );
    expect(data).toMatchObject({ theme: 'dark' });
    expect(seen.map((s) => `${s.method} ${s.csrf ?? '-'}`)).toEqual([
      'GET -',
      'PATCH token-1',
      'GET -',
      'PATCH token-2',
    ]);
  });

  it('does not loop when the new token is rejected too', async () => {
    const { seen, client } = fakeServer((request) =>
      request.url.endsWith('/auth/csrf') ? Response.json({ csrf_token: 'stale' }) : csrfFailure(),
    );
    await expect(call(client.client.POST('/api/v1/auth/logout'))).rejects.toMatchObject({
      kind: 'forbidden',
      code: 'csrf_failed',
    });
    expect(seen.filter((s) => s.method === 'POST')).toHaveLength(2);
  });

  it('sends the body again on the retry', async () => {
    const bodies: string[] = [];
    let tokens = 0;
    const { client } = fakeServer(async (request) => {
      if (request.url.endsWith('/auth/csrf'))
        return Response.json({ csrf_token: `t${String(++tokens)}` });
      bodies.push(await request.text());
      return request.headers.get(CSRF_HEADER) === 't1' ? csrfFailure() : Response.json({});
    });
    await call(client.client.PATCH('/api/v1/me/settings', { body: { theme: 'light' } }));
    expect(bodies).toEqual(['{"theme":"light"}', '{"theme":"light"}']);
  });

  it('forgets the token on request (after signing out)', async () => {
    let tokens = 0;
    const { seen, client } = fakeServer((request) =>
      request.url.endsWith('/auth/csrf')
        ? Response.json({ csrf_token: `t${String(++tokens)}` })
        : new Response(null, { status: 204 }),
    );
    await call(client.client.POST('/api/v1/auth/logout'));
    client.forgetCsrfToken();
    await call(client.client.POST('/api/v1/auth/logout'));
    expect(seen.map((s) => s.csrf ?? '-')).toEqual(['-', 't1', '-', 't2']);
  });
});

describe('call', () => {
  it('throws an ApiError with the API message', async () => {
    const { client } = fakeServer(() =>
      Response.json(
        { error: { code: 'not_found', message: 'No module with that id.', retryable: false } },
        { status: 404 },
      ),
    );
    const failure = call(
      client.client.GET('/api/v1/modules/{module_id}', { params: { path: { module_id: 'nope' } } }),
    );
    await expect(failure).rejects.toBeInstanceOf(ApiError);
    await expect(failure).rejects.toMatchObject({
      kind: 'not_found',
      message: 'No module with that id.',
    });
  });

  it('turns a failed connection into a network error', async () => {
    const { client } = fakeServer(() => Promise.reject(new TypeError('Failed to fetch')));
    await expect(call(client.client.GET('/api/v1/modules'))).rejects.toMatchObject({
      kind: 'network',
      status: 0,
    });
  });

  it('gives up on a request that gets no answer, as on a lost connection', async () => {
    const limit = new AbortController();
    const asked = vi.spyOn(AbortSignal, 'timeout').mockReturnValue(limit.signal);
    const { client } = fakeServer(
      (request) =>
        new Promise((_resolve, reject) => {
          request.signal.addEventListener('abort', () => {
            reject(request.signal.reason as DOMException);
          });
        }),
    );
    const failure = call(client.client.GET('/api/v1/modules', { signal: patience(79_993) }));
    limit.abort(new DOMException('It took too long.', 'TimeoutError'));
    await expect(failure).rejects.toMatchObject({ kind: 'network', retryable: true });
    expect(asked).toHaveBeenCalledWith(25_000);
  });

  it('lets an abort through unchanged', async () => {
    const { client } = fakeServer(() =>
      Promise.reject(new DOMException('The user aborted a request.', 'AbortError')),
    );
    await expect(call(client.client.GET('/api/v1/modules'))).rejects.toMatchObject({
      name: 'AbortError',
    });
  });

  it('reports a CSRF endpoint failure as an ApiError', async () => {
    const { client } = fakeServer(() => new Response('down', { status: 503 }));
    await expect(call(client.client.POST('/api/v1/auth/logout'))).rejects.toMatchObject({
      kind: 'unavailable',
    });
  });
});
