import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { routes } from '../../app/routes.ts';
import type { StoredRecording } from '../../lib/recorder/store.ts';
import { deviceRecordings } from '../../lib/recorder/store.ts';
import { useToasts } from '../../stores/toasts.ts';
import { LEARNER, SETTINGS, apiError, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { loadPages } from '../../test/pages.ts';
import { renderRoutes } from '../../test/render.tsx';
import { readNote, writeNote } from '../learn/exerciseNotes.ts';
import { browserDrafts } from '../practice/recorder/drafts.ts';
import { deviceOutbox } from '../practice/recorder/outbox.ts';
import type { components } from '../../lib/api/schema.ts';
import { describeBrowser } from './describeBrowser.ts';
import { keepUtc, keepsUtc } from '../settings/zone.ts';
import { clearDeviceData, findOnlyHere } from './deviceData.ts';
import { describeOnlyHere } from './onlyHere.ts';

await loadPages(routes);

const OTHER = '00000000-0000-4000-8000-000000000009';
const SIGN_INS: components['schemas']['SignInOut'][] = [
  {
    id: 'a0000000-0000-4000-8000-000000000001',
    current: true,
    user_agent:
      'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:140.0) Gecko/20100101 Firefox/140.0',
    created_at: '2026-12-18T10:00:00Z',
    last_seen_at: '2026-12-19T10:00:00Z',
  },
  {
    id: 'a0000000-0000-4000-8000-000000000002',
    current: false,
    user_agent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140.0 Safari/537.36',
    created_at: '2026-12-10T10:00:00Z',
    last_seen_at: '2026-12-11T10:00:00Z',
  },
];

function copy(changes: Partial<components['schemas']['ExportOut']>) {
  return {
    id: 'b0000000-0000-4000-8000-000000000001',
    status: 'ready',
    include_audio: true,
    bytes: 3 * 1024 * 1024,
    created_at: '2026-12-19T09:00:00Z',
    expires_at: '2026-12-20T09:00:00Z',
    ...changes,
  } satisfies components['schemas']['ExportOut'];
}

function accountApi(extra: Parameters<typeof signedInAs>[1] = {}) {
  return signedInAs(LEARNER, {
    'GET /api/v1/me/consents': () => Response.json([]),
    'GET /api/v1/me/recordings/usage': () =>
      Response.json({ recordings: 0, used_bytes: 0, limit_bytes: 1 }),
    'GET /api/v1/me/exports': () => Response.json([]),
    'GET /api/v1/me/sessions': () => Response.json(SIGN_INS),
    'PATCH /api/v1/me/settings': async (request) =>
      Response.json({ ...SETTINGS, ...((await request.json()) as object) }),
    ...extra,
  });
}

function sent(api: ReturnType<typeof signedInAs>, method: string, path: string) {
  return api.calls.filter((call) => call.method === method && call.path === `/api/v1${path}`);
}

function event(session: string, seq = 1) {
  return {
    session_id: session,
    seq,
    event: { type: 'hint.revealed', t_ms: 10, payload: { hint_id: 'h1' } },
  } as unknown as Parameters<Awaited<ReturnType<typeof deviceOutbox>>['add']>[0];
}

function recording(id: string, user_id: string): StoredRecording {
  return {
    id,
    user_id,
    mime: 'audio/webm',
    segment_no: 1,
    session_id: null,
    attempt_id: null,
    draft_key: 'question.q1',
    chunks: 1,
    closed: true,
    started: false,
    duration_ms: 1000,
    created_ms: Date.now(),
  };
}

beforeEach(async () => {
  await (await deviceOutbox()).clearAllBut([]);
  const store = await deviceRecordings();
  for (const user of [LEARNER.id, OTHER]) {
    for (const item of await store.list(user)) await store.remove(item.id);
  }
});

describe('what an account leaves in this browser', () => {
  async function fill() {
    writeNote(LEARNER.id, 'chapter.loop', 'mine');
    writeNote(LEARNER.id, 'question.q1', 'mine');
    writeNote(OTHER, 'question.q1', 'theirs');
    const outbox = await deviceOutbox();
    await outbox.add(event('s-mine'), 1, LEARNER.id);
    await outbox.add(event('s-theirs'), 1, OTHER);
    browserDrafts.write('s-draft', { code: { source: 'x', base: 1 } });
    browserDrafts.write('s-time-only', { t_ms: 5 });
    browserDrafts.write('s-theirs', { code: { source: 'y', base: 1 } });
    const store = await deviceRecordings();
    await store.add(recording('r-mine', LEARNER.id));
    await store.add(recording('r-theirs', OTHER));
  }

  it('counts only what would be lost, and only this account’s', async () => {
    await fill();
    expect(await findOnlyHere(LEARNER.id, 0)).toEqual({
      exercises: 1,
      answers: 1,
      sessions: 2,
      recordings: 1,
    });
  });

  it('clears all of it and leaves other people’s work alone', async () => {
    await fill();
    keepUtc(LEARNER.id);
    keepUtc(OTHER);
    await clearDeviceData(LEARNER.id);
    expect(keepsUtc(LEARNER.id)).toBe(false);
    expect(keepsUtc(OTHER)).toBe(true);
    expect(describeOnlyHere(await findOnlyHere(LEARNER.id, 0))).toEqual([]);
    expect(browserDrafts.list(true)).toEqual(['s-theirs']);
    expect(readNote(OTHER, 'question.q1')).toBe('theirs');
    expect(await (await deviceOutbox()).pending('s-theirs')).toHaveLength(1);
    expect(await (await deviceRecordings()).list(OTHER)).toHaveLength(1);
  });

  it('waits a moment for work that is on its way', async () => {
    const outbox = await deviceOutbox();
    await outbox.add(event('s-mine'), 1, LEARNER.id);
    const looking = findOnlyHere(LEARNER.id, 30);
    await outbox.remove('s-mine', [1]);
    expect((await looking).sessions).toBe(0);
  });
});

describe('signing out', () => {
  async function pressSignOut() {
    const user = userEvent.setup();
    const view = renderRoutes(routes, '/learn');
    await user.click(await screen.findByRole('button', { name: 'Account menu for Asha' }));
    await user.click(screen.getByRole('button', { name: 'Sign out' }));
    return { user, ...view };
  }
  const signOut = { 'POST /api/v1/auth/logout': () => new Response(null, { status: 204 }) };

  it('asks first when an answer is only in this browser, and can stay signed in', async () => {
    writeNote(LEARNER.id, 'question.q1', 'mine');
    const api = accountApi(signOut);
    const { user } = await pressSignOut();
    const dialog = await screen.findByRole('dialog', {
      name: 'Some of your work is only in this browser',
    });
    expect(within(dialog).getByText('One answer you have not saved')).toBeVisible();
    expect(await axeViolations(dialog)).toEqual([]);
    await user.click(within(dialog).getByRole('button', { name: 'Stay signed in' }));
    expect(sent(api, 'POST', '/auth/logout')).toEqual([]);
    expect(readNote(LEARNER.id, 'question.q1')).toBe('mine');
  });

  it.each([
    ['Keep it here and sign out', 'mine'],
    ['Delete it and sign out', ''],
  ])('%s does that', async (button, left) => {
    writeNote(LEARNER.id, 'question.q1', 'mine');
    const api = accountApi(signOut);
    const { user } = await pressSignOut();
    await user.click(await screen.findByRole('button', { name: button }));
    await waitFor(() => {
      expect(sent(api, 'POST', '/auth/logout')).toHaveLength(1);
    });
    await waitFor(() => {
      expect(readNote(LEARNER.id, 'question.q1')).toBe(left);
    });
  });

  it('keeps the learner signed in, and their work, when the server was not reached', async () => {
    writeNote(LEARNER.id, 'question.q1', 'mine');
    const api = accountApi({
      'POST /api/v1/auth/logout': () => apiError(503, 'unavailable', 'Try again in a moment.'),
    });
    const { user } = await pressSignOut();
    await user.click(await screen.findByRole('button', { name: 'Delete it and sign out' }));
    await waitFor(() => {
      expect(useToasts.getState().toasts.map((t) => t.message)).toEqual([
        'Signing out did not work, so you are still signed in here. Check your connection and try again.',
      ]);
    });
    expect(sent(api, 'POST', '/auth/logout')).toHaveLength(1);
    expect(screen.getByRole('button', { name: 'Account menu for Asha' })).toBeVisible();
    expect(readNote(LEARNER.id, 'question.q1')).toBe('mine');
  });
});

describe('account cards in Settings', () => {
  it('deletes what was asked, when the sign-in had ended before signing out everywhere', async () => {
    writeNote(LEARNER.id, 'question.q1', 'mine');
    accountApi({
      'POST /api/v1/me/sessions/sign-out': () => apiError(401, 'not_signed_in', 'Sign in.'),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/settings');
    await user.click(await screen.findByRole('button', { name: 'Sign out everywhere' }));
    await user.click(await screen.findByRole('button', { name: 'Delete it and sign out' }));
    await waitFor(() => {
      expect(useToasts.getState().toasts.map((t) => t.message)).toEqual([
        'You were signed out here already, so your other devices may still be signed in. Sign in and try again.',
      ]);
    });
    await waitFor(() => {
      expect(readNote(LEARNER.id, 'question.q1')).toBe('');
    });
    expect(await screen.findByRole('link', { name: 'Sign in' })).toBeVisible();
  });

  it('lists sign-ins and ends one', async () => {
    const api = accountApi({
      [`DELETE /api/v1/me/sessions/${SIGN_INS[1]?.id ?? ''}`]: () =>
        new Response(null, { status: 204 }),
    });
    const user = userEvent.setup();
    const { container } = renderRoutes(routes, '/settings');
    expect(await screen.findByText('Firefox on a Mac')).toBeVisible();
    expect(screen.getByText('This browser')).toBeVisible();
    await screen.findByRole('button', { name: 'Make a copy' });
    expect(await axeViolations(container)).toEqual([]);
    await user.click(screen.getByRole('button', { name: 'Sign out of Chrome on Windows' }));
    await waitFor(() => {
      expect(useToasts.getState().toasts.map((t) => t.message)).toEqual([
        'Signed out of Chrome on Windows.',
      ]);
    });
    expect(sent(api, 'GET', '/me/sessions').length).toBeGreaterThan(1);
  });

  it.each([
    ['Sign out everywhere else', true],
    ['Sign out everywhere', false],
  ])('%s', async (name, keep) => {
    const api = accountApi({
      'POST /api/v1/me/sessions/sign-out': () => Response.json({ signed_out: 1 }),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/settings');
    await user.click(await screen.findByRole('button', { name }));
    await waitFor(() => {
      expect(
        sent(api, 'POST', '/me/sessions/sign-out').map((call) => JSON.parse(call.body) as unknown),
      ).toEqual([{ keep_this_one: keep }]);
    });
  });

  it('makes a copy, with or without sound, and offers it when it is ready', async () => {
    let state = [] as ReturnType<typeof copy>[];
    const api = accountApi({
      'GET /api/v1/me/exports': () => Response.json(state),
      'POST /api/v1/me/export': () => {
        state = [copy({ include_audio: false })];
        return Response.json(copy({ status: 'queued', bytes: null }), { status: 202 });
      },
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/settings');
    await user.click(
      await screen.findByRole('checkbox', { name: 'Include the sound of my recordings' }),
    );
    await user.click(screen.getByRole('button', { name: 'Make a copy' }));
    expect(await screen.findByRole('link', { name: 'Download your copy' })).toHaveAttribute(
      'href',
      expect.stringContaining(`/api/v1/me/exports/${copy({}).id}/download`),
    );
    expect(screen.getByText(/is ready \(3 MB, without recordings\)/)).toBeVisible();
    expect(sent(api, 'POST', '/me/export')[0]?.body).toBe('{"include_audio":false}');
  });

  it('says when a copy is being made and when it failed', async () => {
    let status: 'running' | 'failed' = 'running';
    accountApi({ 'GET /api/v1/me/exports': () => Response.json([copy({ status })]) });
    const { client } = renderRoutes(routes, '/settings');
    expect(await screen.findByText(/Making your copy/)).toBeVisible();
    status = 'failed';
    await client.invalidateQueries({ queryKey: ['me', 'exports'] });
    expect(await screen.findByText(/Your copy could not be made/)).toBeVisible();
    expect(screen.queryByRole('link', { name: 'Download your copy' })).not.toBeInTheDocument();
  });

  it('asks before a shorter time deletes recordings, but not before a longer one', async () => {
    const api = accountApi();
    const user = userEvent.setup();
    renderRoutes(routes, '/settings');
    const choice = await screen.findByRole('combobox', { name: 'Keep recordings for' });
    await user.selectOptions(choice, '90 days');
    expect(sent(api, 'PATCH', '/me/settings')).toEqual([]);
    await user.click(await screen.findByRole('button', { name: 'Cancel' }));
    expect(choice).toHaveValue('0');
    await user.selectOptions(choice, '90 days');
    await user.click(await screen.findByRole('button', { name: 'Delete older recordings' }));
    await waitFor(() => {
      expect(choice).toHaveValue('90');
    });
    await user.selectOptions(choice, 'One year');
    await waitFor(() => {
      expect(sent(api, 'PATCH', '/me/settings').map((call) => call.body)).toEqual([
        '{"recording_retention_days":90}',
        '{"recording_retention_days":365}',
      ]);
    });
  });

  it('changes the name everywhere at once', async () => {
    const api = accountApi({
      'PATCH /api/v1/me/profile': () => Response.json({ ...LEARNER, display_name: 'Asha Rao' }),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/settings');
    await user.click(await screen.findByRole('button', { name: 'Change your name' }));
    const dialog = await screen.findByRole('dialog', { name: 'Change your name' });
    const name = within(dialog).getByLabelText('Your name');
    expect(name).toHaveValue('Asha');
    await user.clear(name);
    await user.click(within(dialog).getByRole('button', { name: 'Save name' }));
    expect(await within(dialog).findByText('Enter a name.')).toBeVisible();
    await user.type(name, ' Asha Rao ');
    await user.click(within(dialog).getByRole('button', { name: 'Save name' }));
    expect(
      await screen.findByRole('button', { name: 'Account menu for Asha Rao' }),
    ).toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(sent(api, 'PATCH', '/me/profile').map((call) => call.body)).toEqual([
      '{"display_name":"Asha Rao"}',
    ]);
  });

  it('asks for the password to change the address, and says where the link went', async () => {
    accountApi({
      'POST /api/v1/me/email': async (request) =>
        ((await request.json()) as { password: string }).password === 'right'
          ? Response.json({ message: 'On its way.' }, { status: 202 })
          : apiError(403, 'wrong_password', 'The password is not right.'),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/settings');
    await user.click(await screen.findByRole('button', { name: 'Change your e-mail' }));
    const dialog = await screen.findByRole('dialog', { name: 'Change your e-mail address' });
    expect(await axeViolations(dialog)).toEqual([]);
    const send = within(dialog).getByRole('button', { name: 'Send the link' });
    await user.click(send);
    expect(within(dialog).getByText(/Enter an e-mail address/)).toBeVisible();
    expect(within(dialog).getByText('Enter your password.')).toBeVisible();
    await user.type(within(dialog).getByLabelText('New e-mail address'), 'new@example.test');
    const password = within(dialog).getByLabelText('Your password');
    await user.type(password, 'wrong');
    await user.click(send);
    expect(await within(dialog).findByText('The password is not right.')).toBeVisible();
    await user.clear(password);
    await user.type(password, 'right');
    await user.click(send);
    expect(await screen.findByText('new@example.test')).toBeVisible();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    // Nothing has changed yet.
    expect(within(screen.getByRole('main')).getByText('learner@example.test')).toBeVisible();
  });

  it('ends on the front page, not the sign-in page, after signing out here', async () => {
    let signedIn = true;
    accountApi({
      'GET /api/v1/auth/me': () =>
        signedIn ? Response.json(LEARNER) : apiError(401, 'not_signed_in', 'Sign in.'),
      'POST /api/v1/auth/logout': () => {
        signedIn = false;
        return new Response(null, { status: 204 });
      },
    });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/settings');
    const visited: string[] = [];
    router.subscribe((state) => visited.push(state.location.pathname));
    await user.click(await screen.findByRole('button', { name: 'Account menu for Asha' }));
    await user.click(await screen.findByRole('button', { name: 'Sign out' }));
    expect(await screen.findByRole('link', { name: 'Sign in' })).toBeVisible();
    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/');
    });
    expect(visited).not.toContain('/login');
  });

  it('deletes the account only with the password, and clears this browser', async () => {
    writeNote(LEARNER.id, 'chapter.loop', 'mine');
    const api = accountApi({
      'DELETE /api/v1/me': async (request) =>
        ((await request.json()) as { password: string }).password === 'right'
          ? new Response(null, { status: 204 })
          : apiError(403, 'wrong_password', 'That password is not right.'),
    });
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, '/settings');
    await user.click(await screen.findByRole('button', { name: 'Delete your account' }));
    const dialog = await screen.findByRole('dialog', { name: 'Delete your account?' });
    expect(await axeViolations(dialog)).toEqual([]);
    const confirm = within(dialog).getByRole('button', { name: 'Delete everything' });
    await user.click(confirm);
    expect(sent(api, 'DELETE', '/me')).toEqual([]);
    const password = within(dialog).getByLabelText('Your password');
    await user.type(password, 'wrong');
    await user.click(confirm);
    expect(await within(dialog).findByText('That password is not right.')).toBeVisible();
    expect(readNote(LEARNER.id, 'chapter.loop')).toBe('mine');
    await user.clear(password);
    await user.type(password, 'right');
    await user.click(confirm);
    await waitFor(() => {
      expect(router.state.location.pathname).toBe('/');
    });
    expect(readNote(LEARNER.id, 'chapter.loop')).toBe('');
    expect(await screen.findByRole('link', { name: 'Sign in' })).toBeVisible();
  });
});

describe('describeBrowser', () => {
  it.each([
    [
      'Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) Version/19.0 Safari/604.1',
      'Safari on an iPhone',
    ],
    ['Mozilla/5.0 (Windows NT 10.0) Chrome/140.0 Safari/537.36 Edg/140.0', 'Edge on Windows'],
    ['Mozilla/5.0 (Linux; Android 16) Chrome/140.0 Mobile Safari/537.36', 'Chrome on Android'],
    ['curl/8.0', 'An unknown browser'],
    [null, 'An unknown browser'],
  ])('%s', (userAgent, name) => {
    expect(describeBrowser(userAgent)).toBe(name);
  });
});
