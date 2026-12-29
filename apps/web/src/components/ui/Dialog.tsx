/**
 * A modal dialog on the native <dialog> element: the browser traps focus, makes the page
 * behind it inert and closes it on Escape. Focus returns to whatever opened it.
 */
import { type ReactNode, useEffect, useId, useRef } from 'react';
import { focusedOrPressed } from '../../lib/lastPressed.ts';
import { Icon } from './Icon.tsx';

interface DialogProps {
  readonly open: boolean;
  readonly onClose: () => void;
  readonly title: string;
  readonly description?: string;
  readonly children?: ReactNode;
  /** Buttons along the bottom, e.g. Cancel and Delete. */
  readonly footer?: ReactNode;
}

export function Dialog({ open, onClose, title, description, children, footer }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const opener = useRef<Element | null>(null);
  const titleId = useId();
  const descriptionId = useId();

  useEffect(() => {
    const dialog = ref.current;
    if (dialog === null) return;
    if (open && !dialog.open) {
      opener.current = focusedOrPressed();
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
      if (opener.current instanceof HTMLElement) opener.current.focus();
    }
  }, [open]);

  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      aria-describedby={description ? descriptionId : undefined}
      onCancel={(event) => {
        event.preventDefault(); // Escape: let the parent decide, so state and the dialog agree
        onClose();
      }}
      className="off-field m-auto w-[min(34rem,calc(100vw-2rem))] rounded-dialog border border-rule bg-surface p-0 text-ink shadow-lift backdrop:bg-ink/40"
    >
      {open && (
        <div className="flex flex-col gap-4 p-6">
          <div className="flex items-start justify-between gap-4">
            <h2 id={titleId} className="text-xl">
              {title}
            </h2>
            <button
              type="button"
              onClick={onClose}
              className="-m-2 inline-flex size-11 shrink-0 items-center justify-center rounded-control text-graphite hover:bg-sunken hover:text-ink"
            >
              <Icon name="close" />
              <span className="sr-only">Close</span>
            </button>
          </div>
          {description && (
            <p id={descriptionId} className="text-graphite">
              {description}
            </p>
          )}
          {children}
          {footer && <div className="mt-2 flex flex-wrap justify-end gap-3">{footer}</div>}
        </div>
      )}
    </dialog>
  );
}
