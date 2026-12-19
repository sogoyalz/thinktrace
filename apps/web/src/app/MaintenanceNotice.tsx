/** Says on every page that the site is closed for maintenance, when it is. */
import { useSession } from '../features/auth/session.ts';
import { useSiteFlags } from '../features/auth/siteFlags.ts';

export function MaintenanceNotice() {
  const on = useSiteFlags().data?.maintenance === true;
  const { user } = useSession();
  return (
    <div role="status">
      {on && (
        <p className="mb-6 rounded-panel bg-warn-soft p-4">
          {user?.role === 'admin'
            ? 'Maintenance mode is on. Only admins can use the site.'
            : 'ThinkTrace is closed for maintenance. Come back a little later: your saved work is safe.'}
        </p>
      )}
    </div>
  );
}
