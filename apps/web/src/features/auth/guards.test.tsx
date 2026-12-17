import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Outlet } from 'react-router';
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
