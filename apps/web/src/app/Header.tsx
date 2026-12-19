import { type ReactNode, useEffect, useId, useRef, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router';
import { Icon } from '../components/ui/Icon.tsx';
import { ButtonLink } from '../components/ui/Link.tsx';
import { useSession, useSignOut } from '../features/auth/session.ts';
import { cx } from '../lib/cx.ts';
import { toast } from '../stores/toasts.ts';
import { LogoMark } from './Logo.tsx';
import { PenUnderline } from './PenUnderline.tsx';

interface NavItem {
  readonly to: string;
  readonly label: string;
  readonly signedInOnly?: boolean;
}

const NAV: readonly NavItem[] = [
  { to: '/dashboard', label: 'Dashboard', signedInOnly: true },
  { to: '/learn', label: 'Learn' },
  { to: '/practice', label: 'Practice' },
  { to: '/questions', label: 'Questions' },
  { to: '/drills', label: 'Drills' },
  { to: '/history', label: 'History', signedInOnly: true },
];

function NavLinks({
  signedIn,
  stacked,
}: {
  readonly signedIn: boolean;
  readonly stacked: boolean;
}) {
  return (
    <ul className={cx('flex', stacked ? 'flex-col gap-1' : 'items-center gap-1')}>
      {NAV.filter((item) => signedIn || item.signedInOnly !== true).map((item) => (
        <li key={item.to}>
          <NavLink
            to={item.to}
            className={({ isActive }) =>
              cx(
                'relative flex min-h-11 items-center rounded-control px-3 font-semibold no-underline',
                isActive ? 'text-ink' : 'text-graphite hover:bg-sunken hover:text-ink',
                stacked && isActive && 'bg-pen-soft',
              )
            }
          >
            {({ isActive }) => (
              <>
                {item.label}
                {isActive && !stacked && <PenUnderline />}
              </>
            )}
          </NavLink>
        </li>
      ))}
    </ul>
  );
}

/** A button that shows and hides a panel: closes on Escape, outside clicks and navigation. */
function Disclosure({
  label,
  buttonContent,
  align,
  compact = false,
  children,
}: {
  readonly label: string;
  readonly buttonContent: ReactNode;
  readonly align: 'left' | 'right';
  /** On phones, show only the button content (no arrow) to save width. */
  readonly compact?: boolean;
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
    <div ref={root} className="relative">
      <button
        ref={button}
        type="button"
        aria-expanded={open}
        aria-controls={panelId}
        aria-label={label}
        onClick={() => {
          setOpen((value) => !value);
        }}
        className="inline-flex min-h-11 min-w-11 items-center justify-center gap-2 rounded-control px-2 font-semibold text-ink hover:bg-sunken sm:px-3"
      >
        {buttonContent}
        <Icon
          name="chevron-down"
          size={18}
          className={cx('transition-transform', open && 'rotate-180', compact && 'hidden sm:block')}
        />
      </button>
      <div
        id={panelId}
        hidden={!open}
        className={cx(
          'absolute top-full z-30 mt-2 w-max max-w-[min(20rem,calc(100vw-2rem))] min-w-56 rounded-panel border border-rule bg-surface p-2 shadow-lift',
          align === 'right' ? 'right-0' : 'left-0',
        )}
      >
        {children}
      </div>
    </div>
  );
}

function UserArea() {
  const { user, status } = useSession();
  const signOut = useSignOut();
  const navigate = useNavigate();

  if (status === 'pending') return <span className="text-sm text-graphite">Checking sign-in…</span>;
  if (user === null) {
    return (
      <div className="flex items-center gap-2">
        <Link
          to="/login"
          className="inline-flex min-h-11 items-center rounded-control px-3 font-semibold text-pen hover:bg-pen-soft"
        >
          Sign in
        </Link>
        <ButtonLink to="/signup" size="sm" className="max-sm:hidden">
          Create account
        </ButtonLink>
      </div>
    );
  }

  const initial = (user.display_name.trim()[0] ?? '?').toUpperCase();
  const item =
    'flex min-h-11 w-full items-center rounded-control px-3 text-left text-ink no-underline hover:bg-sunken';
  return (
    <Disclosure
      label={`Account menu for ${user.display_name}`}
      align="right"
      compact
      buttonContent={
        <>
          {/* The initial is drawn by CSS, not written as text, so the button's visible text is
              exactly the name it is announced with (WCAG 2.5.3, label in name). */}
          <span
            aria-hidden="true"
            data-initial={initial}
            className="inline-flex size-8 items-center justify-center rounded-full bg-pen-soft font-casual font-bold text-pen before:content-[attr(data-initial)]"
          />
          <span className="hidden max-w-40 truncate sm:inline">{user.display_name}</span>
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
          <button
            type="button"
            className={item}
            disabled={signOut.isPending}
            onClick={() => {
              signOut.mutate(undefined, {
                onSuccess: () => {
                  toast.info('You are signed out.');
                },
                onError: () => {
                  toast.error(
                    'Signing out did not reach the server. This browser has forgotten you anyway.',
                  );
                },
                onSettled: () => {
                  void navigate('/');
                },
              });
            }}
          >
            Sign out
          </button>
        </li>
      </ul>
    </Disclosure>
  );
}

export function Header() {
  const { user } = useSession();
  const signedIn = user !== null;
  return (
    <header className="border-b border-rule bg-surface">
      <div className="mx-auto flex min-h-16 max-w-6xl flex-wrap items-center gap-x-2 px-4 sm:gap-x-3 sm:px-6">
        <Link
          to="/"
          className="inline-flex min-h-11 items-center gap-2 rounded-control text-ink no-underline sm:mr-2"
        >
          <LogoMark />
          <span className="font-casual text-lg font-bold [font-variation-settings:'CASL'_1] max-[359px]:sr-only sm:text-xl">
            ThinkTrace
          </span>
          <span className="sr-only">, home</span>
        </Link>
        <nav aria-label="Main" className="hidden md:block">
          <NavLinks signedIn={signedIn} stacked={false} />
        </nav>
        <div className="md:hidden">
          <Disclosure label="Main menu" align="left" buttonContent="Menu">
            <nav aria-label="Main">
              <NavLinks signedIn={signedIn} stacked />
            </nav>
          </Disclosure>
        </div>
        <div className="ml-auto">
          <UserArea />
        </div>
      </div>
    </header>
  );
}
