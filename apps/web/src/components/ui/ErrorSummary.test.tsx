import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axeViolations } from '../../test/axe.ts';
import { ErrorSummary } from './ErrorSummary.tsx';

const PROBLEMS = [
  { fieldId: 'field-email', message: 'Enter your e-mail address.' },
  { fieldId: 'field-password', message: 'Choose a password.' },
];

function Form({ focusKey }: { readonly focusKey: number }) {
  return (
    <>
      <ErrorSummary problems={PROBLEMS} focusKey={focusKey} message="Please check the form." />
      <label htmlFor="field-email">E-mail</label>
      <input id="field-email" />
      <label htmlFor="field-password">Password</label>
      <input id="field-password" />
    </>
  );
}

describe('ErrorSummary', () => {
  it('takes focus each time the key changes, and not on 0', () => {
    const { rerender } = render(<Form focusKey={0} />);
    const summary = screen.getByRole('heading', { name: 'There is a problem' }).parentElement;
    expect(summary).not.toHaveFocus();
    rerender(<Form focusKey={1} />);
    expect(summary).toHaveFocus();
    screen.getByLabelText('E-mail').focus();
    rerender(<Form focusKey={2} />);
    expect(summary).toHaveFocus();
  });

  it('links each problem to its field', async () => {
    const user = userEvent.setup();
    render(<Form focusKey={1} />);
    expect(screen.getByText('Please check the form.')).toBeInTheDocument();
    await user.click(screen.getByRole('link', { name: 'Choose a password.' }));
    expect(screen.getByLabelText('Password')).toHaveFocus();
    expect(window.location.hash).toBe('');
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<Form focusKey={1} />);
    expect(await axeViolations(container)).toEqual([]);
  });
});
