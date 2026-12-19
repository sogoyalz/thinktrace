/**
 * The list of keyboard shortcuts, opened from the bottom of every page. It has no shortcut of
 * its own: a single key that works everywhere gets in the way of screen readers and speech
 * control (WCAG 2.1.4).
 */
import { useState } from 'react';
import { Dialog } from '../components/ui/Dialog.tsx';

interface Shortcut {
  /** Any one of these does it. */
  readonly keys: readonly string[];
  readonly does: string;
}

const GROUPS: readonly { readonly where: string; readonly shortcuts: readonly Shortcut[] }[] = [
  {
    where: 'On every page',
    shortcuts: [
      { keys: ['Tab'], does: 'Go to the next link, button or field. With Shift, go back' },
      { keys: ['Enter', 'Space'], does: 'Press a button' },
      { keys: ['Escape'], does: 'Close a menu or a window like this one' },
      { keys: ['←', '→'], does: 'Change tab, when you are on a tab' },
    ],
  },
  {
    where: 'In a lesson or sound player',
    shortcuts: [
      { keys: ['K'], does: 'Play or pause' },
      { keys: ['J'], does: 'Go back: one turn in a lesson, a few seconds in a sound' },
      { keys: ['L'], does: 'Go forward by the same amount' },
      { keys: ['R'], does: 'Repeat this turn (lessons only)' },
    ],
  },
  {
    where: 'In the replay of a session',
    shortcuts: [
      { keys: ['←', '→'], does: 'Move five seconds, when you are on the timeline' },
      { keys: ['Home', 'End'], does: 'Go to the start or the end' },
    ],
  },
  {
    where: 'In the code editor',
    shortcuts: [
      { keys: ['Tab'], does: 'Indent. With Shift, take the indent away' },
      {
        keys: ['Ctrl+M', 'Ctrl+Shift+M on a Mac'],
        does: 'Make Tab leave the editor. Press it again to go back to indenting',
      },
    ],
  },
  {
    where: 'Between the parts of the practice room',
    shortcuts: [
      {
        keys: ['←', '→', '↑', '↓'],
        does: 'Make a part larger or smaller, when you are on its edge',
      },
    ],
  },
];

export function ShortcutsHelp({ className }: { readonly className?: string }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        aria-haspopup="dialog"
        className={className}
        onClick={() => {
          setOpen(true);
        }}
      >
        Keyboard shortcuts
      </button>
      <Dialog
        open={open}
        onClose={() => {
          setOpen(false);
        }}
        title="Keyboard shortcuts"
        description="The keys for one part of a page work only while you are in that part."
      >
        {GROUPS.map(({ where, shortcuts }) => (
          <section key={where} className="flex flex-col gap-2">
            <h3 className="text-lg">{where}</h3>
            <dl className="flex flex-col gap-2">
              {shortcuts.map(({ keys, does }) => (
                <div key={does} className="grid gap-x-4 gap-y-1 sm:grid-cols-[11rem_1fr]">
                  <dt className="flex flex-wrap items-center gap-1">
                    {keys.map((key, at) => (
                      <span key={key} className="contents">
                        {at > 0 && <span className="text-sm text-graphite">or</span>}
                        <kbd className="rounded border border-edge bg-sunken px-1.5 text-sm">
                          {key}
                        </kbd>
                      </span>
                    ))}
                  </dt>
                  <dd>{does}</dd>
                </div>
              ))}
            </dl>
          </section>
        ))}
      </Dialog>
    </>
  );
}
