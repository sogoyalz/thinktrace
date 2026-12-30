import { type ReactNode, useEffect, useId, useRef, useState } from 'react';
import { Link, useLocation, useMatch } from 'react-router';
import { Icon, type IconName } from '../components/ui/Icon.tsx';
import { ButtonLink } from '../components/ui/Link.tsx';
import { useLeave } from '../features/account/useLeave.tsx';
import { loginPath, signupPath } from '../features/auth/paths.ts';
import { useSession } from '../features/auth/session.ts';
import { useShell } from '../features/auth/shell.ts';
import { useLoadedSessionMode } from '../features/practice/api.ts';
import { cx } from '../lib/cx.ts';
import { useLayout } from './useRouteChrome.ts';
import { LogoMark } from './Logo.tsx';

interface NavItem {
  readonly to: string;
  readonly label: string;
  readonly icon: IconName;
  readonly signedInOnly?: boolean;
  /** Left out of the row for people who are signed in: the row is full without it. */
  readonly notInFullRow?: boolean;
}

const NAV: readonly NavItem[] = [
  { to: '/dashboard', label: 'Dashboard', icon: 'dashboard', signedInOnly: true },
  { to: '/plan', label: 'Plan', icon: 'calendar', signedInOnly: true },
  { to: '/learn', label: 'Learn', icon: 'book' },
  { to: '/practice', label: 'Practice', icon: 'code' },
  { to: '/simulator', label: 'Simulator', icon: 'people', signedInOnly: true },
  { to: '/questions', label: 'Questions', icon: 'question' },
  { to: '/drills', label: 'Drills', icon: 'target' },
  { to: '/history', label: 'History', icon: 'history', signedInOnly: true },
  { to: '/guide', label: 'Guide', icon: 'signpost', notInFullRow: true },
];

/** The address the menu goes by. A mock interview shares its address with practice sessions. */
function useOpenSection(): string {
  const { pathname } = useLocation();
  const sessionId = useMatch('/practice/session/:sessionId/*')?.params.sessionId;
  const mode = useLoadedSessionMode(sessionId ?? '');
  return mode === 'simulator' ? '/simulator' : pathname;
}

/** Where the links go: in a row, in the front page's shorter row, down the side of a wide window, or in the small-screen menu. */
type NavPlace = 'row' | 'narrow row' | 'side' | 'menu';

function NavLinks({ signedIn, place }: { readonly signedIn: boolean; readonly place: NavPlace }) {
  const section = useOpenSection();
  return (
    <ul
      className={cx(
        'flex',
        place === 'menu' ? 'flex-col gap-1' : 'items-center gap-0.5',
        place === 'side' && 'xl:flex-col xl:items-stretch xl:gap-0.5',
      )}
    >
      {NAV.filter((item) => signedIn || item.signedInOnly !== true).map((item) => {
        const isOpen = section === item.to || section.startsWith(`${item.to}/`);
        return (
          <li
            key={item.to}
            className={cx(
              item.notInFullRow === true &&
                signedIn &&
                place !== 'menu' &&
                (place === 'side' ? 'max-xl:hidden' : 'hidden'),
            )}
          >
            <Link
              to={item.to}
              aria-current={isOpen ? 'page' : undefined}
              className={cx(
                'flex min-h-11 items-center gap-2 rounded-control px-3 font-medium whitespace-nowrap no-underline transition-colors',
                place === 'side' && 'xl:min-h-10 xl:gap-3',
                place !== 'menu' && signedIn && 'max-xl:px-2',
                isOpen ? 'bg-pen-soft text-ink' : 'text-graphite hover:bg-sunken hover:text-ink',
              )}
            >
              <Icon
                name={item.icon}
                size={18}
                className={cx(
                  'shrink-0',
                  isOpen && 'text-pen',
                  // Eight links in a row leave no room for drawings on a small laptop.
                  place === 'row' && signedIn && 'hidden xl:block',
                  place === 'narrow row' && signedIn && 'hidden',
                  place === 'side' && signedIn && 'max-xl:hidden',
                )}
              />
              {item.label}
            </Link>
          </li>
        );
      })}
    </ul>
  );
}

/** A button that shows and hides a panel: closes on Escape, outside clicks and navigation. */
function Disclosure({
  label,
  buttonContent,
  align,
  compact = false,
  side = false,
  children,
}: {
  readonly label: string;
  readonly buttonContent: ReactNode;
  readonly align: 'left' | 'right';
  /** On phones, show only the button content (no arrow) to save width. */
  readonly compact?: boolean;
  /** At the foot of the menu down the side of a wide window, where the panel opens upwards. */
  readonly side?: boolean;
  readonly children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const root = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const { pathname } = useLocation();
  const [openedOn, setOpenedOn] = useState(pathname);
  if (openedOn !== pathname) {
    // The page changed: close the panel (adjusting state while rendering, as React recommends).
    setOpenedOn(pathname);
    setOpen(false);
  }

  useEffect(() => {
    if (!open) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setOpen(false);
        button.current?.focus();
      }
    }
    function onPointer(event: PointerEvent) {
      if (root.current && !root.current.contains(event.target as Node)) setOpen(false);
    }
    document.addEventListener('keydown', onKey);
    document.addEventListener('pointerdown', onPointer);
    return () => {
      document.removeEventListener('keydown', onKey);
      document.removeEventListener('pointerdown', onPointer);
    };
  }, [open]);

  return (
    <div ref={root} className={cx('relative', side && 'xl:w-full')}>
      <button
        ref={button}
        type="button"
        aria-expanded={open}
        aria-controls={panelId}
        aria-label={label}
        onClick={() => {
          setOpen((value) => !value);
        }}
        className={cx(
          'inline-flex min-h-11 min-w-11 items-center justify-center gap-2 rounded-control px-2 font-semibold text-ink hover:bg-sunken sm:px-3',
          side && 'xl:w-full xl:justify-start',
        )}
      >
        {buttonContent}
        <Icon
          name="chevron-down"
          size={18}
          className={cx(
            'transition-transform',
            open && 'rotate-180',
            compact && 'hidden sm:block',
            side && 'xl:ml-auto xl:-rotate-180',
            side && open && 'xl:rotate-0',
          )}
        />
      </button>
      <div
        id={panelId}
        hidden={!open}
        className={cx(
          'absolute top-full z-30 mt-2 w-max max-w-[min(20rem,calc(100vw-2rem))] min-w-56 rounded-panel border border-rule bg-surface p-2 shadow-lift transition-[opacity,translate] duration-150 ease-pen starting:-translate-y-1 starting:opacity-0',
          align === 'right' ? 'right-0' : 'left-0',
          side && 'xl:top-auto xl:right-auto xl:bottom-full xl:left-0 xl:mt-0 xl:mb-2',
        )}
      >
        {children}
      </div>
    </div>
  );
}

/** One lesson, problem, question set or drill: worth coming back to after signing in. */
const ONE_THING = /^\/(learn|practice|questions|drills|demos)\/./;

function UserArea({ side }: { readonly side: boolean }) {
  const { user, status } = useSession();
  const { pathname } = useLocation();
  const back = ONE_THING.test(pathname) ? pathname : '/';
  const { leave, busy, dialog } = useLeave();
  const expected = useShell().shape;

  if (status === 'pending') {
    if (expected === 'signed out')
      return <span className="text-sm text-graphite">Checking sign-in…</span>;
    // As large as the account button that comes here.
    return (
      <span className="inline-flex min-h-11 min-w-11 items-center justify-center px-2 sm:px-3">
        <span aria-hidden="true" className="size-8 rounded-full bg-sunken" />
        <span className="sr-only">Checking sign-in…</span>
      </span>
    );
  }
  if (user === null) {
    return (
      <div
        className={cx('flex items-center gap-2', side && 'xl:flex-col-reverse xl:items-stretch')}
      >
        <Link
          to={loginPath(back)}
          className="inline-flex justify-center min-h-11 items-center rounded-control px-3 font-semibold text-ink hover:bg-sunken"
        >
          Sign in
        </Link>
        <ButtonLink to={signupPath(back)} size="sm" className="max-sm:hidden">
          Create account
        </ButtonLink>
      </div>
    );
  }

  const initial = (user.display_name.trim()[0] ?? '?').toUpperCase();
  const item =
    'flex min-h-11 w-full items-center rounded-control px-3 text-left text-ink no-underline hover:bg-sunken';
  return (
    <>
      <Disclosure
        label={`Account menu for ${user.display_name}`}
        align="right"
        compact
        side={side}
        buttonContent={
          <>
            {/* The initial is drawn by CSS, not written as text, so the button's visible text is
              exactly the name it is announced with (WCAG 2.5.3, label in name). */}
            <span
              aria-hidden="true"
              data-initial={initial}
              className="inline-flex size-8 items-center justify-center rounded-full bg-pen-soft font-bold text-pen before:content-[attr(data-initial)]"
            />
            <span className="hidden max-w-40 truncate sm:inline lg:max-xl:max-w-28">
              {user.display_name}
            </span>
          </>
        }
      >
        <p className="px-3 pt-1 pb-2 text-sm text-graphite">
          Signed in as{' '}
          <span className="font-semibold [overflow-wrap:anywhere] text-ink">{user.email}</span>
        </p>
        <ul className="flex flex-col border-t border-rule pt-1">
          <li>
            <Link to="/settings" className={item}>
              Settings
            </Link>
          </li>
          {user.role === 'admin' && (
            <li>
              <Link to="/admin" className={item}>
                Admin
              </Link>
            </li>
          )}
          <li>
            <button type="button" className={item} disabled={busy} onClick={() => void leave()}>
              Sign out
            </button>
          </li>
        </ul>
      </Disclosure>
      {dialog}
    </>
  );
}

/**
 * The site's menu: a bar across the top of the front page and the practice room, and a rail down
 * the side of every other page once the window is wide enough for both.
 */
export function Header() {
  const signedIn = useShell().shape !== 'signed out';
  const layout = useLayout();
  const side = layout === 'panel';
  return (
    <header
      className={cx(
        'border-b border-rule bg-paper',
        side &&
          'xl:sticky xl:top-0 xl:h-dvh xl:w-60 xl:shrink-0 xl:border-r xl:border-b-0 xl:bg-rail',
        layout === 'front' && 'lg:sticky lg:top-0 lg:z-20',
      )}
    >
      <div
        className={cx(
          'flex min-h-14 flex-wrap items-center gap-x-2 px-4 py-1 sm:gap-x-3 sm:px-6',
          side && 'xl:h-full xl:flex-col xl:flex-nowrap xl:items-stretch xl:gap-3 xl:px-3 xl:py-3',
          layout === 'front' && 'mx-auto min-h-16 max-w-6xl',
        )}
      >
        <Link
          to="/"
          className={cx(
            'inline-flex min-h-11 items-center gap-2 rounded-control text-ink no-underline sm:mr-2',
            side && 'xl:px-2',
          )}
        >
          <LogoMark size={28} />
          <span className="text-lg font-semibold tracking-[-0.02em] max-[359px]:sr-only">
            ThinkTrace
          </span>
          <span className="sr-only">, home</span>
        </Link>
        <nav
          aria-label="Main"
          className={cx(
            'hidden lg:block',
            side && 'xl:min-h-0 xl:flex-1 xl:overflow-y-auto xl:pt-1',
          )}
        >
          <NavLinks
            signedIn={signedIn}
            place={side ? 'side' : layout === 'front' ? 'narrow row' : 'row'}
          />
        </nav>
        <div
          className={cx(
            'ml-auto flex items-center gap-1',
            side && 'xl:ml-0 xl:block xl:border-t xl:border-rule xl:pt-3',
          )}
        >
          <UserArea side={side} />
          <div className="lg:hidden">
            <Disclosure label="Main menu" align="right" buttonContent="Menu">
              <nav aria-label="Main">
                <NavLinks signedIn={signedIn} place="menu" />
              </nav>
            </Disclosure>
          </div>
        </div>
      </div>
    </header>
  );
}
