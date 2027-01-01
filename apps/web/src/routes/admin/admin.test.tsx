import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { routes } from '../../app/routes.ts';
import type { Clip, Flag, Job, Overview, Release } from '../../features/admin/api.ts';
import { useToasts } from '../../stores/toasts.ts';
import { ADMIN, apiError, type Handler, HEALTH, LEARNER, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { loadPages } from '../../test/pages.ts';
import { renderRoutes } from '../../test/render.tsx';

await loadPages(routes);

const API = '/api/v1/admin';

const RELEASE: Release = {
  id: 'aaaaaaaa-0000-4000-8000-000000000001',
  status: 'active',
  git_commit: '1111111222',
  content_hash: 'h1',
  counts: { tables: { problems: 30, content_items: 890, audio_clips: 2282 } },
  imported_by: 'cli',
  created_at: '2026-12-17T10:00:00Z',
  activated_at: '2026-12-17T10:05:00Z',
};
const STAGED: Release = {
  ...RELEASE,
  id: 'aaaaaaaa-0000-4000-8000-000000000002',
  status: 'staged',
  git_commit: '3333333444',
  counts: { tables: { problems: 31, content_items: 880, audio_clips: 2282 } },
  activated_at: null,
};

const OVERVIEW: Overview = {
  users: 12,
  new_users: 3,
  active_users: 1,
  days: [
    { day: '2026-12-18', sessions: 2, attempts: 5 },
    { day: '2026-12-19', sessions: 0, attempts: 1 },
  ],
  failed_jobs: 2,
  waiting_jobs: 0,
  worker: 'ok',
  worker_seen_at: '2026-12-19T10:00:00Z',
  reported_clips: 1,
  open_disputes: 0,
  release: { id: RELEASE.id, git_commit: '1111111222', activated_at: RELEASE.activated_at },
  staged_releases: 0,
  server: {
    minutes: 60,
    answers: 1234,
    failed: 2,
    p50_ms: 8.4,
    p95_ms: 1019.2,
    slowest_ms: 2300,
    memory_mb: 126,
    memory_limit_mb: 512,
    storage: 'ok',
  },
};

function clip(id: string, extra: Partial<Clip> = {}): Clip {
  return {
    asset_id: id,
    group_id: 'os-numa',
    group_title: 'NUMA',
    category: 'knowledge',
    speaker_role: 'candidate',
    display_text: `The words of ${id}.`,
    duration_ms: 9000,
    has_audio: true,
    stt_status: 'REVIEW_REQUIRED',
    sha256: 'ab',
    review: { status: 'unheard', note: null, updated_at: null },
    open_reports: 0,
    needs_listening: true,
    ...extra,
  };
}

const JOB: Job = {
  id: 'job-1',
  kind: 'recording.finalize',
  status: 'failed',
  attempts: 3,
  max_attempts: 3,
  run_after: '2026-12-19T10:00:00Z',
  error_code: 'tool_missing',
  error_detail: 'ffmpeg is not installed on the server.',
  created_at: '2026-12-19T10:00:00Z',
  updated_at: '2026-12-19T10:00:00Z',
  can_retry: true,
  can_cancel: false,
};

const FLAGS: Flag[] = [
  { key: 'MAINTENANCE', enabled: false, value: null, changed_here: false, updated_at: null },
  { key: 'SIGNUP_MODE', enabled: true, value: 'open', changed_here: false, updated_at: null },
  { key: 'AUDIO_PUBLIC', enabled: false, value: null, changed_here: false, updated_at: null },
  { key: 'AUDIO_TESTERS', enabled: false, value: '', changed_here: false, updated_at: null },
  { key: 'TRANSCRIPTION', enabled: false, value: null, changed_here: false, updated_at: null },
];

const paged = (items: object[], extra: object = {}) =>
  Response.json({ items, page: 1, page_size: 20, total: items.length, ...extra });

const ANSWERS: Record<string, Handler> = {
  [`GET ${API}/overview`]: () => Response.json(OVERVIEW),
  [`GET ${API}/content/releases`]: () => Response.json([STAGED, RELEASE]),
  [`GET ${API}/content/releases/${RELEASE.id}/modules`]: () =>
    Response.json([{ id: 'os', kind: 'knowledge', title: 'Operating systems', item_count: 1 }]),
  [`GET ${API}/content/releases/${RELEASE.id}/items`]: () =>
    paged([
      {
        module_id: 'os',
        id: 'os-deadlock',
        kind: 'question',
        title: 'What is a deadlock?',
        level: null,
        problem_id: null,
        review_status: 'draft',
      },
    ]),
  [`GET ${API}/clips/filters`]: () =>
    Response.json({
      categories: ['knowledge'],
      speakers: ['candidate'],
      unheard: 2282,
      needs_listening: 2,
      retake_wanted: 0,
    }),
  [`GET ${API}/clips`]: () => paged([clip('clip-one'), clip('clip-two', { open_reports: 2 })]),
  [`GET ${API}/clip-reports`]: () =>
    paged([
      {
        asset_id: 'clip-one',
        group_title: 'NUMA',
        display_text: 'The words of clip-one.',
        status: 'open',
        reports: [
          { reason: 'wrong_word', note: 'Says "fist"', created_at: '2026-12-19T10:00:00Z' },
          { reason: 'quality', note: null, created_at: '2026-12-19T09:00:00Z' },
        ],
      },
    ]),
  [`GET ${API}/disputes`]: () =>
    paged([
      {
        finding_id: 'finding-1',
        criterion: 'Testing',
        level: 'partly',
        problem_title: 'Pair Sum',
        reason: 'I did test it.',
        status: 'open',
        updated_at: '2026-12-19T10:00:00Z',
      },
    ]),
  [`GET ${API}/budget`]: () =>
    Response.json({
      budget: {
        cap: 131000,
        used: 130918,
        reserve: 726,
        categories: { course: 9000, 'full-interview': 20000 },
        as_of: 'Current state (2026-12-18)',
        status: [{ item: 'Recordings', value: '2,282 of 2,282' }],
      },
    }),
  [`GET ${API}/users`]: () =>
    paged([
      { ...ADMIN, status: 'active' },
      { ...LEARNER, status: 'active', email_verified: false },
    ]),
  [`GET ${API}/sessions/stats`]: () =>
    Response.json({
      days: 30,
      by_day: OVERVIEW.days,
      modes: [{ mode: 'practice', started: 4, finished: 3, solved: 1, average_minutes: 22.5 }],
      modules: [{ module_id: 'os', title: 'Operating systems', attempts: 6, average_rating: null }],
      feedback: [
        {
          criterion_id: 'testing',
          name: 'Testing',
          not_observed: 2,
          found: 4,
          partly: 3,
          unchecked: 4,
          conflict: 1,
        },
      ],
    }),
  [`GET ${API}/jobs`]: () =>
    paged([JOB], { counts: { queued: 0, running: 0, done: 4, failed: 1, cancelled: 0 } }),
  [`GET ${API}/flags`]: () => Response.json(FLAGS),
  [`GET ${API}/audit`]: () =>
    paged([
      {
        id: 'entry-1',
        action: 'admin.clip_reviewed',
        actor_email: 'owner@example.test',
        target_type: 'audio_clip',
        target_id: 'clip-one',
        details: { from: 'unheard', to: 'ok' },
        created_at: '2026-12-19T10:00:00Z',
      },
    ]),
};

function open(path: string, extra: Record<string, Handler> = {}) {
  const mock = signedInAs(ADMIN, { ...ANSWERS, ...extra });
  return { mock, user: userEvent.setup(), ...renderRoutes(routes, path) };
}

const sent = (mock: ReturnType<typeof signedInAs>, method: string) =>
  mock.calls
    .filter((made) => made.method === method)
    .map((made) => ({
      path: made.path,
      body: made.body === '' ? null : (JSON.parse(made.body) as unknown),
    }));

beforeEach(() => {
  useToasts.getState().clear();
});

describe('admin pages', () => {
  it.each([
    ['/admin', 'Overview', '12 accounts'],
    ['/admin/content', 'Content', 'What is a deadlock?'],
    ['/admin/clips', 'Audio clips', 'The words of clip-one.'],
    ['/admin/clip-reports', 'Clip reports', 'Wrong or missing words'],
    ['/admin/disputes', 'Disputes', 'I did test it.'],
    ['/admin/budget', 'Audio budget', '130,918 of 131,000'],
    ['/admin/users', 'Users', LEARNER.email],
    ['/admin/sessions', 'Practice', '3 (75%)'],
    ['/admin/jobs', 'Jobs', 'tool_missing'],
    ['/admin/flags', 'Switches', 'Maintenance mode'],
    ['/admin/audit', 'Audit log', 'from unheard, to ok'],
  ])('%s shows its content, without accessibility problems', async (path, heading, text) => {
    const { container } = open(path);
    expect(await screen.findByRole('heading', { level: 1, name: heading })).toBeInTheDocument();
    expect((await screen.findAllByText(text, { exact: false })).length).toBeGreaterThan(0);
    expect(await axeViolations(container)).toEqual([]);
  });

  it('are closed to learners, who ask the admin API for nothing', async () => {
    const mock = signedInAs(LEARNER, ANSWERS);
    renderRoutes(routes, '/admin/users');
    expect(await screen.findByRole('heading', { name: 'Admins only' })).toBeInTheDocument();
    expect(mock.calls.filter((made) => made.path.startsWith(API))).toEqual([]);
  });

  it('say so when something does not load, and try again', async () => {
    let tries = 0;
    const { user } = open('/admin/budget', {
      [`GET ${API}/budget`]: () => {
        tries += 1;
        return tries === 1 ? apiError(500, 'internal_error') : Response.json({ budget: null });
      },
    });
    await user.click(await screen.findByRole('button', { name: 'Try again' }));
    expect(await screen.findByText('No budget numbers yet')).toBeInTheDocument();
  });
});

describe('overview', () => {
  it('lists only what needs attention, with links to it', async () => {
    open('/admin');
    expect(await screen.findByRole('link', { name: '2 failed jobs' })).toHaveAttribute(
      'href',
      '/admin/jobs?status=failed',
    );
    expect(screen.getByRole('link', { name: '1 reported clip' })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /dispute/ })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /Background jobs/ })).not.toBeInTheDocument();
  });

  it('shows how the server is doing, and says when files cannot be stored', async () => {
    open('/admin', {
      [`GET ${API}/overview`]: () =>
        Response.json({
          ...OVERVIEW,
          server: { ...OVERVIEW.server, storage: 'nearly full', memory_limit_mb: null },
        }),
    });
    expect(await screen.findByText('1,234 in the last 60 minutes, 2 failed')).toBeVisible();
    expect(screen.getByText('1,019 ms')).toBeVisible();
    expect(screen.getByText('126 MB')).toBeVisible();
    expect(screen.getByText(/File storage is nearly full/)).toBeVisible();
  });

  it('says when the worker has stopped', async () => {
    open('/admin', {
      [`GET ${API}/overview`]: () =>
        Response.json({ ...OVERVIEW, worker: 'stopped', worker_seen_at: null }),
    });
    expect(await screen.findByRole('link', { name: /Background jobs have stopped/ })).toBeVisible();
    expect(screen.getByText('not running')).toBeVisible();
  });
});

describe('clips', () => {
  it('opens on the clips to hear first and keeps a verdict with its note', async () => {
    const asked: string[] = [];
    const { mock, user } = open('/admin/clips', {
      [`GET ${API}/clips`]: (request) => {
        asked.push(new URL(request.url).search);
        return paged([clip('clip-one'), clip('clip-two')]);
      },
      [`PATCH ${API}/clips/clip-one`]: () =>
        Response.json(
          clip('clip-one', {
            review: {
              status: 'retake_wanted',
              note: 'Cut short',
              updated_at: '2026-12-19T10:00:00Z',
            },
          }),
        ),
    });
    const heading = await screen.findByRole('heading', { name: 'clip-one' });
    expect(asked[0]).toContain('needs_listening=true');
    const row = within(heading.closest('li') ?? document.body);
    await user.type(row.getByRole('textbox', { name: /Note/ }), 'Cut short');
    await user.click(row.getByRole('button', { name: /Wants a retake/ }));
    expect(await row.findByText('Retake wanted')).toBeInTheDocument();
    expect(sent(mock, 'PATCH')).toEqual([
      { path: `${API}/clips/clip-one`, body: { status: 'retake_wanted', note: 'Cut short' } },
    ]);
    // It stays in its place until a fresh list is asked for.
    expect(asked).toHaveLength(1);
    await user.click(screen.getByRole('button', { name: 'Load more clips' }));
    await waitFor(() => {
      expect(asked).toHaveLength(2);
    });
  });

  it('says when a verdict was not saved', async () => {
    const { user } = open('/admin/clips', {
      [`PATCH ${API}/clips/clip-one`]: () => apiError(500, 'internal_error', 'Try again.'),
    });
    await user.click(await screen.findByRole('button', { name: /Sounds right.*clip-one/ }));
    expect(await screen.findByText(/Not saved/)).toBeInTheDocument();
  });

  it('a search looks through every clip', async () => {
    const asked: string[] = [];
    open('/admin/clips?q=numa', {
      [`GET ${API}/clips`]: (request) => {
        asked.push(new URL(request.url).search);
        return paged([]);
      },
    });
    expect(await screen.findByText('No clips found')).toBeInTheDocument();
    expect(asked[0]).toContain('q=numa');
    expect(asked[0]).not.toContain('needs_listening');
  });
});

describe('changes', () => {
  it('resolve the reports about a clip', async () => {
    const { mock, user } = open('/admin/clip-reports', {
      [`PATCH ${API}/clip-reports/clip-one`]: () =>
        Response.json({ asset_id: 'clip-one', answered: 2 }),
    });
    await user.click(await screen.findByRole('button', { name: /^Resolve/ }));
    expect(await screen.findByText('Resolved 2 reports.')).toBeInTheDocument();
    expect(sent(mock, 'PATCH')[0]?.body).toEqual({ status: 'resolved' });
  });

  it('answer a dispute', async () => {
    const { mock, user } = open('/admin/disputes', {
      [`PATCH ${API}/disputes/finding-1`]: () => Response.json({}),
    });
    await user.click(await screen.findByRole('button', { name: /^Agree/ }));
    expect(await screen.findByText('Agreed with the learner.')).toBeInTheDocument();
    expect(sent(mock, 'PATCH')[0]?.body).toEqual({ status: 'accepted' });
  });

  it('suspend an account only after asking, and never one’s own', async () => {
    const { mock, user } = open('/admin/users', {
      [`PATCH ${API}/users/${LEARNER.id}`]: () =>
        Response.json({ ...LEARNER, status: 'suspended' }),
    });
    expect(await screen.findByText(/This is you/)).toBeInTheDocument();
    const suspend = screen.getAllByRole('button', { name: /^Suspend/ });
    expect(suspend).toHaveLength(1);
    await user.click(suspend[0] ?? document.body);
    const dialog = await screen.findByRole('dialog', { name: 'Suspend this account?' });
    expect(sent(mock, 'PATCH')).toEqual([]);
    await user.click(within(dialog).getByRole('button', { name: 'Suspend' }));
    await waitFor(() => {
      expect(sent(mock, 'PATCH')).toEqual([
        { path: `${API}/users/${LEARNER.id}`, body: { status: 'suspended' } },
      ]);
    });
  });

  it('send a new confirmation link', async () => {
    const { mock, user } = open('/admin/users', {
      [`POST ${API}/users/${LEARNER.id}/resend-verification`]: () =>
        Response.json({}, { status: 202 }),
    });
    await user.click(await screen.findByRole('button', { name: /Send a new confirmation link/ }));
    expect(await screen.findByText(`Sent a new link to ${LEARNER.email}.`)).toBeInTheDocument();
    expect(sent(mock, 'POST')).toHaveLength(1);
  });

  it('queue a failed job again', async () => {
    const { mock, user } = open('/admin/jobs', {
      [`POST ${API}/jobs/job-1/retry`]: () => Response.json({ ...JOB, status: 'queued' }),
    });
    await user.click(await screen.findByRole('button', { name: /^Try again/ }));
    expect(await screen.findByText('Queued again.')).toBeInTheDocument();
    expect(sent(mock, 'POST')[0]?.path).toBe(`${API}/jobs/job-1/retry`);
  });

  it('turn on maintenance mode after asking', async () => {
    const { mock, user } = open('/admin/flags', {
      [`PATCH ${API}/flags`]: () =>
        Response.json(FLAGS.map((f) => (f.key === 'MAINTENANCE' ? { ...f, enabled: true } : f))),
    });
    await user.click(await screen.findByRole('button', { name: 'Turn on Maintenance mode' }));
    const dialog = await screen.findByRole('dialog', { name: 'Turn on maintenance mode?' });
    await user.click(within(dialog).getByRole('button', { name: 'Yes, change it' }));
    expect(
      await screen.findByRole('button', { name: 'Turn off Maintenance mode' }),
    ).toBeInTheDocument();
    expect(sent(mock, 'PATCH')[0]?.body).toEqual({ key: 'MAINTENANCE', enabled: true });
  });

  it('do not show an old error beside another question', async () => {
    const { user } = open('/admin/flags', {
      [`PATCH ${API}/flags`]: () => apiError(503, 'unavailable', 'Try again in a moment.'),
    });
    await user.click(await screen.findByRole('button', { name: 'Turn on Maintenance mode' }));
    await user.click(screen.getByRole('button', { name: 'Yes, change it' }));
    const dialog = screen.getByRole('dialog');
    expect(await within(dialog).findByRole('alert')).toHaveTextContent('Try again in a moment.');
    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    await user.click(screen.getByRole('button', { name: 'Turn on Maintenance mode' }));
    expect(within(dialog).getByRole('button', { name: 'Yes, change it' })).toBeVisible();
    expect(within(dialog).queryByRole('alert')).not.toBeInTheDocument();
  });

  it('make a staged release active, with what changes in it', async () => {
    const { mock, user } = open('/admin/content', {
      [`POST ${API}/content/releases/${STAGED.id}/activate`]: () =>
        Response.json({ ...STAGED, status: 'active' }),
    });
    expect(
      await screen.findByText('Against the active release: problems +1, content items −10.'),
    ).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /^Make active/ }));
    const dialog = await screen.findByRole('dialog', { name: 'Make release 3333333 active?' });
    await user.click(within(dialog).getByRole('button', { name: 'Make active' }));
    expect(await screen.findByText('Release 3333333 is active.')).toBeInTheDocument();
    expect(sent(mock, 'POST')).toHaveLength(1);
  });
});

describe('maintenance notice', () => {
  it('tells a learner on any page that the site is closed', async () => {
    signedInAs(LEARNER, {
      'GET /health': () =>
        Response.json({ ...HEALTH, flags: { ...HEALTH.flags, maintenance: true } }),
    });
    renderRoutes(routes, '/about');
    expect(await screen.findByText(/closed for maintenance/)).toBeInTheDocument();
  });
});
