import { useRef } from 'react';
import { Outlet, ScrollRestoration } from 'react-router';
import { ToastRegion } from '../components/ui/Toast.tsx';
import { VerifyEmailBanner } from '../features/auth/VerifyEmailBanner.tsx';
import { useSendRecordings } from '../features/recordings/useSendRecordings.ts';
import { usePreferenceSync } from '../features/settings/usePreferenceSync.ts';
import { Footer } from './Footer.tsx';
import { Header } from './Header.tsx';
import { MaintenanceNotice } from './MaintenanceNotice.tsx';
import { cx } from '../lib/cx.ts';
import { useRouteChrome, useWideLayout } from './useRouteChrome.ts';

export function Layout() {
  const main = useRef<HTMLElement>(null);
  usePreferenceSync();
  useSendRecordings();
  useRouteChrome(main);
  const wide = useWideLayout();
  return (
    <div className="flex min-h-dvh flex-col">
      <a
        href="#main"
        className="sr-only z-50 rounded-control bg-pen px-4 py-3 font-semibold text-on-pen focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
      >
        Skip to main content
      </a>
      <Header />
      <main
        ref={main}
        id="main"
        tabIndex={-1}
        className={cx(
          // While a page loads, the footer waits below the screen, so that it does not jump.
          'mx-auto w-full flex-1 px-4 focus:outline-none has-[[data-skeleton]]:min-h-dvh sm:px-6',
          wide ? 'max-w-[1800px] py-4' : 'max-w-6xl py-8 sm:py-10',
        )}
      >
        <MaintenanceNotice />
        <VerifyEmailBanner />
        <Outlet />
      </main>
      <Footer />
      <ToastRegion />
      <ScrollRestoration />
    </div>
  );
}
