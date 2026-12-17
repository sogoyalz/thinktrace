import {
  ApiError,
  errorFromResponse,
  isApiError,
  kindForStatus,
  messageFor,
  networkError,
} from './errors.ts';

describe('kindForStatus', () => {
  it.each([
    [401, 'not_signed_in'],
    [403, 'forbidden'],
    [404, 'not_found'],
    [409, 'conflict'],
    [413, 'too_large'],
    [429, 'rate_limited'],
    [400, 'invalid'],
    [422, 'invalid'],
    [502, 'unavailable'],
    [503, 'unavailable'],
    [504, 'unavailable'],
    [500, 'server'],
    [418, 'server'],
  ] as const)('maps %i to %s', (status, kind) => {
    expect(kindForStatus(status)).toBe(kind);
  });
});

describe('errorFromResponse', () => {
  it('reads the API error shape', () => {
    const response = new Response(null, { status: 422 });
    const error = errorFromResponse(response, {
      error: {
        code: 'validation_failed',
        message: 'Check the highlighted fields.',
        retryable: false,
        request_id: 'req-1',
        fields: [{ location: 'body.email', message: 'Not an e-mail address.' }, { nonsense: true }],
      },
    });
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      kind: 'invalid',
      status: 422,
      code: 'validation_failed',
      message: 'Check the highlighted fields.',
      retryable: false,
      requestId: 'req-1',
      fields: [{ location: 'body.email', message: 'Not an e-mail address.' }],
    });
  });

  it('reads Retry-After on rate limits', () => {
    const response = new Response(null, { status: 429, headers: { 'Retry-After': '42' } });
    const error = errorFromResponse(response, {
      error: { code: 'rate_limited', message: 'Slow down.', retryable: true },
    });
    expect(error.retryAfterSeconds).toBe(42);
    expect(error.kind).toBe('rate_limited');
  });

  it('falls back to plain words when the body is not the API shape', () => {
    const response = new Response(null, { status: 503, headers: { 'X-Request-ID': 'req-proxy' } });
    const error = errorFromResponse(response, '<html>Bad gateway</html>');
    expect(error.kind).toBe('unavailable');
    expect(error.code).toBe('unavailable');
    expect(error.message).toBe('ThinkTrace is not available right now. Try again in a minute.');
    expect(error.retryable).toBe(true);
    expect(error.requestId).toBe('req-proxy');
    expect(error.fields).toEqual([]);
    expect(error.retryAfterSeconds).toBeNull();
  });

  it('does not retry client errors by default', () => {
    expect(errorFromResponse(new Response(null, { status: 404 }), null).retryable).toBe(false);
  });
});

describe('networkError and messageFor', () => {
  it('describes a request that never reached the API', () => {
    const error = networkError(new TypeError('Failed to fetch'));
    expect(error).toMatchObject({ kind: 'network', status: 0, retryable: true });
    expect(error.cause).toBeInstanceOf(TypeError);
    expect(messageFor(error)).toBe(
      'Could not reach ThinkTrace. Check your connection and try again.',
    );
  });

  it('never shows raw messages from other errors', () => {
    expect(messageFor(new Error('TypeError: x is undefined at line 3'))).toBe(
      'Something went wrong on our side. Try again.',
    );
    expect(isApiError(new Error('no'))).toBe(false);
  });
});
