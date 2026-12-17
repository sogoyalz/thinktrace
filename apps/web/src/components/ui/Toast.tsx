/**
 * The toast region, rendered once in the layout. Information and confirmations are read out
 * politely; errors are read out at once and stay until dismissed. Others close after a few
 * seconds, but not while the pointer or keyboard focus is on them (WCAG 2.2.1).
 */
import { useEffect, useEffectEvent, useState } from 'react';
import { cx } from '../../lib/cx.ts';
import { type Toast as ToastData, useToasts } from '../../stores/toasts.ts';
import { Icon } from './Icon.tsx';

const AUTO_CLOSE_MS = 6000;

const TONES = {
  info: { icon: 'info', classes: 'border-pen' },
  success: { icon: 'check', classes: 'border-ok' },
  error: { icon: 'alert', classes: 'border-bad' },
} as const;

function ToastItem({
  toast,
  onDismiss,
}: {
  readonly toast: ToastData;
  readonly onDismiss: () => void;
}) {
  const [paused, setPaused] = useState(false);
  const dismiss = useEffectEvent(onDismiss);

  useEffect(() => {
    if (toast.tone === 'error' || paused) return;
    const timer = window.setTimeout(() => {
      dismiss();
    }, AUTO_CLOSE_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [toast.tone, paused]);

  const tone = TONES[toast.tone];
  return (
    // Pointer and focus inside a message only pause its timer; the message itself is not a control.
    // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <li
      onMouseEnter={() => {
        setPaused(true);
      }}
      onMouseLeave={() => {
        setPaused(false);
      }}
      onFocus={() => {
        setPaused(true);
      }}
      onBlur={() => {
        setPaused(false);
      }}
      className={cx(
        'flex items-start gap-3 rounded-panel border border-l-4 border-rule bg-surface p-4 text-ink shadow-lift',
        tone.classes,
      )}
    >
      <Icon
        name={tone.icon}
        className={toast.tone === 'error' ? 'mt-0.5 text-bad' : 'mt-0.5 text-pen'}
      />
      <p className="flex-1">{toast.message}</p>
      <button
        type="button"
        onClick={onDismiss}
        className="-m-2 inline-flex size-10 shrink-0 items-center justify-center rounded-control text-graphite hover:bg-sunken hover:text-ink"
      >
        <Icon name="close" size={18} />
        <span className="sr-only">Dismiss</span>
      </button>
    </li>
  );
}

export function ToastRegion() {
  const toasts = useToasts((state) => state.toasts);
  const dismiss = useToasts((state) => state.dismiss);
  const polite = toasts.filter((toast) => toast.tone !== 'error');
  const urgent = toasts.filter((toast) => toast.tone === 'error');
  const list = (items: readonly ToastData[]) =>
    items.map((toast) => (
      <ToastItem
        key={toast.id}
        toast={toast}
        onDismiss={() => {
          dismiss(toast.id);
        }}
      />
    ));

  return (
    <section
      aria-label="Notifications"
      className="pointer-events-none fixed inset-x-4 bottom-4 z-50 flex flex-col items-end gap-2 sm:left-auto sm:w-96"
    >
      {/* Live regions exist from the start, so screen readers notice what is added to them. */}
      <div role="alert" className="w-full">
        <ul className="pointer-events-auto flex w-full flex-col gap-2">{list(urgent)}</ul>
      </div>
      <div role="status" className="w-full">
        <ul className="pointer-events-auto flex w-full flex-col gap-2">{list(polite)}</ul>
      </div>
    </section>
  );
}
