/** The frame around every admin page: links to the others beside or above the page itself. */
import { NavLink, Outlet } from 'react-router';
import { cx } from '../../lib/cx.ts';
import { SecondStepGate } from '../secondStep/SecondStepGate.tsx';

const LINKS = [
  ['/admin', 'Overview'],
  ['/admin/clips', 'Audio clips'],
  ['/admin/clip-reports', 'Clip reports'],
  ['/admin/disputes', 'Disputes'],
  ['/admin/users', 'Users'],
  ['/admin/sessions', 'Practice'],
  ['/admin/content', 'Content'],
  ['/admin/budget', 'Audio budget'],
  ['/admin/jobs', 'Jobs'],
  ['/admin/flags', 'Switches'],
  ['/admin/audit', 'Audit log'],
] as const;

export function AdminLayout() {
  return (
    <SecondStepGate>
      <AdminFrame />
    </SecondStepGate>
  );
}

function AdminFrame() {
  return (
    <div className="flex flex-col gap-6 lg:flex-row lg:gap-10">
      <nav aria-label="Admin" className="lg:w-40 lg:shrink-0">
        <ul className="flex flex-wrap gap-1 border-b border-rule pb-3 lg:sticky lg:top-4 lg:flex-col lg:border-b-0 lg:pb-0">
          {LINKS.map(([to, label]) => (
            <li key={to}>
              <NavLink
                to={to}
                end={to === '/admin'}
                className={({ isActive }) =>
                  cx(
                    'flex min-h-11 items-center rounded-control px-3 font-semibold',
                    isActive ? 'bg-pen-soft text-pen' : 'text-ink hover:bg-sunken',
                  )
                }
              >
                {label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <div className="flex min-w-0 flex-1 flex-col gap-6">
        <Outlet />
      </div>
    </div>
  );
}
