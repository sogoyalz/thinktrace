import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { axeViolations } from '../../test/axe.ts';
import { Recorder, type RecorderState } from './Recorder.tsx';

function Harness({
  initial = 'idle',
  level = 0.4,
  agreed = false,
}: {
  readonly initial?: RecorderState;
  readonly level?: number;
  readonly agreed?: boolean;
}) {
  const [state, setState] = useState<RecorderState>(initial);
  const [ticked, setTicked] = useState(false);
  return (
    <Recorder
      state={state}
      level={level}
      elapsedMs={65_000}
      problem={state === 'problem' ? 'The microphone is blocked for this site.' : undefined}
      {...(agreed ? {} : { consent: { text: 'What is kept.', ticked, onChange: setTicked } })}
      onStart={() => {
        setState('recording');
      }}
      onStop={() => {
        setState('stopped');
      }}
    />
  );
}

describe('Recorder', () => {
  it('cannot start until the learner agrees', async () => {
    const user = userEvent.setup();
    const { container } = render(<Harness />);
    const start = screen.getByRole('button', { name: 'Start recording' });
    expect(start).toBeDisabled();
    expect(screen.getByText(/Tick the box above/)).toBeInTheDocument();
    await user.tab();
    await user.keyboard(' ');
    const box = screen.getByRole('checkbox', { name: /records my voice/ });
    expect(box).toBeChecked();
    expect(box).toHaveAccessibleDescription('What is kept.');
    expect(start).toBeEnabled();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('says in words that it is recording, keeps the focus, and stops', async () => {
    const user = userEvent.setup();
    const { container } = render(<Harness agreed />);
    await user.tab();
    await user.keyboard('{Enter}');
    const stop = screen.getByRole('button', { name: 'Stop recording' });
    expect(stop).toHaveFocus();
    expect(screen.getByRole('status')).toHaveTextContent(/^Recording$/);
    expect(screen.getByRole('meter', { name: 'Microphone level' })).toHaveAttribute(
      'aria-valuenow',
      '40',
    );
    expect(await axeViolations(container)).toEqual([]);
    await user.keyboard('{Enter}');
    expect(screen.getByRole('status')).toHaveTextContent('Recording stopped');
    expect(screen.getByRole('button', { name: 'Start recording' })).toHaveFocus();
    expect(screen.queryByRole('meter')).not.toBeInTheDocument();
  });

  it('shows the time without announcing it every second', () => {
    render(<Harness agreed initial="recording" />);
    expect(screen.getByRole('timer')).toHaveTextContent('1 minute 5 seconds');
    expect(screen.getByRole('status')).not.toHaveTextContent('1 minute');
  });

  it('does not start twice while the browser asks for the microphone', async () => {
    const user = userEvent.setup();
    render(<Harness agreed initial="requesting" />);
    await user.click(screen.getByRole('button', { name: 'Start recording' }));
    expect(screen.getByRole('status')).toHaveTextContent('Waiting for your browser');
  });

  it('explains a problem and can try again', async () => {
    const user = userEvent.setup();
    render(<Harness agreed initial="problem" />);
    expect(screen.getByRole('alert')).toHaveTextContent('The microphone is blocked');
    await user.click(screen.getByRole('button', { name: 'Start recording' }));
    expect(screen.getByRole('status')).toHaveTextContent('Recording');
  });
});
