import { useRef } from 'react';
import { Outlet, ScrollRestoration } from 'react-router';
import { ToastRegion } from '../components/ui/Toast.tsx';
import { useKeepShell } from '../features/auth/shell.ts';
import { VerifyEmailBanner } from '../features/auth/VerifyEmailBanner.tsx';
import { useSendRecordings } from '../features/recordings/useSendRecordings.ts';
import { usePreferenceSync } from '../features/settings/usePreferenceSync.ts';
import { Footer } from './Footer.tsx';
import { Header } from './Header.tsx';
import { MaintenanceNotice } from './MaintenanceNotice.tsx';
import { cx } from '../lib/cx.ts';
import { useLayout, useRouteChrome } from './useRouteChrome.ts';

export function Layout() {
  const main = useRef<HTMLElement>(null);
  useKeepShell();
  usePreferenceSync();
  useSendRecordings();
  useRouteChrome(main);
  const layout = useLayout();
  return (
    <div
      className={cx(
        'flex min-h-dvh flex-col',
        layout === 'panel' && 'gap-2 p-2 xl:flex-row xl:items-stretch',
      )}
    >
      <a
        href="#main"
        className="sr-only z-50 rounded-control bg-pen px-4 py-3 font-semibold text-on-pen focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
      >
        Skip to main content
      </a>
      <Header />
      <div
        className={cx(
          'flex min-w-0 flex-1 flex-col',
          layout === 'panel' && 'rounded-dialog border border-rule bg-paper',
        )}
      >
        <main
          ref={main}
          id="main"
          tabIndex={-1}
          className={cx(
            // While a page loads, the footer waits below the screen, so that it does not jump.
            'mx-auto w-full flex-1 px-4 focus:outline-none has-[[data-skeleton]]:min-h-dvh sm:px-6',
            layout === 'wide' ? 'max-w-[1800px] py-4' : 'max-w-6xl',
            layout === 'panel' && 'py-6 sm:py-8 xl:px-8',
            layout === 'front' && 'py-8 sm:py-10',
          )}
        >
          <div className="notices">
            <MaintenanceNotice />
            {/* Not in the practice room: it can wait until the session is over. */}
            {layout !== 'wide' && <VerifyEmailBanner />}
          </div>
          <Outlet />
        </main>
        <Footer />
      </div>
      <ToastRegion />
      {/* Every page that is loaded afresh has the key "default": without the path, it would open
          as far down as the last such page was left. */}
      <ScrollRestoration getKey={({ key, pathname }) => (key === 'default' ? pathname : key)} />
    </div>
  );
}
