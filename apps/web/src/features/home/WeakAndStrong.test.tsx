import { act, fireEvent, screen, waitFor } from '@testing-library/react';
import script from '../../../../../content/audio/scripts/course-03-initial-approach.json';
import { HEALTH, apiError, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { renderRoutes } from '../../test/render.tsx';
import { ANSWERS } from './answers.ts';
import { WeakAndStrong } from './WeakAndStrong.tsx';

function setup(audioPublic = true) {
  signedInAs(null, {
    'GET /health': () =>
      Response.json({ ...HEALTH, flags: { ...HEALTH.flags, audio_public: audioPublic } }),
    'GET /api/v1/me/settings': () => apiError(401, 'not_signed_in'),
  });
  const play = vi.spyOn(HTMLMediaElement.prototype, 'play');
  const view = renderRoutes([{ path: '/', element: <WeakAndStrong /> }], '/');
  const audio = () => play.mock.contexts.at(-1) as HTMLAudioElement;
  return { ...view, play, audio };
}

const button = (name: string) => screen.getByRole('button', { name });
const current = () =>
  screen.getAllByRole('listitem').findIndex((item) => item.hasAttribute('aria-current'));

it('says the same words as the lesson it comes from', () => {
  for (const { turn } of ANSWERS) {
    const original = script.turns.find((item) => item.id === turn.id);
    expect(original?.text).toBe(turn.text);
    expect(original?.speaker).toBe(turn.speaker_role);
  }
});

it('plays the weak answer and then the strong one to a visitor without an account', async () => {
  const { container, play, audio } = setup();
  await screen.findByRole('button', { name: 'Hear the difference' });
  expect(await axeViolations(container)).toEqual([]);
  // Never by itself.
  expect(play).not.toHaveBeenCalled();
  expect(current()).toBe(-1);

  // Pressed before the site has said that sound is allowed, it still ends up with sound.
  fireEvent.click(button('Hear the difference'));
  await waitFor(() => {
    expect(play).toHaveBeenCalled();
  });
  expect(audio().src).toContain('/api/v1/audio/course-03-initial-approach-02');
  expect(current()).toBe(0);

  act(() => {
    audio().dispatchEvent(new Event('ended'));
  });
  expect(audio().src).toContain('/api/v1/audio/course-03-initial-approach-03');
  expect(current()).toBe(1);

  fireEvent.click(button('Pause'));
  expect(audio().paused).toBe(true);
  fireEvent.click(button('Hear the difference'));
  act(() => {
    audio().dispatchEvent(new Event('ended'));
  });
  fireEvent.click(button('Hear them again'));
  expect(audio().src).toContain('-02');
});

it('plays one answer from its own button, and stops there', async () => {
  const { play, audio } = setup();
  await screen.findByRole('button', { name: 'Hear the difference' });
  fireEvent.click(button('Play the weak answer alone'));
  await waitFor(() => {
    expect(play).toHaveBeenCalled();
  });
  expect(audio().src).toContain('-02');
  act(() => {
    audio().dispatchEvent(new Event('ended'));
  });
  expect(current()).toBe(-1);
  expect(button('Hear them again')).toBeVisible();
  fireEvent.click(button('Play the strong answer alone'));
  expect(audio().src).toContain('-03');
});

it('follows the words where there is no sound, and says so', async () => {
  const { play } = setup(false);
  expect(await screen.findByText(/There is no sound here/)).toBeVisible();
  fireEvent.click(button('Hear the difference'));
  expect(current()).toBe(0);
  expect(play).not.toHaveBeenCalled();
});
