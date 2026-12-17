import { applyPreferences, prefersReducedMotion, usePreferences } from './preferences.ts';
import { toast, useToasts } from './toasts.ts';

describe('preferences', () => {
  it('sets data-theme only for an explicit choice', () => {
    const root = document.documentElement;
    applyPreferences('dark', false, root);
    expect(root.dataset.theme).toBe('dark');
    applyPreferences('system', false, root);
    expect(root.hasAttribute('data-theme')).toBe(false);
  });

  it('turns reduced motion on and off', () => {
    applyPreferences('system', true);
    expect(prefersReducedMotion()).toBe(true);
    applyPreferences('system', false);
    expect(prefersReducedMotion()).toBe(false);
  });

  it('keeps choices in localStorage', () => {
    usePreferences.getState().setTheme('light');
    expect(localStorage.getItem('thinktrace.preferences')).toContain('"theme":"light"');
  });
});

describe('toasts', () => {
  it('adds, dismisses and keeps at most four', () => {
    const first = toast.info('one');
    toast.success('two');
    toast.error('three');
    toast.info('four');
    toast.info('five');
    const messages = () => useToasts.getState().toasts.map((t) => t.message);
    expect(messages()).toEqual(['two', 'three', 'four', 'five']);
    useToasts.getState().dismiss(first);
    expect(messages()).toHaveLength(4);
    const last = useToasts.getState().toasts.at(-1);
    if (last) useToasts.getState().dismiss(last.id);
    expect(messages()).toEqual(['two', 'three', 'four']);
    useToasts.getState().clear();
    expect(messages()).toEqual([]);
  });
});
