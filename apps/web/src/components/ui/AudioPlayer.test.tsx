import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axeViolations } from '../../test/axe.ts';
import { AudioPlayer, type Caption } from './AudioPlayer.tsx';

const CAPTIONS: Caption[] = [
  { startMs: 0, endMs: 4_000, speaker: 'Interviewer', text: 'Tell me how you would start.' },
  { startMs: 4_000, endMs: 9_000, speaker: 'Candidate', text: 'I would sort the list first.' },
  { startMs: 9_000, endMs: 20_000, speaker: 'Candidate', text: 'Then walk two pointers inward.' },
];

function audioElement(container: HTMLElement): HTMLAudioElement {
  const element = container.querySelector('audio');
  if (element === null) throw new Error('no audio element');
  return element;
}

function loadMetadata(element: HTMLAudioElement, seconds: number) {
  Object.defineProperty(element, 'duration', { configurable: true, value: seconds });
  fireEvent(element, new Event('loadedmetadata'));
}

describe('AudioPlayer', () => {
  it('never plays by itself', () => {
    const play = vi.spyOn(HTMLMediaElement.prototype, 'play');
    const { container } = render(
      <AudioPlayer title="Two pointers" src="/a.mp3" captions={CAPTIONS} />,
    );
    expect(play).not.toHaveBeenCalled();
    expect(audioElement(container)).not.toHaveAttribute('autoplay');
    expect(screen.getByRole('button', { name: 'Play' })).toBeInTheDocument();
  });

  it('plays and pauses from the button, and with K', async () => {
    const user = userEvent.setup();
    render(<AudioPlayer title="Two pointers" src="/a.mp3" captions={CAPTIONS} />);
    await user.click(screen.getByRole('button', { name: 'Play' }));
    expect(screen.getByRole('button', { name: 'Pause' })).toHaveFocus();
    await user.keyboard('k');
    expect(screen.getByRole('button', { name: 'Play' })).toBeInTheDocument();
  });

  it('shows the caption for the current moment, and can hide captions', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <AudioPlayer title="Two pointers" src="/a.mp3" captions={CAPTIONS} />,
    );
    const element = audioElement(container);
    element.currentTime = 5;
    fireEvent(element, new Event('timeupdate'));
    expect(
      screen.getByText('I would sort the list first.', { selector: 'p:not(li p)' }),
    ).toBeInTheDocument();
    const toggle = screen.getByRole('button', { name: 'Captions' });
    expect(toggle).toHaveAttribute('aria-pressed', 'true');
    await user.click(toggle);
    expect(toggle).toHaveAttribute('aria-pressed', 'false');
    expect(
      screen.queryByText('I would sort the list first.', { selector: 'p:not(li p)' }),
    ).not.toBeInTheDocument();
  });

  it('seeks with J, L, the buttons and the slider', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <AudioPlayer title="Two pointers" src="/a.mp3" captions={CAPTIONS} />,
    );
    const element = audioElement(container);
    loadMetadata(element, 20);
    const slider = screen.getByRole('slider', { name: 'Position' });
    expect(slider).toHaveAttribute('aria-valuetext', '0 seconds of 20 seconds');

    await user.click(screen.getByRole('button', { name: '+5s (forward 5 seconds)' }));
    expect(element.currentTime).toBe(5);
    await user.keyboard('l');
    expect(element.currentTime).toBe(10);
    await user.keyboard('j');
    expect(element.currentTime).toBe(5);
    await user.click(screen.getByRole('button', { name: '−5s (back 5 seconds)' }));
    expect(element.currentTime).toBe(0);
    await user.click(screen.getByRole('button', { name: '−5s (back 5 seconds)' }));
    expect(element.currentTime).toBe(0);

    fireEvent.change(slider, { target: { value: '15000' } });
    expect(element.currentTime).toBe(15);
    expect(slider).toHaveAttribute('aria-valuetext', '15 seconds of 20 seconds');
  });

  it('changes speed', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <AudioPlayer title="Two pointers" src="/a.mp3" captions={CAPTIONS} />,
    );
    await user.selectOptions(screen.getByRole('combobox', { name: 'Speed' }), '1.5×');
    expect(audioElement(container).playbackRate).toBe(1.5);
  });

  it('jumps to a line from the full transcript', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <AudioPlayer title="Two pointers" src="/a.mp3" captions={CAPTIONS} />,
    );
    loadMetadata(audioElement(container), 20);
    await user.click(screen.getByText('Show the full transcript'));
    await user.click(screen.getByRole('button', { name: '0:09 Play from here' }));
    expect(audioElement(container).currentTime).toBe(9);
  });

  it('shows the transcript instead when there is no audio', async () => {
    const { container } = render(
      <AudioPlayer
        title="Two pointers"
        src={null}
        captions={CAPTIONS}
        unavailableMessage="Audio is not public yet."
      />,
    );
    expect(container.querySelector('audio')).toBeNull();
    expect(screen.getByText('Audio is not public yet.')).toBeInTheDocument();
    expect(screen.getByText('Then walk two pointers inward.')).toBeVisible();
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <AudioPlayer title="Two pointers" src="/a.mp3" captions={CAPTIONS} />,
    );
    expect(await axeViolations(container)).toEqual([]);
  });
});
