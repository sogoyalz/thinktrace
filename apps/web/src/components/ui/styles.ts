/** Class recipes shared by components (kept apart so component files export components only). */
import { cx } from '../../lib/cx.ts';

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger';
export type ButtonSize = 'sm' | 'md';

// Every button has a border, if only an invisible one: high-contrast mode drops the fills and
// draws the borders.
const BUTTON_BASE =
  'inline-flex items-center justify-center gap-2 rounded-control border font-semibold sm:whitespace-nowrap ' +
  'transition-colors duration-150 ease-pen select-none ' +
  'disabled:cursor-not-allowed disabled:opacity-60 aria-disabled:cursor-not-allowed aria-disabled:opacity-60';

const BUTTON_VARIANTS: Record<ButtonVariant, string> = {
  primary: 'border-transparent bg-act text-on-act hover:bg-act-strong',
  secondary: 'border-edge bg-surface text-ink hover:border-pen hover:text-pen',
  ghost: 'border-transparent text-pen hover:bg-pen-soft',
  danger: 'border-transparent bg-bad text-paper hover:opacity-90',
};

// 44px tall by default; 36px for dense places (WCAG 2.5.8 asks for at least 24px).
const BUTTON_SIZES: Record<ButtonSize, string> = {
  md: 'min-h-11 px-4.5 text-base',
  sm: 'min-h-9 px-3 text-sm',
};

export function buttonClasses(
  variant: ButtonVariant = 'primary',
  size: ButtonSize = 'md',
  extra?: string,
): string {
  return cx(BUTTON_BASE, BUTTON_VARIANTS[variant], BUTTON_SIZES[size], extra);
}

export const CONTROL =
  'w-full rounded-control border border-edge bg-surface px-3 text-ink placeholder:text-graphite ' +
  'aria-[invalid=true]:border-bad aria-[invalid=true]:border-2 disabled:bg-sunken disabled:text-graphite';

/**
 * A list in one panel, where pointing anywhere on a row opens it: LIST on the list, ROW on each
 * item, ROW_LINK on the item's main link, and ROW_EXTRA on anything else that can be clicked.
 */
export const LIST = 'divide-y divide-rule rounded-panel border border-rule bg-surface';
export const ROW =
  'relative px-4 py-4 transition-colors first:rounded-t-panel last:rounded-b-panel hover:bg-pen-soft/45 sm:px-5';
export const ROW_LINK =
  'font-semibold text-ink no-underline underline-offset-[0.2em] after:absolute after:inset-0 hover:text-pen hover:underline';
export const ROW_EXTRA = 'relative z-10';

export const LABEL = 'font-semibold text-ink';
export const HINT = 'text-sm text-graphite';
export const ERROR_TEXT = 'flex items-start gap-1.5 text-sm font-semibold text-bad';
