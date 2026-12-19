/**
 * Every API error has the shape {"error": {code, message, retryable, request_id, fields?}}
 * (docs/WEBSITE_BUILD_PLAN.md, section 6). The client turns it into one ApiError class with a
 * `kind` the interface can switch on, and a plain-language message for people.
 */

export interface FieldProblem {
  readonly location: string;
  readonly message: string;
}

export type ApiErrorKind =
  | 'not_signed_in'
  | 'forbidden'
  | 'not_found'
  | 'conflict'
  | 'invalid'
  | 'too_large'
  | 'rate_limited'
  | 'unavailable'
  | 'server'
  | 'network';

interface ApiErrorInit {
  readonly kind: ApiErrorKind;
  readonly status: number;
  readonly code: string;
  readonly message: string;
  readonly retryable: boolean;
  readonly requestId?: string | null;
  readonly fields?: readonly FieldProblem[];
  readonly retryAfterSeconds?: number | null;
  readonly cause?: unknown;
}

export class ApiError extends Error {
  readonly kind: ApiErrorKind;
  /** HTTP status; 0 when the request never reached the API. */
  readonly status: number;
  readonly code: string;
  readonly retryable: boolean;
  readonly requestId: string | null;
  readonly fields: readonly FieldProblem[];
  readonly retryAfterSeconds: number | null;

  constructor(init: ApiErrorInit) {
    super(init.message, init.cause === undefined ? undefined : { cause: init.cause });
    this.name = 'ApiError';
    this.kind = init.kind;
    this.status = init.status;
    this.code = init.code;
    this.retryable = init.retryable;
    this.requestId = init.requestId ?? null;
    this.fields = init.fields ?? [];
    this.retryAfterSeconds = init.retryAfterSeconds ?? null;
  }
}

export function isApiError(value: unknown): value is ApiError {
  return value instanceof ApiError;
}

const RETRY_KINDS: ReadonlySet<ApiErrorKind> = new Set([
  'network',
  'unavailable',
  'server',
  'rate_limited',
]);

/** Whether the same request may work later, without anyone changing anything. */
export function isRetryable(error: unknown): boolean {
  return isApiError(error) && (RETRY_KINDS.has(error.kind) || error.retryable);
}

export function kindForStatus(status: number): ApiErrorKind {
  if (status === 401) return 'not_signed_in';
  if (status === 403) return 'forbidden';
  if (status === 404) return 'not_found';
  if (status === 409) return 'conflict';
  if (status === 413) return 'too_large';
  if (status === 429) return 'rate_limited';
  if (status === 400 || status === 422) return 'invalid';
  if (status === 502 || status === 503 || status === 504) return 'unavailable';
  return 'server';
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function fieldProblems(value: unknown): FieldProblem[] {
  if (!Array.isArray(value)) return [];
  return value.flatMap((item: unknown) =>
    isRecord(item) && typeof item.location === 'string' && typeof item.message === 'string'
      ? [{ location: item.location, message: item.message }]
      : [],
  );
}

/** Build an ApiError from a failed response and its parsed body (if it had one). */
export function errorFromResponse(response: Response, body: unknown): ApiError {
  const kind = kindForStatus(response.status);
  const retryAfter = Number.parseInt(response.headers.get('Retry-After') ?? '', 10);
  const detail = isRecord(body) && isRecord(body.error) ? body.error : null;
  const message =
    detail !== null && typeof detail.message === 'string' ? detail.message : fallbackMessage(kind);
  return new ApiError({
    kind,
    status: response.status,
    code: detail !== null && typeof detail.code === 'string' ? detail.code : kind,
    message,
    retryable:
      detail !== null && typeof detail.retryable === 'boolean'
        ? detail.retryable
        : kind === 'unavailable' || kind === 'rate_limited',
    requestId:
      detail !== null && typeof detail.request_id === 'string'
        ? detail.request_id
        : response.headers.get('X-Request-ID'),
    fields: detail === null ? [] : fieldProblems(detail.fields),
    retryAfterSeconds: Number.isNaN(retryAfter) ? null : retryAfter,
  });
}

export function networkError(cause: unknown): ApiError {
  return new ApiError({
    kind: 'network',
    status: 0,
    code: 'network',
    message: fallbackMessage('network'),
    retryable: true,
    cause,
  });
}

function fallbackMessage(kind: ApiErrorKind): string {
  switch (kind) {
    case 'not_signed_in':
      return 'Sign in to use this.';
    case 'forbidden':
      return 'You do not have access to this.';
    case 'not_found':
      return 'This could not be found. It may have been moved or deleted.';
    case 'conflict':
      return 'This changed while you were working. Reload and try again.';
    case 'invalid':
      return 'Some of the details are missing or not valid.';
    case 'too_large':
      return 'That is too large to send.';
    case 'rate_limited':
      return 'Too many attempts. Wait a moment and try again.';
    case 'unavailable':
      return 'ThinkTrace is not available right now. Try again in a minute.';
    case 'server':
      return 'Something went wrong on our side. Try again.';
    case 'network':
      return 'Could not reach ThinkTrace. Check your connection and try again.';
  }
}

/** The text to show a person for any error: the API's own message when there is one. */
export function messageFor(error: unknown): string {
  if (isApiError(error)) return error.message;
  return fallbackMessage('server');
}
