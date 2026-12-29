/** Recording on the question page, in the practice room and in the lists, on a fake microphone. */
import { act, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { deviceRecordings } from '../../lib/recorder/store.ts';
import { QuestionPage } from '../../routes/questions/QuestionPage.tsx';
import { PracticeRoomPage } from '../../routes/practice/PracticeRoomPage.tsx';
import { apiError, type Handler, HEALTH, LEARNER, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { fakeMicrophone, FakeRecordings, removeMicrophone } from '../../test/media.ts';
import { FakeEvents, FakePython, PROBLEM, SESSION_ID, sessionDetail } from '../../test/practice.ts';
import { attempt, QUESTION, SAVED } from '../../test/questions.ts';
import { renderRoutes, renderWithRouter } from '../../test/render.tsx';
import { screenIsWide } from '../../test/screen.ts';
import type { SessionDetail } from '../practice/api.ts';
import { deviceOutbox } from '../practice/recorder/outbox.ts';
import { closeAllRecorders } from '../practice/useSessionRecorder.ts';
import { EarlierAnswers } from '../questions/EarlierAnswers.tsx';
import type { Recording } from './api.ts';
import { PendingNotice } from './PendingNotice.tsx';
import { SessionRecordings } from './SessionRecordings.tsx';
import { recordingUploads } from './uploads.ts';

let mic: ReturnType<typeof fakeMicrophone>;
let server: FakeRecordings;

beforeEach(() => {
  screenIsWide(false);
  mic = fakeMicrophone();
  server = new FakeRecordings();
  URL.createObjectURL = () => 'blob:recording';
  URL.revokeObjectURL = () => undefined;
});

afterEach(async () => {
  recordingUploads.setUser(null);
  await closeAllRecorders();
  await (await deviceOutbox()).clear(SESSION_ID);
  const store = await deviceRecordings();
  for (const recording of await store.list(LEARNER.id)) await store.remove(recording.id);
  removeMicrophone();
});

const onDevice = async () => (await deviceRecordings()).list(LEARNER.id);
const button = (name: string) => screen.findByRole('button', { name });

describe('a spoken answer', () => {
  const ATTEMPTS = `/api/v1/modules/${QUESTION.module_id}/items/${QUESTION.id}/attempts`;

  function open(extra: Record<string, Handler> = {}) {
    const api = signedInAs(
      LEARNER,
      {
        [`GET /api/v1/questions/${QUESTION.id}`]: () => Response.json(QUESTION),
        [`POST ${ATTEMPTS}`]: () => Response.json(SAVED, { status: 201 }),
        ...server.handlers(),
        ...extra,
      },
      server.handle,
    );
    const view = renderRoutes(
      [
        {
          path: '/questions/item/:itemId',
          element: <QuestionPage createWorker={() => new FakePython()} />,
        },
      ],
      `/questions/item/${QUESTION.id}`,
    );
    return { ...view, api, user: userEvent.setup() };
  }

  async function record(user: ReturnType<typeof userEvent.setup>, start: string, sound: string) {
    await user.click(await button(start));
    const stop = await button('Stop recording');
    mic.recorder().rest = sound;
    await user.click(stop);
    await button('Record it again');
  }

  it('asks for consent first, and does not open the microphone without it', async () => {
    server.agreed = false;
    const { api, container, user } = open();
    const box = await screen.findByRole('checkbox', { name: /records my voice/ });
    expect(await button('Record my answer')).toBeDisabled();
    expect(mic.open).toBe(0);
    await user.click(box);
    await user.click(await button('Record my answer'));
    await button('Stop recording');
    expect(mic.open).toBe(1);
    const consent = api.calls.find((call) => call.path === '/api/v1/me/consents' && call.body);
    expect(JSON.parse(consent?.body ?? '')).toMatchObject({ kind: 'recording', granted: true });
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  describe('before it is known whether the learner has agreed', () => {
    function openUnanswered() {
      let answer: (consents: object[]) => void = () => undefined;
      const asked = new Promise<object[]>((resolve) => {
        answer = resolve;
      });
      const opened = open({
        'GET /api/v1/me/consents': async () => Response.json(await asked),
      });
      return { ...opened, answer };
    }
    const box = () => screen.queryByRole('checkbox', { name: /records my voice/ });

    it('asks at once, so that the page does not move when the answer comes', async () => {
      server.agreed = false;
      const { answer } = openUnanswered();
      const start = await button('Record my answer');
      expect(box()).not.toBeChecked();
      expect(start).toBeDisabled();
      answer([]);
      await waitFor(() => {
        expect(box()).not.toBeChecked();
      });
      expect(start).toBeDisabled();
    });

    it('waits for the answer when the learner had agreed in this browser', async () => {
      localStorage.setItem(`thinktrace.agreed-to-recording.${LEARNER.id}`, 'yes');
      const { api, user, answer } = openUnanswered();
      const start = await button('Record my answer');
      expect(box()).toBeNull();
      expect(start).toHaveAttribute('aria-disabled', 'true');
      await user.click(start);
      expect(mic.open).toBe(0);
      expect(api.calls.filter((call) => call.path === '/api/v1/me/consents' && call.body)).toEqual(
        [],
      );
      // Withdrawn on another device in the meantime.
      answer([]);
      expect(await screen.findByRole('checkbox', { name: /records my voice/ })).not.toBeChecked();
      expect(start).toBeDisabled();
      expect(localStorage.getItem(`thinktrace.agreed-to-recording.${LEARNER.id}`)).toBeNull();
    });
  });

  it('records nothing when the consent could not be saved', async () => {
    server.agreed = false;
    const { user } = open({ 'POST /api/v1/me/consents': () => apiError(500, 'server_error') });
    await user.click(await screen.findByRole('checkbox', { name: /records my voice/ }));
    await user.click(await button('Record my answer'));
    expect(await screen.findByRole('alert')).toHaveTextContent('so nothing is recorded');
    expect(mic.open).toBe(0);
  });

  it('is recorded, recorded again, and sent with the saved answer', async () => {
    const { container, user } = open();
    act(() => {
      recordingUploads.setUser(LEARNER.id);
    });
    await record(user, 'Record my answer', 'first');
    expect(await screen.findByLabelText('Your recorded answer')).toBeInTheDocument();
    await record(user, 'Record it again', 'second');
    expect(await onDevice()).toHaveLength(1);
    expect(mic.open).toBe(0);
    expect(server.started).toEqual([]);

    await user.click(await button('Check my answer'));
    expect(await screen.findByLabelText('Your recorded answer')).toBeInTheDocument();
    expect(screen.getByText('You answered out loud.')).toBeVisible();
    expect(screen.queryByText(/^Nothing is written or recorded/)).not.toBeInTheDocument();
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await user.click(screen.getByRole('radio', { name: 'I got most of it' }));
    await user.click(await button('Save my answer'));
    await waitFor(() => {
      expect(server.finalized).toHaveLength(1);
    });
    expect(server.started).toMatchObject([{ session_id: null, segment_no: 1 }]);
    expect(server.started[0]?.attempt_id).toEqual(expect.any(String));
    expect(server.chunks.map((chunk) => chunk.text)).toEqual(['second']);
    expect(server.chunks[0]?.sha256).toMatch(/^[0-9a-f]{64}$/);
    await waitFor(async () => {
      expect(await onDevice()).toEqual([]);
    });
  });

  it('is still there after a reload, and can be deleted', async () => {
    const first = open();
    await record(first.user, 'Record my answer', 'kept');
    first.unmount();
    const { user } = open();
    expect(await screen.findByLabelText('Your recorded answer')).toBeInTheDocument();
    await user.click(await button('Delete this recording'));
    await button('Record my answer');
    expect(await onDevice()).toEqual([]);
  });

  it('keeps the first recording when a second one cannot start', async () => {
    const { user } = open();
    await record(user, 'Record my answer', 'first');
    mic.refuse = 'NotAllowedError';
    await user.click(await button('Record it again'));
    expect(await screen.findByRole('alert')).toBeVisible();
    expect(screen.getByLabelText('Your recorded answer')).toBeInTheDocument();
    expect(await onDevice()).toHaveLength(1);
  });

  it('says so when a muted microphone gives no sound, until there is some', async () => {
    const { user } = open();
    mic.loudness = 0;
    await user.click(await button('Record my answer'));
    await button('Stop recording');
    const words = /^No sound has been heard yet/;
    expect(screen.queryByText(words)).not.toBeInTheDocument();
    const now = performance.now();
    const clock = vi.spyOn(performance, 'now').mockImplementation(() => now + 9000);
    expect(await screen.findByText(words)).toBeVisible();
    mic.loudness = 0.1;
    await waitFor(() => {
      expect(screen.queryByText(words)).not.toBeInTheDocument();
    });
    clock.mockRestore();
  });

  it('stops recording when the learner checks their answer or leaves the page', async () => {
    const { user, unmount } = open();
    await user.click(await button('Record my answer'));
    await button('Stop recording');
    await user.click(await button('Check my answer'));
    await screen.findByRole('heading', { name: 'Check your answer' });
    expect(mic.open).toBe(0);
    unmount();
    const again = open();
    await again.user.click(await button('Record it again'));
    await button('Stop recording');
    expect(mic.open).toBe(1);
    again.unmount();
    await waitFor(() => {
      expect(mic.open).toBe(0);
    });
  });

  it('is not offered where the browser cannot record', async () => {
    removeMicrophone();
    open();
    await button('Check my answer');
    expect(screen.queryByRole('button', { name: 'Record my answer' })).not.toBeInTheDocument();
  });
});

describe('the microphone in the practice room', () => {
  const SPOKEN = { ...sessionDetail().settings, answer_mode: 'mic' as const };

  function open(
    detail: SessionDetail = sessionDetail({ settings: SPOKEN }),
    extra: Record<string, Handler> = {},
  ) {
    const events = new FakeEvents();
    signedInAs(
      LEARNER,
      {
        [`GET /api/v1/sessions/${SESSION_ID}`]: () => Response.json(detail),
        'GET /api/v1/problems/pair-sum': () => Response.json(PROBLEM),
        ...events.handlers(),
        ...server.handlers(),
        ...extra,
      },
      server.handle,
    );
    const view = renderRoutes(
      [
        {
          path: '/practice/session/:sessionId',
          element: <PracticeRoomPage loadEditor={null} createWorker={() => new FakePython()} />,
        },
        { path: '/practice/session/:sessionId/processing', element: <h1>Processing page</h1> },
      ],
      `/practice/session/${SESSION_ID}`,
    );
    recordingUploads.setUser(LEARNER.id);
    return { ...view, events, user: userEvent.setup() };
  }

  it('is only there when the learner chose to answer out loud', async () => {
    open(sessionDetail());
    await screen.findByRole('heading', { level: 1, name: 'Pair Sum' });
    expect(screen.queryByRole('region', { name: 'Recorder' })).not.toBeInTheDocument();
  });

  it('puts the notes away while the voice is enough, and brings them back when asked', async () => {
    const consent = (kind: string) => ({ kind, version: 'v', granted_at: '2026-12-01T10:00:00Z' });
    const { container, user } = open(sessionDetail({ settings: SPOKEN }), {
      'GET /health': () =>
        Response.json({ ...HEALTH, flags: { ...HEALTH.flags, transcription_ready: true } }),
      'GET /api/v1/me/consents': () =>
        Response.json([consent('recording'), consent('transcription')]),
    });
    const more = await button('Write notes too');
    expect(screen.getByText(/^What you say counts/)).toBeVisible();
    expect(screen.queryByRole('textbox', { name: 'Your notes' })).not.toBeInTheDocument();
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await user.click(more);
    const notes = screen.getByRole('textbox', { name: 'Your notes' });
    expect(notes).toHaveFocus();
    await user.type(notes, 'a');
    await user.clear(notes);
    expect(notes).toBeVisible();
  });

  it('keeps the notes open where the voice cannot be read, and says so', async () => {
    open();
    expect(await screen.findByText(/^For replay only/)).toBeVisible();
    expect(screen.getByRole('textbox', { name: 'Your notes' })).toBeVisible();
  });

  it('records when asked, notes it on the timeline and sends it', async () => {
    const { container, events, user } = open();
    const start = await button('Start recording');
    expect(mic.open).toBe(0);
    await user.click(start);
    await button('Stop recording');
    expect(await axeViolations(container, { page: true })).toEqual([]);
    mic.recorder().give('hello ');
    await user.click(await button('Stop recording'));
    await button('Record more');
    await waitFor(() => {
      expect(server.finalized).toMatchObject([{ chunks: 2 }]);
    });
    await waitFor(() => {
      expect(events.types().filter((type) => type === 'mic.chunk.stored')).toHaveLength(2);
    });
    const id = server.finalized[0]?.id;
    expect(events.last('mic.segment.started')?.payload).toEqual({
      recording_id: id,
      segment_no: 1,
      mime: 'audio/webm',
    });
    expect(events.last('mic.segment.ended')?.payload).toEqual({
      recording_id: id,
      segment_no: 1,
      reason: 'stopped',
    });
    expect(server.started).toMatchObject([
      { id, session_id: SESSION_ID, attempt_id: null, segment_no: 1 },
    ]);
  });

  it('ending the session stops the recording and still sends all of it', async () => {
    const { events, user } = open();
    await user.click(await button('Start recording'));
    await button('Stop recording');
    await user.click(await button('End session'));
    const dialog = await screen.findByRole('dialog');
    await user.click(within(dialog).getByRole('button', { name: 'End session' }));
    await screen.findByRole('heading', { name: 'Processing page' });
    expect(mic.open).toBe(0);
    expect(events.last('mic.segment.ended')?.payload).toMatchObject({ reason: 'session_ended' });
    expect(events.types().at(-1)).toBe('session.ended');
    await waitFor(() => {
      expect(server.finalized).toHaveLength(1);
    });
  });

  it('after a reload, closes the recording that was going and numbers the next one after it', async () => {
    const id = '0193b3a0-0000-7000-a000-000000000001';
    const detail = sessionDetail({ settings: SPOKEN });
    const { events, user } = open({
      ...detail,
      resume: {
        ...detail.resume,
        last_seq: 4,
        last_t_ms: 9000,
        mic: { last_segment_no: 2, open: { recording_id: id, segment_no: 2 } },
      },
    });
    expect(await screen.findByText(/What you recorded before is kept/)).toBeVisible();
    await waitFor(() => {
      expect(events.last('mic.segment.ended')?.payload).toEqual({
        recording_id: id,
        segment_no: 2,
        reason: 'page_closed',
      });
    });
    expect(mic.open).toBe(0);
    await user.click(await button('Record more'));
    await button('Stop recording');
    await waitFor(() => {
      expect(events.last('mic.segment.started')?.payload).toMatchObject({ segment_no: 3 });
    });
  });

  it('says so, and offers a way out, when there is no space left for recordings', async () => {
    server.refuse = () => apiError(413, 'recording_quota_reached', 'No space left.');
    const { user } = open();
    await user.click(await button('Start recording'));
    await user.click(await button('Stop recording'));
    expect(await screen.findByText(/One recording is only on this device/)).toBeVisible();
    await user.click(await button('Delete it from this device'));
    await user.click(await button('Yes, delete it from this device'));
    await waitFor(async () => {
      expect(await onDevice()).toEqual([]);
    });
  });
});

const SAVED_RECORDING: Recording = {
  id: '0193b3a0-0000-7000-b000-000000000001',
  session_id: SESSION_ID,
  attempt_id: null,
  segment_no: 1,
  mime: 'audio/webm',
  status: 'final',
  failure: null,
  bytes: 1000,
  duration_ms: 65_000,
  created_at: '2026-12-17T10:00:00Z',
};

describe('saved recordings', () => {
  const LIST = `GET /api/v1/sessions/${SESSION_ID}/recordings`;

  it('lists a session’s recordings when opened, plays them, and deletes one after asking', async () => {
    let left: Recording[] = [
      SAVED_RECORDING,
      {
        ...SAVED_RECORDING,
        id: 'broken',
        status: 'failed',
        failure: 'not_playable',
        duration_ms: null,
      },
    ];
    const api = signedInAs(LEARNER, {
      [LIST]: () => Response.json(left),
      [`DELETE /api/v1/recordings/${SAVED_RECORDING.id}`]: () => {
        left = left.slice(1);
        return new Response(null, { status: 204 });
      },
    });
    const { container } = renderWithRouter(
      <SessionRecordings sessionId={SESSION_ID} count={2} title="Pair Sum" />,
    );
    const user = userEvent.setup();
    const summary = await screen.findByText('2 recordings');
    expect(api.calls.some((call) => call.path.endsWith('/recordings'))).toBe(false);
    await user.click(summary);
    const player = await screen.findByLabelText('Recording 1');
    expect(player).toHaveAttribute(
      'src',
      expect.stringContaining(`/api/v1/recordings/${SAVED_RECORDING.id}/audio`),
    );
    expect(player).not.toHaveAttribute('autoplay');
    expect(player.closest('li')).toHaveTextContent('(1 minute 5 seconds)');
    expect(screen.getByText(/holds no sound/)).toBeVisible();
    expect(await axeViolations(container)).toEqual([]);

    await user.click(await button('Delete Recording 1'));
    await user.click(await button('Delete recording'));
    await waitFor(() => {
      expect(screen.getAllByRole('listitem')).toHaveLength(1);
    });
  });

  it('shows a spoken answer with the earlier answers, once it is ready', async () => {
    const recording = {
      ...SAVED_RECORDING,
      session_id: null,
      attempt_id: attempt().id,
      status: 'processing' as const,
      duration_ms: null,
    };
    const path = `/api/v1/modules/${QUESTION.module_id}/items/${QUESTION.id}/attempts`;
    signedInAs(LEARNER, {
      [`GET ${path}`]: () =>
        Response.json({
          items: [attempt({ answer_mode: 'spoken', answer_text: null, recording })],
          page: 1,
          page_size: 20,
          total: 1,
        }),
      [`GET /api/v1/recordings/${recording.id}`]: () =>
        Response.json({ ...recording, status: 'final', duration_ms: 3000 }),
    });
    renderWithRouter(<EarlierAnswers item={{ ...QUESTION, progress: SAVED.progress }} />);
    await userEvent.setup().click(await screen.findByText(/earlier answer/i));
    expect(await screen.findByLabelText(/^Your spoken answer/)).toBeInTheDocument();
  });

  it('says nothing about recordings on this device while there are none', () => {
    renderWithRouter(<PendingNotice />);
    expect(screen.getByRole('status')).toBeEmptyDOMElement();
  });
});
