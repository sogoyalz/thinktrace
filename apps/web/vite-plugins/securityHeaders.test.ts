import { describe, expect, it } from 'vitest';
import { SAME_ORIGIN } from '../src/lib/apiAddress.ts';
import {
  headersFile,
  headersFor,
  isWorkerScript,
  originOf,
  pagePolicy,
  workerPolicy,
} from './securityHeaders.ts';

const SITE = { api: 'https://api.thinktrace.example/', media: ['https://files.example/bucket'] };

function directive(policy: string, name: string): string[] {
  const found = policy.split('; ').filter((part) => part.startsWith(`${name} `));
  expect(found).toHaveLength(1);
  return (found[0] ?? '').split(' ').slice(1);
}

describe('security headers', () => {
  it('lets pages talk to this site and the API, and to nothing else', () => {
    const policy = pagePolicy(SITE);
    expect(directive(policy, 'default-src')).toEqual(["'none'"]);
    expect(directive(policy, 'script-src')).toEqual(["'self'"]);
    expect(directive(policy, 'connect-src')).toEqual(["'self'", 'https://api.thinktrace.example']);
    expect(directive(policy, 'media-src')).toEqual([
      "'self'",
      'blob:',
      'https://api.thinktrace.example',
      'https://files.example',
    ]);
    expect(directive(policy, 'frame-ancestors')).toEqual(["'none'"]);
    expect(policy).not.toMatch(/\*|unsafe-eval|https?:(?!\/\/)/);
  });

  it('lets workers run Python and talk to this site only', () => {
    const policy = workerPolicy();
    expect(directive(policy, 'script-src')).toEqual(["'self'", "'wasm-unsafe-eval'"]);
    expect(directive(policy, 'connect-src')).toEqual(["'self'"]);
    expect(policy).not.toContain('http');
    expect(policy).not.toContain("'unsafe-");
  });

  it('names no other site when the API has the same address', () => {
    const policy = pagePolicy({ api: SAME_ORIGIN, media: ['https://files.example'] });
    expect(directive(policy, 'connect-src')).toEqual(["'self'"]);
    expect(directive(policy, 'media-src')).toEqual(["'self'", 'blob:', 'https://files.example']);
    expect(headersFor('/', { api: SAME_ORIGIN })).toHaveProperty('Strict-Transport-Security');
  });

  it('names the one socket that development needs, never every socket', () => {
    const policy = pagePolicy({ ...SITE, development: true, devHost: '127.0.0.1:5173' });
    expect(directive(policy, 'connect-src')).toEqual([
      "'self'",
      'https://api.thinktrace.example',
      'ws://127.0.0.1:5173',
    ]);
  });

  it('knows a worker script in development and in the build', () => {
    expect(isWorkerScript('/src/lib/runner/worker.ts?worker_file&type=module')).toBe(true);
    expect(isWorkerScript('/workers/worker-abc.js')).toBe(true);
    expect(isWorkerScript('/assets/index-abc.js')).toBe(false);
    expect(isWorkerScript('/practice?from=/workers/x')).toBe(false);
    expect(headersFor('/workers/a.js', SITE)['Content-Security-Policy']).toBe(workerPolicy());
    expect(headersFor('/', SITE)['Content-Security-Policy']).toBe(pagePolicy(SITE));
  });

  it('allows the microphone here only, and asks for https only where the site has it', () => {
    const headers = headersFor('/', SITE);
    expect(headers['Permissions-Policy']).toContain('microphone=(self)');
    expect(headers['Permissions-Policy']).toContain('camera=()');
    expect(headers['X-Frame-Options']).toBe('DENY');
    expect(headers['X-Content-Type-Options']).toBe('nosniff');
    expect(headers['Strict-Transport-Security']).toMatch(/^max-age=31536000/);
    expect(headersFor('/', { api: 'http://127.0.0.1:8765' })).not.toHaveProperty(
      'Strict-Transport-Security',
    );
  });

  it('writes one policy for each kind of file for the host', () => {
    const [pages, workers] = headersFile(SITE).split('\n\n');
    expect(pages).toMatch(/^\/\*\n/);
    expect(pages).toContain(`Content-Security-Policy: ${pagePolicy(SITE)}`);
    expect(workers).toBe(
      `/workers/*\n  ! Content-Security-Policy\n  Content-Security-Policy: ${workerPolicy()}`,
    );
  });

  it('lets browsers keep only files whose name changes with their content', () => {
    const [pages, , ...rest] = headersFile(SITE).trim().split('\n\n');
    expect(pages).not.toContain('Cache-Control');
    expect(rest).toEqual([
      '/assets/*\n  Cache-Control: public, max-age=31536000, immutable',
      '/workers/*\n  Cache-Control: public, max-age=31536000, immutable',
    ]);
  });

  it('keeps staging out of search engines, and nothing else', () => {
    expect(headersFile({ ...SITE, hidden: true })).toContain('  X-Robots-Tag: noindex, nofollow\n');
    expect(headersFile(SITE)).not.toContain('X-Robots-Tag');
  });

  it('keeps every line short enough for the host, which ignores longer ones', () => {
    const lines = headersFile({ ...SITE, hidden: true }).split('\n');
    expect(Math.max(...lines.map((line) => line.length))).toBeLessThan(2000);
  });

  it.each(['', '*', 'https://*.example.com', 'api.example.com', 'javascript:alert(1)'])(
    'refuses %j as an address',
    (value) => {
      expect(() => originOf(value)).toThrow('is not a web address');
    },
  );
});
