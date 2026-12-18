import { act, fireEvent, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { Lesson } from '../../features/learn/api.ts';
import { useListening } from '../../features/learn/listening.ts';
import { HEALTH, LEARNER, SETTINGS, apiError, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { CHAPTER, FakeLessons, INTERVIEW } from '../../test/learn.ts';
import { renderRoutes } from '../../test/render.tsx';
import { LessonPage } from './LessonPage.tsx';

const LISTENER = { ...LEARNER, can_play_audio: true };
type User = Parameters<typeof signedInAs>[0];

interface Options {
  readonly user?: User;
  readonly url?: string;
  readonly settings?: Partial<Record<keyof typeof SETTINGS, unknown>>;
}

function setup(lesson: Lesson = INTERVIEW, options: Options = {}) {
  const server = new FakeLessons(lesson);
  signedInAs(options.user === undefined ? LEARNER : options.user, {
    ...server.handlers(),
    'GET /api/v1/me/settings': () => Response.json({ ...SETTINGS, ...options.settings }),
  });
  const play = vi.spyOn(HTMLMediaElement.prototype, 'play');
  const view = renderRoutes(
    [
      { path: '/learn', element: <h1>Learn page</h1> },
      { path: '/learn/:kind/:lessonId', element: <LessonPage /> },
    ],
    options.url ?? `/learn/${lesson.module_kind}/${lesson.id}`,
  );
  /** The element the player made, once it has played. */
  const audio = () => play.mock.contexts.at(-1) as HTMLAudioElement;
  return { ...view, server, play, audio };
}

const turns = () => within(screen.getByRole('list', { name: 'Turns' })).getAllByRole('listitem');
const currentTurn = () => turns().findIndex((item) => item.hasAttribute('aria-current')) + 1;
const button = (name: string) => screen.getByRole('button', { name });

function passTime(ms: number) {
  act(() => {
    vi.advanceTimersByTime(ms);
  });
}

async function opened() {
  await screen.findByRole('button', { name: 'Play' });
}

/** Waits until the player knows this learner may hear the lesson. */
async function openedWithSound() {
  await screen.findByRole('button', { name: 'Sound' });
}

beforeEach(() => {
  useListening.setState({ rate: null, captions: null, audio: null });
});

describe('reading a lesson', () => {
  it('shows every turn with its speaker, and marks the current one', async () => {
    const { container, play } = setup();
    await opened();
    expect(
      screen.getByRole('heading', { level: 1, name: 'Pair Sum: flawed start and recovery' }),
    ).toBeVisible();
    const [first, second, third] = turns() as [HTMLElement, HTMLElement, HTMLElement];
    expect(first).toHaveTextContent('InterviewerFind two values that add up.');
    expect(second).toHaveTextContent('Candidate');
    expect(second).toHaveTextContent('Mistake, made on purpose');
    expect(third).toHaveTextContent('CandidateA map keeps the positions.');
    expect(first).toHaveAttribute('aria-current', 'step');
    expect(second).not.toHaveAttribute('aria-current');
    // Never by itself.
    expect(play).not.toHaveBeenCalled();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('plays through the turns as text when there is no audio, at the chosen speed', async () => {
    const { play } = setup();
    await opened();
    expect(await screen.findByText(/Audio is not available yet/)).toBeVisible();
    expect(screen.queryByRole('button', { name: 'Sound' })).not.toBeInTheDocument();
    fireEvent.change(screen.getByRole('combobox', { name: 'Speed' }), { target: { value: '2' } });

    vi.useFakeTimers();
    fireEvent.click(button('Play'));
    // 2 seconds of speech and a short gap, at double speed.
    passTime(1_290);
    expect(currentTurn()).toBe(1);
    passTime(20);
    expect(currentTurn()).toBe(2);
    fireEvent.click(button('Pause'));
    passTime(60_000);
    expect(currentTurn()).toBe(2);
    fireEvent.click(button('Play'));
    passTime(1_300);
    expect(currentTurn()).toBe(3);
    passTime(1_300);
    fireEvent.click(button('Play again'));
    expect(currentTurn()).toBe(1);
    expect(play).not.toHaveBeenCalled();
  });

  it('reads out the turn it moves to', async () => {
    const user = userEvent.setup();
    setup();
    await opened();
    expect(screen.queryByText(/^Turn 2\. Candidate/)).not.toBeInTheDocument();
    await user.click(button('Next'));
    expect(screen.getByText('Turn 2. Candidate: I would sort the list.')).toBeInTheDocument();
  });

  it('shows the code from the turn it belongs to', async () => {
    const user = userEvent.setup();
    setup();
    await opened();
    expect(screen.getByText('No code yet. The candidate starts writing at turn 3.')).toBeVisible();
    await user.click(button('Go to turn 3'));
    expect(screen.getByRole('group', { name: 'Code, in Python' })).toHaveTextContent('seen = {}');
    expect(screen.getByText('6 of 6 tests pass')).toBeVisible();
  });

  it('links to the other versions of the problem and to practising it', async () => {
    setup();
    const nav = await screen.findByRole('navigation', { name: 'Keep going' });
    expect(
      await within(nav).findByRole('link', { name: 'Pair Sum: worked interview' }),
    ).toHaveAttribute('href', '/learn/interviews/pair-sum-good');
    expect(nav).toHaveTextContent('Strong answer: Pair Sum: worked interview (compare it');
    expect(nav).not.toHaveTextContent('All Subsets');
    expect(within(nav).getByRole('link', { name: 'practise Pair Sum yourself' })).toHaveAttribute(
      'href',
      '/practice/pair-sum/setup',
    );
  });

  it('opens at the right address when the link names another section', async () => {
    const { router } = setup(INTERVIEW, { url: `/learn/course/${INTERVIEW.id}` });
    await opened();
    expect(router.state.location.pathname).toBe(`/learn/interviews/${INTERVIEW.id}`);
  });

  it('says when there is no such lesson', async () => {
    signedInAs(LEARNER, {
      'GET /api/v1/lessons/nope': () => apiError(404, 'lesson_not_found'),
    });
    renderRoutes(
      [{ path: '/learn/:kind/:lessonId', element: <LessonPage /> }],
      '/learn/course/nope',
    );
    expect(await screen.findByRole('heading', { name: 'Lesson not found' })).toBeVisible();
    expect(screen.getByRole('link', { name: 'See all lessons' })).toHaveAttribute('href', '/learn');
  });
});

describe('keyboard', () => {
  it('moves with K, J, L and R while focus is in the player, and nowhere else', async () => {
    const user = userEvent.setup();
    setup();
    await opened();
    await user.keyboard('l');
    expect(currentTurn()).toBe(1);

    button('Repeat').focus();
    await user.keyboard('l');
    expect(currentTurn()).toBe(2);
    await user.keyboard('l');
    await user.keyboard('l');
    expect(currentTurn()).toBe(3);
    await user.keyboard('j');
    expect(currentTurn()).toBe(2);
    await user.keyboard('k');
    expect(button('Pause')).toBeVisible();
    await user.keyboard('k');
    expect(button('Play')).toBeVisible();
    await user.keyboard('r');
    expect(button('Pause')).toBeVisible();
    expect(currentTurn()).toBe(2);
    // With a modifier the key is the browser's or the screen reader's.
    await user.keyboard('{Control>}l{/Control}');
    expect(currentTurn()).toBe(2);
    // In the speed list, letters choose an option.
    screen.getByRole('combobox', { name: 'Speed' }).focus();
    await user.keyboard('l');
    expect(currentTurn()).toBe(2);
  });

  it('reaches every control with Tab and presses it with Enter or Space', async () => {
    const user = userEvent.setup();
    setup();
    await opened();
    button('Previous').focus();
    await user.tab();
    await user.keyboard(' ');
    expect(button('Pause')).toHaveFocus();
    await user.tab();
    await user.keyboard('{Enter}');
    expect(currentTurn()).toBe(2);
  });
});

describe('sound', () => {
  it('plays each clip in turn, and only after Play is pressed', async () => {
    const user = userEvent.setup();
    const { play, audio } = setup(INTERVIEW, {
      user: LISTENER,
      settings: { playback_rate: 1.25 },
    });
    await openedWithSound();
    expect(play).not.toHaveBeenCalled();
    await user.click(button('Play'));
    expect(audio().src).toMatch(/\/api\/v1\/audio\/ps-01$/);
    expect(audio().playbackRate).toBe(1.25);
    fireEvent.ended(audio());
    expect(currentTurn()).toBe(2);
    expect(audio().src).toMatch(/ps-02$/);
    fireEvent.ended(audio());
    fireEvent.ended(audio());
    expect(button('Play again')).toBeVisible();
    expect(currentTurn()).toBe(3);
  });

  it('pauses, carries on, and repeats a turn from its start', async () => {
    const user = userEvent.setup();
    const { audio } = setup(INTERVIEW, { user: LISTENER });
    await openedWithSound();
    await user.click(button('Play'));
    audio().currentTime = 1.5;
    await user.click(button('Pause'));
    expect(audio().paused).toBe(true);
    await user.click(button('Play'));
    expect(audio().currentTime).toBe(1.5);
    await user.click(button('Repeat'));
    expect(audio().currentTime).toBe(0);
    expect(currentTurn()).toBe(1);
    // A headphone button stops the clip itself; the page follows.
    act(() => {
      audio().pause();
    });
    expect(button('Play')).toBeVisible();
  });

  it('carries on as text when a clip cannot be played, says so, and can try again', async () => {
    const { container, play, audio } = setup(INTERVIEW, { user: LISTENER });
    await openedWithSound();
    vi.useFakeTimers();
    fireEvent.click(button('Play'));
    fireEvent.error(audio());
    expect(
      screen.getByText('The audio could not be played, so the lesson carries on as text.'),
    ).toBeVisible();
    expect(button('Pause')).toBeVisible();
    passTime(2_700);
    expect(currentTurn()).toBe(2);
    expect(play).toHaveBeenCalledTimes(1);
    vi.useRealTimers();
    expect(await axeViolations(container)).toEqual([]);

    fireEvent.click(button('Try the audio again'));
    expect(audio().src).toMatch(/ps-02$/);
    expect(play).toHaveBeenCalledTimes(2);
    expect(screen.queryByText(/could not be played/)).not.toBeInTheDocument();
  });

  it('stops, and does not give up on sound, when the browser wants a click first', async () => {
    const user = userEvent.setup();
    const { play } = setup(INTERVIEW, { user: LISTENER });
    await openedWithSound();
    play.mockRejectedValueOnce(new DOMException('click first', 'NotAllowedError'));
    await user.click(button('Play'));
    expect(await screen.findByRole('button', { name: 'Play' })).toBeVisible();
    expect(screen.queryByText(/could not be played/)).not.toBeInTheDocument();
  });

  it('can be turned off, and the words can be hidden only while there is sound', async () => {
    const user = userEvent.setup();
    const { play } = setup(INTERVIEW, { user: LISTENER, settings: { captions_on: false } });
    await openedWithSound();
    await waitFor(() => {
      expect(screen.queryByText('I would sort the list.')).not.toBeInTheDocument();
    });
    await user.click(button('Captions'));
    expect(screen.getByText('I would sort the list.')).toBeVisible();
    await user.click(button('Captions'));
    await user.click(button('Sound'));
    expect(button('Sound')).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByText('I would sort the list.')).toBeVisible();
    await user.click(button('Play'));
    expect(play).not.toHaveBeenCalled();
  });

  it('stays off when the learner turned lesson audio off in Settings', async () => {
    const user = userEvent.setup();
    const { play } = setup(INTERVIEW, { user: LISTENER, settings: { audio_enabled: false } });
    await openedWithSound();
    await waitFor(() => {
      expect(button('Sound')).toHaveAttribute('aria-pressed', 'false');
    });
    await user.click(button('Play'));
    expect(play).not.toHaveBeenCalled();
  });

  it('is there for visitors who are not signed in, once audio is public', async () => {
    const server = new FakeLessons(INTERVIEW);
    signedInAs(null, {
      ...server.handlers(),
      'GET /health': () =>
        Response.json({ ...HEALTH, flags: { ...HEALTH.flags, audio_public: true } }),
    });
    renderRoutes(
      [{ path: '/learn/:kind/:lessonId', element: <LessonPage /> }],
      `/learn/interviews/${INTERVIEW.id}`,
    );
    await openedWithSound();
    expect(button('Sound')).toHaveAttribute('aria-pressed', 'true');
  });
});

describe('the learner’s place', () => {
  it('is saved once the learner stays on a turn, and not on opening', async () => {
    const { server } = setup();
    await opened();
    await screen.findByText('Your place is saved as you go.');
    vi.useFakeTimers({ shouldAdvanceTime: true });
    passTime(5_000);
    expect(server.saved).toEqual([]);
    fireEvent.click(button('Next'));
    fireEvent.click(button('Next'));
    passTime(1_000);
    await waitFor(() => {
      expect(server.saved).toEqual([{ last_turn_index: 2 }]);
    });
  });

  it('is saved at once on leaving the page', async () => {
    const { server, router } = setup();
    await opened();
    await screen.findByText('Your place is saved as you go.');
    fireEvent.click(button('Next'));
    await act(() => router.navigate('/learn'));
    await waitFor(() => {
      expect(server.saved).toEqual([{ last_turn_index: 1 }]);
    });
  });

  it('is where the lesson opens, with a way back to the start', async () => {
    const user = userEvent.setup();
    setup({ ...INTERVIEW, progress: { last_turn_index: 2, completed_at: null } });
    await opened();
    expect(currentTurn()).toBe(3);
    expect(screen.getByText(/You left off at turn 3\./)).toBeVisible();
    await user.click(button('Start from the beginning'));
    expect(currentTurn()).toBe(1);
    expect(screen.queryByText(/You left off/)).not.toBeInTheDocument();
  });

  it('still opens when the lesson has become shorter', async () => {
    setup({ ...INTERVIEW, progress: { last_turn_index: 40, completed_at: null } });
    await opened();
    expect(currentTurn()).toBe(3);
  });

  it('can be marked complete and taken back', async () => {
    const user = userEvent.setup();
    const { server } = setup();
    await opened();
    await user.click(await screen.findByRole('button', { name: 'Mark as complete' }));
    await user.click(await screen.findByRole('button', { name: 'Mark as not complete' }));
    expect(await screen.findByRole('button', { name: 'Mark as complete' })).toBeVisible();
    expect(server.saved).toEqual([
      { last_turn_index: 0, completed: true },
      { last_turn_index: 0, completed: false },
    ]);
  });

  it('starts a completed lesson from the beginning', async () => {
    setup({
      ...INTERVIEW,
      progress: { last_turn_index: 2, completed_at: '2026-12-10T10:00:00Z' },
    });
    await opened();
    expect(currentTurn()).toBe(1);
    expect(screen.getByText('Complete')).toBeVisible();
  });

  it('says when it could not be saved, and tries again at the next turn', async () => {
    const { server } = setup();
    await opened();
    await screen.findByText('Your place is saved as you go.');
    server.refuse = () => apiError(503, 'unavailable');
    fireEvent.click(button('Next'));
    expect(await screen.findByText(/could not be saved/, {}, { timeout: 3_000 })).toBeVisible();
    server.refuse = null;
    fireEvent.click(button('Next'));
    await waitFor(
      () => {
        expect(server.saved).toEqual([{ last_turn_index: 2 }]);
      },
      { timeout: 3_000 },
    );
    expect(await screen.findByText('Your place is saved as you go.')).toBeVisible();
  });

  it('asks visitors to sign in, and sends nothing for them', async () => {
    const user = userEvent.setup();
    const { server, router } = setup(INTERVIEW, { user: null });
    await opened();
    expect(await screen.findByRole('link', { name: 'Sign in' })).toHaveAttribute(
      'href',
      `/login?next=${encodeURIComponent(`/learn/interviews/${INTERVIEW.id}`)}`,
    );
    await user.click(button('Next'));
    await act(() => router.navigate('/learn'));
    expect(server.saved).toEqual([]);
    expect(screen.queryByRole('button', { name: 'Mark as complete' })).not.toBeInTheDocument();
  });
});

describe('a course chapter', () => {
  it('labels the examples and keeps an answer to the exercise in this browser', async () => {
    const user = userEvent.setup();
    const { container, unmount } = setup(CHAPTER);
    await opened();
    expect(screen.getByRole('heading', { level: 1, name: 'Initial approach' })).toBeVisible();
    expect(turns()[1]).toHaveTextContent('Weak example');
    expect(turns()[2]).toHaveTextContent('Strong example');
    expect(screen.queryByRole('heading', { name: 'The code' })).not.toBeInTheDocument();
    expect(await screen.findByRole('link', { name: 'Thinking aloud' })).toHaveAttribute(
      'href',
      '/learn/course/course-04-thinking-aloud',
    );
    const answer = await screen.findByRole('textbox', { name: /Your answer/ });
    expect(screen.getByText('State an approach in two sentences.')).toBeVisible();
    await user.type(answer, 'Check every pair first.');
    expect(await axeViolations(container)).toEqual([]);
    unmount();

    const again = setup(CHAPTER);
    expect(await screen.findByRole('textbox', { name: /Your answer/ })).toHaveValue(
      'Check every pair first.',
    );
    // Another account on this computer does not see it.
    again.unmount();
    setup(CHAPTER, { user: { ...LEARNER, id: '00000000-0000-4000-8000-000000000009' } });
    expect(await screen.findByRole('textbox', { name: /Your answer/ })).toHaveValue('');
  });
});
