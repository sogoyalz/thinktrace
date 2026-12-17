/**
 * Route wrappers. RequireAuth sends signed-out visitors to /login?next=<where they were going>;
 * RequireAdmin also needs the admin role and says so plainly when it is missing.
 */
import { Navigate, Outlet, useLocation } from 'react-router';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { ButtonLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { loginPath } from './paths.ts';
import { useSession } from './session.ts';

function useGate() {
  const session = useSession();
  const location = useLocation();
  const next = `${location.pathname}${location.search}${location.hash}`;
  return { ...session, next };
}

export function RequireAuth() {
  const { user, status, error, retry, next } = useGate();
  if (status === 'pending')
    return <Skeleton label="Checking that you are signed in" className="py-6" />;
  if (status === 'error')
    return <ErrorState title="We could not check your sign-in" error={error} onRetry={retry} />;
  if (user === null) return <Navigate to={loginPath(next)} replace />;
  return <Outlet />;
}

export function RequireAdmin() {
  const { user, status, error, retry, next } = useGate();
  if (status === 'pending')
    return <Skeleton label="Checking that you are signed in" className="py-6" />;
  if (status === 'error')
    return <ErrorState title="We could not check your sign-in" error={error} onRetry={retry} />;
  if (user === null) return <Navigate to={loginPath(next)} replace />;
  if (user.role !== 'admin') {
    return (
      <div className="flex max-w-prose flex-col items-start gap-4">
        <h1 className="text-3xl">Admins only</h1>
        <p>
          This part of ThinkTrace is for the people who run it. Your account does not have admin
          access.
        </p>
        <ButtonLink to="/dashboard" variant="secondary">
          Go to your dashboard
        </ButtonLink>
      </div>
    );
  }
  return <Outlet />;
}
