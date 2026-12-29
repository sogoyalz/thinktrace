import { useMutation, useQuery } from '@tanstack/react-query';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Outlet } from 'react-router';
import { createQueryClient } from '../../app/queryClient.ts';
import { api, call } from '../../lib/api/client.ts';
import { ADMIN, LEARNER, apiError, mockApi, signedInAs } from '../../test/api.ts';
import { renderRoutes } from '../../test/render.tsx';
import { RequireAdmin, RequireAuth } from './guards.tsx';

function LoginProbe() {
  return <h1>Sign in page</h1>;
}

const routes = [
  {
    path: '/',
    Component: () => <Outlet />,
    children: [
      { path: 'login', Component: LoginProbe },
      { Component: RequireAuth, children: [{ path: 'history', element: <h1>Your history</h1> }] },
      {
        path: 'admin',
        Component: RequireAdmin,
        children: [{ index: true, element: <h1>Admin overview</h1> }],
      },
    ],
  },
];

describe('RequireAuth', () => {
  it('sends signed-out visitors to sign in, remembering where they were going', async () => {
    signedInAs(null);
    const { router } = renderRoutes(routes, '/history?page=2');
    expect(await screen.findByRole('heading', { name: 'Sign in page' })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/login');
    expect(router.state.location.search).toBe('?next=%2Fhistory%3Fpage%3D2');
  });

  it('shows the page to a signed-in learner', async () => {
    signedInAs(LEARNER);
    renderRoutes(routes, '/history');
    expect(screen.getByRole('status')).toHaveTextContent('Checking that you are signed in');
    expect(await screen.findByRole('heading', { name: 'Your history' })).toBeInTheDocument();
  });

  it('offers a retry when the sign-in check fails', async () => {
    let calls = 0;
    mockApi({
      'GET /api/v1/auth/me': () =>
        ++calls === 1 ? apiError(503, 'unavailable', 'Back soon.') : Response.json(LEARNER),
    });
    const user = userEvent.setup();
    renderRoutes(routes, '/history');
    expect(
      await screen.findByRole('heading', { name: 'We could not check your sign-in' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('alert')).toHaveTextContent('Back soon.');
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByRole('heading', { name: 'Your history' })).toBeInTheDocument();
  });

  it('treats a network failure as a failure, not as signed out', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'));
    const { router } = renderRoutes(routes, '/history');
    expect(await screen.findByText(/Could not reach ThinkTrace/)).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/history');
  });
});

describe('a sign-in that ends while a page is open', () => {
  function Lessons() {
    const lessons = useQuery({
      queryKey: ['lessons'],
      queryFn: () => call(api.GET('/api/v1/lessons')),
    });
    return <p>{lessons.isError ? 'could not be read' : 'lessons'}</p>;
  }

  function Work() {
    const save = useMutation({
      mutationFn: () => call(api.POST('/api/v1/auth/request-verification')),
    });
    return (
      <>
        <textarea aria-label="Answer" />
        <button
          type="button"
          onClick={() => {
            save.mutate();
          }}
        >
          Save
        </button>
        {save.isError && <p>not saved</p>}
      </>
    );
  }

  const pages = (page: React.ReactNode) => [
    { path: '/login', Component: LoginProbe },
    { Component: RequireAuth, children: [{ path: 'history', element: page }] },
  ];

  /** Signed in for the first question, and what `later` says for every one after it. */
  function signedInOnce(later: () => Response) {
    let asked = 0;
    mockApi({
      'GET /api/v1/auth/me': () => (++asked === 1 ? Response.json(LEARNER) : later()),
      'GET /api/v1/auth/csrf': () => Response.json({ csrf_token: 'token' }),
      'GET /api/v1/lessons': () => apiError(401, 'not_authenticated', 'Sign in to use this.'),
      'POST /api/v1/auth/request-verification': () => apiError(401, 'not_authenticated'),
    });
  }

  it('leads a page that cannot be read to sign in, and back to it', async () => {
    signedInOnce(() => apiError(401, 'not_authenticated'));
    const { router } = renderRoutes(pages(<Lessons />), '/history?page=2', createQueryClient());
    expect(await screen.findByRole('heading', { name: 'Sign in page' })).toBeInTheDocument();
    expect(router.state.location.search).toBe('?next=%2Fhistory%3Fpage%3D2');
  });

  it.each([
    ['the account is still signed in', () => Response.json(LEARNER)],
    ['nobody can say', () => apiError(500, 'internal')],
  ])('leaves the page alone when %s', async (_, later) => {
    signedInOnce(later);
    const { router } = renderRoutes(pages(<Lessons />), '/history', createQueryClient());
    expect(await screen.findByText('could not be read')).toBeInTheDocument();
    await new Promise((done) => setTimeout(done, 50));
    expect(router.state.location.pathname).toBe('/history');
    expect(screen.getByText('could not be read')).toBeInTheDocument();
  });

  it('keeps what a learner typed when saving it is refused', async () => {
    signedInOnce(() => apiError(401, 'not_authenticated'));
    const user = userEvent.setup();
    renderRoutes(pages(<Work />), '/history', createQueryClient());
    await user.type(await screen.findByRole('textbox', { name: 'Answer' }), 'my words');
    await user.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('not saved')).toBeInTheDocument();
    expect(screen.getByRole('textbox', { name: 'Answer' })).toHaveValue('my words');
  });
});

describe('RequireAdmin', () => {
  it('lets admins in', async () => {
    signedInAs(ADMIN);
    renderRoutes(routes, '/admin');
    expect(await screen.findByRole('heading', { name: 'Admin overview' })).toBeInTheDocument();
  });

  it('tells learners plainly that it is for admins', async () => {
    signedInAs(LEARNER);
    renderRoutes(routes, '/admin');
    expect(await screen.findByRole('heading', { name: 'Admins only' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Admin overview' })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Go to your dashboard' })).toHaveAttribute(
      'href',
      '/dashboard',
    );
  });

  it('sends signed-out visitors to sign in', async () => {
    signedInAs(null);
    const { router } = renderRoutes(routes, '/admin');
    expect(await screen.findByRole('heading', { name: 'Sign in page' })).toBeInTheDocument();
    expect(router.state.location.search).toBe('?next=%2Fadmin');
  });
});
