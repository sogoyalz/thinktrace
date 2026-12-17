import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axeViolations } from '../../test/axe.ts';
import { Tooltip } from './Tooltip.tsx';

function Example() {
  return (
    <Tooltip content="Runs the visible tests only">
      <button type="button">Run</button>
    </Tooltip>
  );
}

describe('Tooltip', () => {
  it('describes its trigger and appears on keyboard focus after a short delay', async () => {
    const user = userEvent.setup();
    const { container } = render(<Example />);
    const button = screen.getByRole('button', { name: 'Run' });
    expect(button).toHaveAccessibleDescription('Runs the visible tests only');
    await user.tab();
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
    expect(await screen.findByRole('tooltip')).toHaveTextContent('Runs the visible tests only');
    expect(await axeViolations(container)).toEqual([]);
  });

  it('closes with Escape, keeps focus, and closes on blur', async () => {
    const user = userEvent.setup();
    render(<Example />);
    await user.tab();
    await screen.findByRole('tooltip');
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
    expect(screen.getByRole('button')).toHaveFocus();

    await user.hover(screen.getByRole('button'));
    await screen.findByRole('tooltip');
    await user.tab();
    await user.unhover(screen.getByRole('button'));
    await waitFor(() => {
      expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
    });
  });
});
