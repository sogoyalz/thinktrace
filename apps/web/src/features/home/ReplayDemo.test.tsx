import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axeViolations } from '../../test/axe.ts';
import { ReplayDemo } from './ReplayDemo.tsx';
import { EXAMPLE_PROBLEM, EXAMPLE_STEPS } from './exampleSession.ts';

function codePanel() {
  return screen.getByRole('region', { name: /The code at/ });
}

describe('ReplayDemo', () => {
  it('starts paused on the first moment, with no code yet', () => {
    render(<ReplayDemo />);
    expect(screen.getByRole('status')).toHaveTextContent(
      'Moment 1 of 10, 0:00: The interviewer sets the problem',
    );
    expect(screen.getByText(EXAMPLE_PROBLEM)).toBeVisible();
    expect(within(codePanel()).getByText('No code yet.')).toBeVisible();
    expect(screen.getByRole('button', { name: 'Play' })).toBeVisible();
    expect(screen.getByRole('button', { name: 'Previous' })).toHaveAttribute(
      'aria-disabled',
      'true',
    );
  });

  it('shows the code, the changed lines and the test results at a chosen moment', async () => {
    const user = userEvent.setup();
    render(<ReplayDemo />);
    await user.click(screen.getByRole('button', { name: /Test run at 0:21/ }));
    expect(codePanel()).toHaveAccessibleName('The code at 0:21');
    expect(within(codePanel()).getByText('2 of 3 tests pass')).toBeVisible();
    expect(within(codePanel()).getByText(/gave \[0, 0\]/)).toBeVisible();

    await user.click(screen.getByRole('button', { name: /Code edit at 0:35/ }));
    expect(within(codePanel()).getByText(/range\(i \+ 1, len\(nums\)\)/)).toHaveTextContent(
      '(changed)',
    );
    expect(screen.getByText(/It used the same number twice/)).toBeVisible();
  });

  it('steps with Next and Previous, and with the arrow keys on the timeline', async () => {
    const user = userEvent.setup();
    render(<ReplayDemo />);
    await user.click(screen.getByRole('button', { name: 'Next' }));
    expect(screen.getByRole('status')).toHaveTextContent('Moment 2 of 10');
    await user.click(screen.getByRole('button', { name: 'Previous' }));
    expect(screen.getByRole('status')).toHaveTextContent('Moment 1 of 10');
    screen.getByRole('button', { name: /Interviewer prompt at 0:00/ }).focus();
    await user.keyboard('{End}');
    expect(screen.getByRole('status')).toHaveTextContent('Moment 10 of 10');
    expect(screen.getByRole('button', { name: 'Next' })).toHaveAttribute('aria-disabled', 'true');
    expect(screen.getByRole('button', { name: 'Play again' })).toBeVisible();
  });

  it('plays through to the end and stops', async () => {
    const user = userEvent.setup();
    render(<ReplayDemo stepMs={5} />);
    await user.click(screen.getByRole('button', { name: 'Play' }));
    expect(screen.getByRole('button', { name: 'Pause' })).toBeVisible();
    expect(
      await screen.findByRole('button', { name: 'Play again' }, { timeout: 2000 }),
    ).toBeVisible();
    expect(screen.getByRole('status')).toHaveTextContent(`Moment ${String(EXAMPLE_STEPS.length)}`);
  });

  it('has no accessibility violations', async () => {
    const user = userEvent.setup();
    const { container } = render(<ReplayDemo />);
    await user.click(screen.getByRole('button', { name: /Code edit at 0:35/ }));
    expect(await axeViolations(container)).toEqual([]);
  });
});
