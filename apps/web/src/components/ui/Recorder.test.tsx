import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { axeViolations } from '../../test/axe.ts';
import { Recorder, type RecorderState } from './Recorder.tsx';

function Harness({
  initial = 'idle',
  level = 0.4,
}: {
  readonly initial?: RecorderState;
  readonly level?: number;
}) {
  const [state, setState] = useState<RecorderState>(initial);
  const [consented, setConsented] = useState(false);
  return (
    <Recorder
      state={state}
      level={level}
      elapsedMs={65_000}
      consented={consented}
      onConsentChange={setConsented}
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
    expect(
      screen.getByRole('checkbox', { name: 'I agree to record my voice for this session' }),
    ).toBeChecked();
    expect(start).toBeEnabled();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('says in words that it is recording, and stops', async () => {
    const user = userEvent.setup();
    render(<Harness />);
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', { name: 'Start recording' }));
    expect(screen.getByRole('status')).toHaveTextContent('Recording');
    expect(screen.getByRole('status')).toHaveTextContent('1 minute 5 seconds');
    expect(screen.getByRole('checkbox')).toBeDisabled();
    expect(screen.getByRole('meter', { name: 'Microphone level' })).toHaveAttribute(
      'aria-valuenow',
      '40',
    );
    await user.click(screen.getByRole('button', { name: 'Stop recording' }));
    expect(screen.getByRole('status')).toHaveTextContent('Recording stopped');
    expect(screen.getByRole('button', { name: 'Record again' })).toBeEnabled();
    expect(screen.getByRole('meter')).toHaveAttribute('aria-valuetext', 'Off');
  });

  it('explains a blocked microphone', () => {
    render(<Harness initial="blocked" />);
    expect(screen.getByRole('status')).toHaveTextContent('The microphone is blocked');
    expect(screen.getByText(/Allow microphone access/)).toBeInTheDocument();
  });
});
