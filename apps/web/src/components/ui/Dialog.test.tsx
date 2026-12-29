import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { axeViolations } from '../../test/axe.ts';
import { Button } from './Button.tsx';
import { Dialog } from './Dialog.tsx';

function EndSession({ onEnd = () => undefined }: { readonly onEnd?: () => void }) {
  const [open, setOpen] = useState(false);
  return (
    <div>
      <Button
        onClick={() => {
          setOpen(true);
        }}
      >
        End session
      </Button>
      <Dialog
        open={open}
        onClose={() => {
          setOpen(false);
        }}
        title="End this session?"
        description="Your code and notes are saved."
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => {
                setOpen(false);
              }}
            >
              Keep going
            </Button>
            <Button onClick={onEnd}>End session now</Button>
          </>
        }
      />
    </div>
  );
}

describe('Dialog', () => {
  it('opens as a named modal dialog', async () => {
    const user = userEvent.setup();
    const { container } = render(<EndSession />);
    await user.click(screen.getByRole('button', { name: 'End session' }));
    const dialog = screen.getByRole('dialog', { name: 'End this session?' });
    expect(dialog).toHaveAttribute('open');
    expect(dialog).toHaveAccessibleDescription('Your code and notes are saved.');
    expect(await axeViolations(container)).toEqual([]);
  });

  it('returns focus to what was tapped when the browser gave the focus to the page (Safari)', async () => {
    const user = userEvent.setup();
    render(
      <main tabIndex={-1}>
        <EndSession />
      </main>,
    );
    const opener = screen.getByRole('button', { name: 'End session' });
    screen.getByRole('main').focus();
    fireEvent.click(opener); // a click that moves no focus
    await user.click(screen.getByRole('button', { name: 'Keep going' }));
    expect(opener).toHaveFocus();
  });

  it('closes with Escape (the cancel event) and returns focus to the opener', async () => {
    const user = userEvent.setup();
    render(<EndSession />);
    const opener = screen.getByRole('button', { name: 'End session' });
    await user.click(opener);
    fireEvent(screen.getByRole('dialog'), new Event('cancel', { cancelable: true }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(opener).toHaveFocus();
  });

  it('closes with its close button and footer buttons', async () => {
    const user = userEvent.setup();
    const onEnd = vi.fn();
    render(<EndSession onEnd={onEnd} />);
    await user.click(screen.getByRole('button', { name: 'End session' }));
    await user.click(screen.getByRole('button', { name: 'Close' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'End session' }));
    await user.click(screen.getByRole('button', { name: 'End session now' }));
    expect(onEnd).toHaveBeenCalledOnce();
    await user.click(screen.getByRole('button', { name: 'Keep going' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });
});
