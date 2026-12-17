import { act, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { toast, useToasts } from '../../stores/toasts.ts';
import { axeViolations } from '../../test/axe.ts';
import { ToastRegion } from './Toast.tsx';

describe('ToastRegion', () => {
  it('reads information politely and errors at once', async () => {
    const { container } = render(<ToastRegion />);
    act(() => {
      toast.success('Settings saved.');
      toast.error('Your answer was not saved. Check your connection.');
    });
    expect(within(screen.getByRole('status')).getByText('Settings saved.')).toBeInTheDocument();
    expect(within(screen.getByRole('alert')).getByText(/not saved/)).toBeInTheDocument();
    expect(screen.getByRole('region', { name: 'Notifications' })).toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('closes a message with its Dismiss button', async () => {
    const user = userEvent.setup();
    render(<ToastRegion />);
    act(() => {
      toast.info('Signed out.');
    });
    await user.tab();
    expect(screen.getByRole('button', { name: 'Dismiss' })).toHaveFocus();
    await user.keyboard('{Enter}');
    expect(screen.queryByText('Signed out.')).not.toBeInTheDocument();
  });

  it('closes information after a while, but not while hovered, and never errors', () => {
    vi.useFakeTimers();
    render(<ToastRegion />);
    act(() => {
      toast.info('Copied.');
      toast.error('Upload failed.');
    });
    act(() => {
      screen
        .getByText('Copied.')
        .closest('li')
        ?.dispatchEvent(new MouseEvent('mouseover', { bubbles: true }));
    });
    act(() => {
      vi.advanceTimersByTime(10_000);
    });
    expect(screen.getByText('Copied.')).toBeInTheDocument();
    act(() => {
      screen
        .getByText('Copied.')
        .closest('li')
        ?.dispatchEvent(new MouseEvent('mouseout', { bubbles: true }));
    });
    act(() => {
      vi.advanceTimersByTime(6_000);
    });
    expect(screen.queryByText('Copied.')).not.toBeInTheDocument();
    expect(screen.getByText('Upload failed.')).toBeInTheDocument();
    expect(useToasts.getState().toasts).toHaveLength(1);
  });
});
