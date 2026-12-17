import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { axeViolations } from '../../test/axe.ts';
import { Timeline, type TimelineEvent } from './Timeline.tsx';

const EVENTS: TimelineEvent[] = [
  { id: 'run', atMs: 95_000, kind: 'run', label: '2 of 3 tests passed' },
  { id: 'speech', atMs: 5_000, kind: 'speech', label: 'I will use a hash map' },
  { id: 'prompt', atMs: 120_000, kind: 'prompt', label: 'What is the time complexity?' },
  { id: 'code', atMs: 40_000, kind: 'code', label: 'Wrote the loop' },
];

function Session({ onSelect }: { readonly onSelect?: (id: string) => void }) {
  const [selected, setSelected] = useState<string | null>(null);
  return (
    <Timeline
      label="Session timeline"
      events={EVENTS}
      durationMs={150_000}
      selectedId={selected}
      onSelect={(id) => {
        setSelected(id);
        onSelect?.(id);
      }}
    />
  );
}

describe('Timeline', () => {
  it('lists events in time order with their kind and time', async () => {
    const { container } = render(<Session />);
    const list = screen.getByRole('list', { name: 'Session timeline' });
    const buttons = Array.from(list.querySelectorAll('button')).map((b) =>
      b.getAttribute('aria-label'),
    );
    expect(buttons).toEqual([
      'Speech at 0:05: I will use a hash map',
      'Code edit at 0:40: Wrote the loop',
      'Test run at 1:35: 2 of 3 tests passed',
      'Interviewer prompt at 2:00: What is the time complexity?',
    ]);
    expect(screen.getByRole('list', { name: 'Key' })).toHaveTextContent('Interviewer prompt');
    expect(await axeViolations(container)).toEqual([]);
  });

  it('is one tab stop; arrows, Home and End move and select', async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    render(<Session onSelect={onSelect} />);
    await user.tab();
    const first = screen.getByRole('button', { name: /^Speech at 0:05/ });
    expect(first).toHaveFocus();
    expect(screen.getByRole('button', { name: /^Code edit/ })).toHaveAttribute('tabindex', '-1');

    await user.keyboard('{ArrowRight}');
    expect(screen.getByRole('button', { name: /^Code edit/ })).toHaveFocus();
    expect(screen.getByRole('button', { name: /^Code edit/ })).toHaveAttribute(
      'aria-current',
      'true',
    );
    await user.keyboard('{End}');
    expect(screen.getByRole('button', { name: /^Interviewer prompt/ })).toHaveFocus();
    await user.keyboard('{ArrowRight}');
    expect(screen.getByRole('button', { name: /^Interviewer prompt/ })).toHaveFocus();
    await user.keyboard('{Home}');
    expect(first).toHaveFocus();
    await user.keyboard('{ArrowLeft}');
    expect(first).toHaveFocus();
    expect(onSelect.mock.calls.map(([id]) => id as string)).toEqual([
      'code',
      'prompt',
      'prompt',
      'speech',
      'speech',
    ]);

    await user.tab({ shift: true });
    await user.tab();
    expect(first).toHaveFocus();
  });

  it('selects on click', async () => {
    const user = userEvent.setup();
    render(<Session />);
    await user.click(screen.getByRole('button', { name: /^Test run/ }));
    expect(screen.getByRole('button', { name: /^Test run/ })).toHaveAttribute(
      'aria-current',
      'true',
    );
    expect(screen.getByRole('button', { name: /^Test run/ })).toHaveAttribute('tabindex', '0');
  });
});
