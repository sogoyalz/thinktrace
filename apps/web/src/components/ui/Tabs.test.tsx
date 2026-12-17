import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axeViolations } from '../../test/axe.ts';
import { Tabs } from './Tabs.tsx';

const ITEMS = [
  { id: 'problem', label: 'Problem', content: <p>Find two numbers that add up to the target.</p> },
  { id: 'tests', label: 'Tests', content: <p>3 visible tests.</p> },
  { id: 'notes', label: 'Notes', content: <p>Your notes.</p> },
];

describe('Tabs', () => {
  it('shows one panel, labelled by its tab', async () => {
    const { container } = render(<Tabs label="Problem details" items={ITEMS} />);
    expect(screen.getByRole('tablist', { name: 'Problem details' })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'Problem' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tabpanel', { name: 'Problem' })).toHaveTextContent('Find two numbers');
    expect(screen.queryByText('3 visible tests.')).not.toBeVisible();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('is one tab stop; arrows move and wrap, Home and End jump', async () => {
    const user = userEvent.setup();
    render(<Tabs label="Problem details" items={ITEMS} />);
    await user.tab();
    expect(screen.getByRole('tab', { name: 'Problem' })).toHaveFocus();
    expect(screen.getByRole('tab', { name: 'Tests' })).toHaveAttribute('tabindex', '-1');

    await user.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: 'Tests' })).toHaveFocus();
    expect(screen.getByRole('tabpanel')).toHaveTextContent('3 visible tests.');

    await user.keyboard('{End}');
    expect(screen.getByRole('tab', { name: 'Notes' })).toHaveFocus();
    await user.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: 'Problem' })).toHaveFocus();
    await user.keyboard('{ArrowLeft}');
    expect(screen.getByRole('tab', { name: 'Notes' })).toHaveFocus();
    await user.keyboard('{Home}');
    expect(screen.getByRole('tab', { name: 'Problem' })).toHaveFocus();

    await user.tab();
    expect(screen.getByRole('tabpanel', { name: 'Problem' })).toHaveFocus();
  });

  it('can be controlled', async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    render(<Tabs label="Details" items={ITEMS} selectedId="tests" onSelect={onSelect} />);
    expect(screen.getByRole('tab', { name: 'Tests' })).toHaveAttribute('aria-selected', 'true');
    await user.click(screen.getByRole('tab', { name: 'Notes' }));
    expect(onSelect).toHaveBeenCalledWith('notes');
    expect(screen.getByRole('tab', { name: 'Tests' })).toHaveAttribute('aria-selected', 'true');
  });
});
