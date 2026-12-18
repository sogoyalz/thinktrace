/**
 * How the practice room's panes are laid out. On wide screens: problem | code | tests over
 * notes, in resizable panes (drag a divider, or focus it and use the arrow keys). Buttons set
 * the sizes too, for people who cannot drag (WCAG 2.5.7). Sizes are remembered on this device.
 * On narrow screens the panes stack, one after another.
 */
import { type ReactNode, useRef } from 'react';
import {
  Group,
  type GroupImperativeHandle,
  type Layout,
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
}

const THREE: Readonly<Record<string, Layout>> = {
  even: { problem: 32, code: 40, side: 28 },
  code: { problem: 22, code: 53, side: 25 },
  problem: { problem: 45, code: 33, side: 22 },
};

const TWO: Readonly<Record<string, Layout>> = {
  even: { problem: 45, notes: 55 },
  code: { problem: 30, notes: 70 },
  problem: { problem: 60, notes: 40 },
};

function storage(): Storage | undefined {
  try {
    return window.localStorage;
  } catch {
    return undefined;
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
        'group flex items-center justify-center rounded-control outline-none',
        'focus-visible:outline-3 focus-visible:outline-offset-0 focus-visible:outline-pen',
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
}: {
  readonly children: ReactNode;
  readonly scroll?: boolean;
}) {
  return (
    <div
      className={cx(
        'h-full rounded-panel border border-rule bg-surface p-4',
        scroll ? 'overflow-y-auto' : 'flex flex-col',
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
    </div>
  );
}

function WidePanes({ problem, notes, code, tests }: RoomPanesProps) {
  const explainOnly = code === undefined;
  const group = useRef<GroupImperativeHandle>(null);
  const side = useRef<GroupImperativeHandle>(null);
  const store = storage();
  const outer = useDefaultLayout({
    id: explainOnly ? 'thinktrace-room-explain' : 'thinktrace-room',
    ...(store === undefined ? {} : { storage: store }),
  });
  const inner = useDefaultLayout({
    id: 'thinktrace-room-side',
    ...(store === undefined ? {} : { storage: store }),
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
            if (preset === 'even') side.current?.setLayout({ tests: 60, notes: 40 });
          }}
        />
      </div>
      <Group
        orientation="horizontal"
        groupRef={group}
        defaultLayout={outer.defaultLayout}
        onLayoutChanged={outer.onLayoutChanged}
        className="h-[calc(100dvh-13rem)] min-h-[28rem]"
      >
        <Panel id="problem" defaultSize={explainOnly ? '45%' : '32%'} minSize="20%">
          <Pane>{problem}</Pane>
        </Panel>
        <ResizeHandle
          label={
            explainOnly ? 'Resize the problem and notes panes' : 'Resize the problem and code panes'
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
                <Panel id="tests" defaultSize="60%" minSize="20%">
                  <Pane>{tests}</Pane>
                </Panel>
                <ResizeHandle label="Resize the tests and notes panes" vertical />
                <Panel id="notes" defaultSize="40%" minSize="20%">
                  <Pane>{notes}</Pane>
                </Panel>
              </Group>
            </Panel>
          </>
        )}
      </Group>
    </div>
  );
}

function StackedPanes({ problem, notes, code, tests }: RoomPanesProps) {
  return (
    <div className="flex flex-col gap-4">
      <Pane>{problem}</Pane>
      {code !== undefined && <Pane scroll={false}>{code}</Pane>}
      {tests !== undefined && <Pane>{tests}</Pane>}
      <Pane>{notes}</Pane>
    </div>
  );
}

export function RoomPanes(props: RoomPanesProps) {
  const wide = useMediaQuery(WIDE_QUERY);
  return wide ? <WidePanes {...props} /> : <StackedPanes {...props} />;
}
