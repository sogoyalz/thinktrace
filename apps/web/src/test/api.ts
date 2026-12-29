/**
 * A fake API for tests: routes requests made through the app's client (and plain fetch) to
 * handlers keyed by "METHOD /path". Unknown requests fail the test loudly.
 */
import { vi } from 'vitest';
import type { components } from '../lib/api/schema.ts';

export type Handler = (request: Request) => Response | Promise<Response>;

export interface ApiMock {
  readonly calls: { method: string; path: string; headers: Headers; body: string }[];
}

export function apiError(
  status: number,
  code: string,
  message = 'Something is wrong.',
  extra: object = {},
): Response {
  return Response.json(
    {
      error: {
        code,
        message,
        retryable: status >= 500 || status === 429,
        request_id: 'req-test',
        ...extra,
      },
    },
    { status },
  );
}

export const LEARNER = {
  id: '00000000-0000-4000-8000-000000000001',
  email: 'learner@example.test',
  display_name: 'Asha',
  role: 'learner',
  email_verified: true,
  has_password: true,
  created_at: '2026-12-01T10:00:00Z',
  can_play_audio: false,
} as const;

export const ADMIN = {
  ...LEARNER,
  id: '00000000-0000-4000-8000-000000000002',
  display_name: 'Ravi',
  role: 'admin',
} as const;

export const SETTINGS = {
  audio_enabled: true,
  playback_rate: 1,
  captions_on: true,
  text_only_mode: false,
  theme: 'system',
  reduced_motion: false,
  editor_font_size: 15,
  keybindings: 'default',
  daily_goal_minutes: 20,
  timezone: 'UTC',
  goal: 'job_search',
  recording_retention_days: 0,
  onboarded_at: '2026-12-02T10:00:00Z',
} as const;

/** The settings of an account that has not been through onboarding yet. */
export const NEW_SETTINGS = {
  ...SETTINGS,
  daily_goal_minutes: 15,
  goal: null,
  onboarded_at: null,
} as const;

export const HEALTH = {
  status: 'ok',
  version: 'test',
  database: 'ok',
  flags: {
    audio_public: false,
    signup_mode: 'open',
    transcription_enabled: false,
    transcription_ready: false,
    maintenance: false,
    google_sign_in: false,
    sends_email: true,
  },
} as const;

/** Answers requests whose path is not known beforehand; null for the ones it does not know. */
export type Fallback = (request: Request) => Promise<Response | null>;

export function mockApi(handlers: Record<string, Handler>, fallback?: Fallback): ApiMock {
  const mock: ApiMock = { calls: [] };
  vi.spyOn(globalThis, 'fetch').mockImplementation(
    async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = input instanceof Request ? input : new Request(input, init);
      const url = new URL(request.url);
      const key = `${request.method} ${url.pathname}`;
      mock.calls.push({
        method: request.method,
        path: url.pathname,
        headers: request.headers,
        body: await request.clone().text(),
      });
      const handler = handlers[key];
      const other = handler === undefined ? await fallback?.(request) : null;
      if (other) return other;
      if (handler === undefined) throw new Error(`No fake API handler for ${key}`);
      return handler(request);
    },
  );
  return mock;
}

/** The usual answers for a page: who is signed in (or nobody), their settings and a CSRF token. */
export function signedInAs(
  user: components['schemas']['UserOut'] | null,
  extra: Record<string, Handler> = {},
  fallback?: Fallback,
): ApiMock {
  return mockApi(
    {
      'GET /api/v1/auth/me': () =>
        user ? Response.json(user) : apiError(401, 'not_signed_in', 'Sign in to use this.'),
      'GET /api/v1/me/settings': () => Response.json(SETTINGS),
      'GET /api/v1/me/second-step': () =>
        Response.json({ state: 'off', required: false, recovery_codes_left: 0 }),
      'GET /api/v1/auth/csrf': () => Response.json({ csrf_token: 'nonce.signature' }),
      'GET /health': () => Response.json(HEALTH),
      ...extra,
    },
    fallback,
  );
}
