/**
 * A short description shown on hover and keyboard focus (WAI-ARIA tooltip). It stays while the
 * pointer moves onto it and closes with Escape (WCAG 1.4.13). Never put essential information
 * only in a tooltip: touch screens cannot hover.
 */
import { type ReactElement, cloneElement, useEffect, useId, useRef, useState } from 'react';

interface TooltipProps {
  readonly content: string;
  /** One focusable element, e.g. an icon button. It gets aria-describedby. */
  readonly children: ReactElement<{ 'aria-describedby'?: string }>;
}

const SHOW_DELAY_MS = 300;

export function Tooltip({ content, children }: TooltipProps) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  const timer = useRef<number | undefined>(undefined);

  const show = () => {
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => {
      setVisible(true);
    }, SHOW_DELAY_MS);
  };
  const hide = () => {
    window.clearTimeout(timer.current);
    setVisible(false);
  };

  useEffect(
    () => () => {
      window.clearTimeout(timer.current);
    },
    [],
  );

  useEffect(() => {
    if (!visible) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === 'Escape') setVisible(false);
    }
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
    };
  }, [visible]);

  return (
    // The wrapper only listens for hover and focus moving to the trigger inside it; the trigger is the control.
    // eslint-disable-next-line jsx-a11y/no-static-element-interactions
    <span
      className="relative inline-flex"
      onMouseEnter={show}
      onMouseLeave={hide}
      onFocus={show}
      onBlur={hide}
    >
      {cloneElement(children, { 'aria-describedby': id })}
      <span
        id={id}
        role="tooltip"
        hidden={!visible}
        className="absolute top-full left-1/2 z-40 mt-2 w-max max-w-64 -translate-x-1/2 rounded-control bg-ink px-2.5 py-1.5 text-sm text-paper shadow-lift"
      >
        {content}
      </span>
    </span>
  );
}
