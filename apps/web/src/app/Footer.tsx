import type { ReactNode } from 'react';
import { Link } from 'react-router';
import { ShortcutsHelp } from './ShortcutsHelp.tsx';
import { LogoMark } from './Logo.tsx';
import { ThemeSelect } from '../features/settings/ThemeSelect.tsx';
import { SITE } from '../lib/siteFacts.ts';

const PRACTISE = [
  { to: '/learn', label: 'Learn' },
  { to: '/practice', label: 'Practice' },
  { to: '/questions', label: 'Questions' },
  { to: '/drills', label: 'Drills' },
  { to: '/demos', label: 'Replay library' },
] as const;
const ABOUT = [
  { to: '/guide', label: 'Internship guide' },
  { to: '/faq', label: 'Common questions' },
  { to: '/about', label: 'About' },
  { to: '/accessibility', label: 'Accessibility' },
  { to: '/status', label: 'System status' },
] as const;
const LEGAL = [
  { to: '/privacy', label: 'Privacy' },
  { to: '/terms', label: 'Terms' },
] as const;

interface SiteLink {
  readonly to: string;
  readonly label: string;
}

const ITEM =
  'inline-flex min-h-11 items-center rounded-control text-sm text-graphite underline-offset-4 hover:text-ink hover:underline sm:min-h-9';

function Column({
  title,
  links,
  children,
}: {
  readonly title: string;
  readonly links: readonly SiteLink[];
  readonly children?: ReactNode;
}) {
  return (
    <div className="flex flex-col gap-1">
      <h2 className="text-sm">{title}</h2>
      <ul>
        {links.map((link) => (
          <li key={link.to}>
            <Link to={link.to} className={ITEM}>
              {link.label}
            </Link>
          </li>
        ))}
        {children !== undefined && <li>{children}</li>}
      </ul>
    </div>
  );
}

/** Who runs the site, as at the foot of any printed page. */
function Owner() {
  return SITE.operator === null ? null : (
    <p className="text-sm text-graphite">
      © {new Date().getFullYear()} {SITE.operator}. An independent student project.
    </p>
  );
}

/**
 * The foot of every page: one line under the pages people work on, and every part of the site under
 * the front page and the account forms.
 */
export function Footer({ full = false }: { readonly full?: boolean }) {
  if (full) {
    return (
      <footer className="border-t border-rule bg-rail">
        <div className="mx-auto flex max-w-6xl flex-col gap-8 px-4 pt-10 pb-6 sm:px-6">
          <div className="flex flex-col gap-x-16 gap-y-8 lg:flex-row lg:justify-between">
            <div className="flex max-w-xs flex-col gap-2">
              <p className="flex items-center gap-2 font-semibold">
                <LogoMark size={24} />
                ThinkTrace
              </p>
              <p className="text-sm text-graphite">
                Practice for explaining your reasoning in technical interviews.
              </p>
            </div>
            <nav
              aria-label="Site"
              className="grid grid-cols-2 gap-x-12 gap-y-6 sm:grid-cols-3 lg:gap-x-20"
            >
              <Column title="Practise" links={PRACTISE} />
              <Column title="ThinkTrace" links={ABOUT}>
                <ShortcutsHelp className={ITEM} />
              </Column>
              <Column title="Legal" links={LEGAL} />
            </nav>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-3 border-t border-rule pt-4">
            <Owner />
            <ThemeSelect />
          </div>
        </div>
      </footer>
    );
  }
  return (
    <footer className="border-t border-rule">
      <div className="mx-auto flex max-w-6xl flex-col gap-x-8 gap-y-3 px-4 py-4 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between sm:px-6 xl:px-10">
        <nav aria-label="Site">
          <ul className="flex flex-wrap gap-x-5">
            {[...ABOUT, ...LEGAL].map((link) => (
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
