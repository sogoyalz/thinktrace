import { Link } from 'react-router';
import { ShortcutsHelp } from './ShortcutsHelp.tsx';
import { ThemeSelect } from '../features/settings/ThemeSelect.tsx';

const LINKS = [
  { to: '/about', label: 'About' },
  { to: '/privacy', label: 'Privacy' },
  { to: '/terms', label: 'Terms' },
  { to: '/accessibility', label: 'Accessibility' },
  { to: '/status', label: 'System status' },
] as const;

const ITEM =
  'inline-flex min-h-11 items-center rounded-control px-2 text-sm text-graphite underline-offset-4 hover:text-ink hover:underline';

export function Footer() {
  return (
    <footer className="border-t border-rule bg-surface">
      <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-6 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <nav aria-label="Site">
          <ul className="flex flex-wrap gap-x-1 gap-y-1">
            {LINKS.map((link) => (
              <li key={link.to}>
                <Link to={link.to} className={ITEM}>
                  {link.label}
                </Link>
              </li>
            ))}
            <li>
              <ShortcutsHelp className={ITEM} />
            </li>
          </ul>
        </nav>
        <ThemeSelect />
      </div>
    </footer>
  );
}
