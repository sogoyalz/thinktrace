import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axeViolations } from '../../test/axe.ts';
import { MicCheck } from './MicCheck.tsx';
import { MicError, type MicSource, levelFromSamples } from '../../lib/recorder/microphone.ts';

function fakeMicrophone(levels: readonly number[]) {
  let index = 0;
  const source: MicSource & { stopped: number } = {
    stopped: 0,
    level: () => levels[Math.min(index++, levels.length - 1)] ?? 0,
    stop: () => {
      source.stopped += 1;
    },
  };
  return { source, open: vi.fn(() => Promise.resolve(source)) };
}

describe('levelFromSamples', () => {
  it('maps loudness onto 0–1, with speech in the middle', () => {
    expect(levelFromSamples(new Float32Array(0))).toBe(0);
    expect(levelFromSamples(new Float32Array(128))).toBe(0);
    expect(levelFromSamples(new Float32Array(128).fill(1))).toBe(1);
    expect(levelFromSamples(new Float32Array(128).fill(0.03))).toBeCloseTo(0.49, 1);
    expect(levelFromSamples(new Float32Array(128).fill(0.0001))).toBe(0);
  });
});

describe('MicCheck', () => {
  it('asks for the microphone only when clicked, and says when it hears you', async () => {
    const mic = fakeMicrophone([0.1, 0.2, 0.7]);
    const user = userEvent.setup();
    render(<MicCheck open={mic.open} />);
    expect(mic.open).not.toHaveBeenCalled();
    expect(screen.getByText(/Nothing is recorded during this check/)).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Check my microphone' }));
    expect(mic.open).toHaveBeenCalledTimes(1);
    expect(await screen.findByRole('meter', { name: 'Microphone level' })).toBeVisible();
    expect(await screen.findByText('We can hear you. Your microphone works.')).toBeVisible();
    expect(screen.getByRole('meter')).toHaveAttribute('aria-valuenow', '70');
    await user.click(screen.getByRole('button', { name: 'Stop the check' }));
    expect(mic.source.stopped).toBe(1);
    expect(screen.queryByRole('meter')).not.toBeInTheDocument();
  });

  it('releases the microphone when the page is left', async () => {
    const mic = fakeMicrophone([0.1]);
    const user = userEvent.setup();
    const { unmount } = render(<MicCheck open={mic.open} />);
    await user.click(screen.getByRole('button', { name: 'Check my microphone' }));
    await screen.findByRole('meter');
    unmount();
    expect(mic.source.stopped).toBe(1);
  });

  it.each([
    ['blocked', /blocked for this site/],
    ['missing', /No microphone was found/],
    ['unsupported', /This browser cannot use a microphone/],
    ['failed', /could not be started/],
  ] as const)('explains a %s microphone and offers to try again', async (problem, message) => {
    const user = userEvent.setup();
    render(<MicCheck open={() => Promise.reject(new MicError(problem))} />);
    await user.click(screen.getByRole('button', { name: 'Check my microphone' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(message);
    expect(screen.getByRole('button', { name: 'Try again' })).toBeVisible();
  });

  it('has no accessibility violations while listening', async () => {
    const mic = fakeMicrophone([0.5]);
    const user = userEvent.setup();
    const { container } = render(<MicCheck open={mic.open} />);
    await user.click(screen.getByRole('button', { name: 'Check my microphone' }));
    await screen.findByRole('meter');
    expect(await axeViolations(container)).toEqual([]);
  });
});
