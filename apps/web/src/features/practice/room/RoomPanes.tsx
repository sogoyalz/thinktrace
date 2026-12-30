/**
 * How the practice room's panes are laid out. On wide screens: problem | code | tests over
 * notes, in resizable panes (drag a divider, or focus it and use the arrow keys). Buttons set
 * the sizes too, for people who cannot drag (WCAG 2.5.7). Sizes are remembered on this device.
 * In a mock interview the interviewer sits above the problem, always next to the code.
 * On narrow screens the panes stack, one after another, under a bar that jumps to each. In a mock
 * interview the notes come right after the interviewer, because that is where the answers go.
 */
import { type ReactNode, useRef } from 'react';
import {
  Group,
  type GroupImperativeHandle,
  type Layout,
  type LayoutStorage,
  Panel,
  Separator,
  useDefaultLayout,
} from 'react-resizable-panels';
import { Button } from '../../../components/ui/Button.tsx';
import { cx } from '../../../lib/cx.ts';
import { useMediaQuery } from '../../../lib/useMediaQuery.ts';

export const WIDE_QUERY = '(min-width: 1024px)';

interface RoomPanesProps {
  readonly problem: ReactNode;
  readonly notes: ReactNode;
  /** The editor; left out in explain-only sessions, where notes take its place. */
  readonly code?: ReactNode;
  readonly tests?: ReactNode;
  /** Mock interviews only. */
  readonly interviewer?: ReactNode | undefined;
}

const THREE: Readonly<Record<string, Layout>> = {
  even: { problem: 32, code: 40, side: 28 },
  code: { problem: 22, code: 53, side: 25 },
  problem: { problem: 45, code: 33, side: 22 },
  notes: { problem: 22, code: 38, side: 40 },
};

const TWO: Readonly<Record<string, Layout>> = {
  even: { problem: 45, notes: 55 },
  code: { problem: 30, notes: 70 },
  problem: { problem: 60, notes: 40 },
};

/** Storage that is turned off keeps nothing. It must be given: left out, the panes use localStorage. */
const NO_STORAGE: LayoutStorage = { getItem: () => null, setItem: () => undefined };

function storage(): LayoutStorage {
  try {
    return window.localStorage;
  } catch {
    return NO_STORAGE;
  }
}

function ResizeHandle({
  label,
  vertical = false,
}: {
  readonly label: string;
  readonly vertical?: boolean;
}) {
  return (
    <Separator
      aria-label={label}
      className={cx(
        'group flex items-center justify-center rounded-control',
        'focus-visible:outline-offset-0',
        vertical ? 'h-4' : 'w-4',
      )}
    >
      <span
        aria-hidden="true"
        className={cx(
          'rounded-full bg-edge transition-colors group-hover:bg-pen group-data-[separator=active]:bg-pen',
          vertical ? 'h-1 w-12' : 'h-12 w-1',
        )}
      />
    </Separator>
  );
}

/** A pane's frame. Scrolling panes scroll inside; the editor pane fills its height instead. */
function Pane({
  children,
  scroll = true,
  readingLabel,
  sized = false,
}: {
  readonly children: ReactNode;
  readonly scroll?: boolean;
  /** Names a pane that may have nothing in it to focus, and lets the keyboard reach it to scroll. */
  readonly readingLabel?: string;
  /** Lets what is inside fit itself to the pane's height (cqh units). */
  readonly sized?: boolean;
}) {
  return (
    <div
      {...(readingLabel === undefined
        ? {}
        : { role: 'group', 'aria-label': readingLabel, tabIndex: 0 })}
      data-sized-pane={sized ? '' : undefined}
      className={cx(
        'relative h-full rounded-panel border border-rule bg-surface p-4',
        scroll ? 'overflow-y-auto' : 'flex flex-col',
        sized && '[container-type:size]',
      )}
    >
      {children}
    </div>
  );
}

function SizeButtons({
  onChoose,
  explainOnly,
}: {
  readonly onChoose: (preset: string) => void;
  readonly explainOnly: boolean;
}) {
  return (
    <div role="group" aria-label="Pane sizes" className="flex flex-wrap items-center gap-1 text-sm">
      <span className="text-graphite" aria-hidden="true">
        Pane sizes:
      </span>
      <Button
        size="sm"
        variant="ghost"
        onClick={() => {
          onChoose('even');
        }}
      >
        Default
      </Button>
      <Button
        size="sm"
        variant="ghost"
        onClick={() => {
          onChoose('code');
        }}
      >
        {explainOnly ? 'Wider notes' : 'Wider code'}
      </Button>
      <Button
        size="sm"
        variant="ghost"
        onClick={() => {
          onChoose('problem');
        }}
      >
        Wider problem
      </Button>
      {!explainOnly && (
        <Button
          size="sm"
          variant="ghost"
          onClick={() => {
            onChoose('notes');
          }}
        >
          Wider notes
        </Button>
      )}
    </div>
  );
}

function WidePanes({ problem, notes, code, tests, interviewer }: RoomPanesProps) {
  const explainOnly = code === undefined;
  const group = useRef<GroupImperativeHandle>(null);
  const side = useRef<GroupImperativeHandle>(null);
  const left = useRef<GroupImperativeHandle>(null);
  const store = storage();
  const outer = useDefaultLayout({
    id: explainOnly ? 'thinktrace-room-explain' : 'thinktrace-room',
    storage: store,
  });
  const inner = useDefaultLayout({
    id: 'thinktrace-room-side',
    storage: store,
  });
  const brief = useDefaultLayout({
    id: 'thinktrace-room-interview',
    storage: store,
  });
  const presets = explainOnly ? TWO : THREE;

  return (
    <div className="flex flex-col gap-2">
      <div className="flex justify-end">
        <SizeButtons
          explainOnly={explainOnly}
          onChoose={(preset) => {
            const layout = presets[preset];
            if (layout) group.current?.setLayout(layout);
            if (preset === 'even') {
              side.current?.setLayout({ tests: 50, notes: 50 });
              left.current?.setLayout({ interviewer: 70, brief: 30 });
            }
            if (preset === 'notes') side.current?.setLayout({ tests: 30, notes: 70 });
          }}
        />
      </div>
      {/* The height is set here: the group gives itself height: 100%, which beats a class. */}
      <div className="h-[calc(100dvh-13rem)] min-h-[28rem]">
        <Group
          orientation="horizontal"
          groupRef={group}
          defaultLayout={outer.defaultLayout}
          onLayoutChanged={outer.onLayoutChanged}
        >
          <Panel id="problem" defaultSize={explainOnly ? '45%' : '32%'} minSize="20%">
            {interviewer === undefined ? (
              <Pane readingLabel="Problem, scrolls">{problem}</Pane>
            ) : (
              <Group
                orientation="vertical"
                groupRef={left}
                defaultLayout={brief.defaultLayout}
                onLayoutChanged={brief.onLayoutChanged}
                className="h-full"
              >
                <Panel id="interviewer" defaultSize="70%" minSize="25%">
                  <Pane sized>{interviewer}</Pane>
                </Panel>
                <ResizeHandle label="Resize the interviewer and problem panes" vertical />
                <Panel id="brief" defaultSize="30%" minSize="15%">
                  <Pane readingLabel="Problem, scrolls">{problem}</Pane>
                </Panel>
              </Group>
            )}
          </Panel>
          <ResizeHandle
            label={
              explainOnly
                ? 'Resize the problem and notes panes'
                : 'Resize the problem and code panes'
            }
          />
          {explainOnly ? (
            <Panel id="notes" defaultSize="55%" minSize="25%">
              <Pane>{notes}</Pane>
            </Panel>
          ) : (
            <>
              <Panel id="code" defaultSize="40%" minSize="25%">
                <Pane scroll={false}>{code}</Pane>
              </Panel>
              <ResizeHandle label="Resize the code and tests panes" />
              <Panel id="side" defaultSize="28%" minSize="18%">
                <Group
                  orientation="vertical"
                  groupRef={side}
                  defaultLayout={inner.defaultLayout}
                  onLayoutChanged={inner.onLayoutChanged}
                  className="h-full"
                >
                  <Panel id="tests" defaultSize="50%" minSize="20%">
                    <Pane readingLabel="Test results, scrolls">{tests}</Pane>
                  </Panel>
                  <ResizeHandle label="Resize the tests and notes panes" vertical />
                  <Panel id="notes" defaultSize="50%" minSize="20%">
                    <Pane>{notes}</Pane>
                  </Panel>
                </Group>
              </Panel>
            </>
          )}
        </Group>
      </div>
    </div>
  );
}

function StackedPanes({ problem, notes, code, tests, interviewer }: RoomPanesProps) {
  const places = useRef(new Map<string, HTMLDivElement>());
  const explain = { name: 'Notes', pane: notes };
  const panes: readonly {
    readonly name: string;
    readonly pane: ReactNode;
    readonly scroll?: boolean;
  }[] = [
    ...(interviewer === undefined ? [] : [{ name: 'Interviewer', pane: interviewer }, explain]),
    { name: 'Problem', pane: problem },
    ...(code === undefined ? [] : [{ name: 'Code', pane: code, scroll: false }]),
    ...(tests === undefined ? [] : [{ name: 'Tests', pane: tests }]),
    ...(interviewer === undefined ? [explain] : []),
  ];
  return (
    <div className="flex flex-col gap-4">
      <nav
        aria-label="Parts of the session"
        className="sticky top-0 z-20 -mx-4 overflow-x-auto border-b border-rule bg-[var(--tt-desk,var(--tt-sunken))] px-2 py-1 sm:-mx-6 sm:px-5"
      >
        <ul className="flex justify-between sm:justify-start">
          {panes.map(({ name }) => (
            <li key={name}>
              <Button
                size="sm"
                variant="ghost"
                className="min-h-11 px-1! min-[23rem]:px-2.5!"
                onClick={() => {
                  const place = places.current.get(name);
                  place?.scrollIntoView({ block: 'start' });
                  place?.focus({ preventScroll: true });
                }}
              >
                {name}
              </Button>
            </li>
          ))}
        </ul>
      </nav>
      {panes.map(({ name, pane, scroll }) => (
        <div
          key={name}
          ref={(place) => {
            if (place) places.current.set(name, place);
            else places.current.delete(name);
          }}
          tabIndex={-1}
          // Stops so close under the bar that nothing of the pane before it peeks out.
          className="-scroll-mt-4 rounded-panel focus:outline-none"
        >
          <Pane scroll={scroll ?? true}>{pane}</Pane>
        </div>
      ))}
    </div>
  );
}

export function RoomPanes(props: RoomPanesProps) {
  const wide = useMediaQuery(WIDE_QUERY);
  return wide ? <WidePanes {...props} /> : <StackedPanes {...props} />;
}
