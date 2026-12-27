/** The text of recordings: on the review page, while waiting for the review, and in Settings. */
import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { ProcessingPage } from '../../routes/replay/ProcessingPage.tsx';
import { ReviewPage } from '../../routes/replay/ReviewPage.tsx';
import { SettingsPage } from '../../routes/SettingsPage.tsx';
import { apiError, type Handler, LEARNER, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { PROBLEM, SESSION_ID, sessionDetail } from '../../test/practice.ts';
import { renderRoutes } from '../../test/render.tsx';
import { EVENTS, REVIEW } from '../../test/review.ts';
import type { Segment, Transcript } from './api.ts';
import { SpokenWordsLine, SpokenWordsNotice } from './SpokenWords.tsx';

const RECORDING_ID = '0193b3a0-0000-7000-8000-00000000c001';
const SESSION = `/api/v1/sessions/${SESSION_ID}`;
const TEXT = `/api/v1/recordings/${RECORDING_ID}`;
const RECORDING = {
  id: RECORDING_ID,
  session_id: SESSION_ID,
  attempt_id: null,
  segment_no: 1,
  mime: 'audio/webm',
  status: 'final',
  failure: null,
  bytes: 10,
  duration_ms: 50_000,
  created_at: '2026-12-17T10:05:00Z',
};
const SPOKEN_EVENTS = [
  ...EVENTS.slice(0, 2),
  {
    ...EVENTS[2],
    event_id: '0193b3a0-0000-7000-8000-0000000001aa',
    t_ms: 10_000,
    type: 'mic.segment.started',
    payload: { recording_id: RECORDING_ID, segment_no: 1, mime: 'audio/webm' },
  },
  ...EVENTS.slice(3),
];

function segment(id: string, start_ms: number, changes: Partial<Segment>): Segment {
  const base = { id, start_ms, end_ms: start_ms + 2_000, text: '', corrected_text: null };
  return { ...base, confidence: 0.9, ...changes };
}

const FIRST = segment('a1', 5_000, { text: 'Can the lisp hold negatives?', confidence: 0.4 });
const SECOND = segment('a2', 20_000, { text: 'It takes linear time.' });

function transcript(changes: Partial<Transcript> = {}): Transcript {
  return {
    recording_id: RECORDING_ID,
    status: 'ready',
    failure: null,
    revision: 1,
    source: 'asr',
    segments: [FIRST, SECOND],
    signals: [],
    ...changes,
  };
}

const NONE = transcript({ status: 'none', revision: null, source: null, segments: [] });
const flags = (on: boolean) => () =>
  Response.json({
    status: 'ok',
    version: '0.0.1',
    flags: {
      audio_public: false,
      signup_mode: 'open',
      transcription_enabled: on,
      transcription_ready: on,
      maintenance: false,
      google_sign_in: false,
      sends_email: true,
    },
  });
const agreed = (...kinds: string[]) =>
  Response.json(kinds.map((kind) => ({ kind, version: 'v1', granted_at: '2026-12-01T10:00:00Z' })));

function open(url: string, extra: Record<string, Handler>, on = true) {
  const api = signedInAs(LEARNER, {
    'GET /health': flags(on),
    'GET /api/v1/demos': () => Response.json({ items: [], page: 1, page_size: 50, total: 0 }),
    [`GET ${SESSION}`]: () =>
      Response.json(
        sessionDetail({
          status: 'recorded',
          ended_at: '2026-12-17T10:02:00Z',
          duration_ms: 120_000,
        }),
      ),
    [`GET ${SESSION}/events`]: () => Response.json({ events: SPOKEN_EVENTS, next_after_seq: null }),
    [`GET ${SESSION}/recordings`]: () => Response.json([RECORDING]),
    [`GET ${SESSION}/review`]: () => Response.json(REVIEW),
    'GET /api/v1/problems/pair-sum': () => Response.json(PROBLEM),
    'GET /api/v1/me/consents': () => agreed('recording'),
    ...extra,
  });
  const view = renderRoutes(
    [
      { path: '/review/:sessionId', element: <ReviewPage /> },
      { path: '/practice/session/:sessionId/processing', element: <ProcessingPage /> },
      { path: '/settings', element: <SettingsPage /> },
    ],
    url,
  );
  return { ...view, api, user: userEvent.setup() };
}

/** For tests that wait for the page to ask again, which it does after three seconds. */
const ASKS_AGAIN = { timeout: 15_000 };
const REVIEW_URL = `/review/${SESSION_ID}`;
const words = () => screen.findByRole('list', { name: 'What you said' });

describe('the text of a recording on the review page', () => {
  it(
    'asks for agreement, then makes the text and reads the feedback again',
    ASKS_AGAIN,
    async () => {
      let made = false;
      let reviews = 0;
      const { api, user, container } = open(REVIEW_URL, {
        [`GET ${TEXT}/transcript`]: () => Response.json(made ? transcript() : NONE),
        [`POST ${TEXT}/transcribe`]: () => {
          made = true;
          return Response.json({ ...NONE, status: 'working' }, { status: 202 });
        },
        'POST /api/v1/me/consents': () => agreed('recording', 'transcription'),
        [`GET ${SESSION}/review`]: () => {
          reviews += 1;
          return Response.json(REVIEW);
        },
      });
      const button = await screen.findByRole('button', { name: 'Turn my recording into text' });
      expect(button).toBeDisabled();
      expect(await axeViolations(container, { page: true })).toEqual([]);
      await user.click(screen.getByRole('checkbox', { name: /turns my recordings into text/ }));
      const before = reviews;
      await user.click(button);
      expect(await screen.findByText(/Turning your recording into text/)).toBeVisible();
      const sent = api.calls.find(
        ({ method, path }) => method === 'POST' && path.endsWith('consents'),
      );
      expect(JSON.parse(sent?.body ?? '{}')).toMatchObject({
        kind: 'transcription',
        granted: true,
      });
      expect(
        within(
          await screen.findByRole('list', { name: 'What you said' }, { timeout: 5000 }),
        ).getAllByRole('listitem'),
      ).toHaveLength(2);
      await waitFor(() => {
        expect(reviews).toBeGreaterThan(before);
      });
    },
  );

  it('puts the words in the replay at the right time, and leads there', async () => {
    const { user, container } = open(REVIEW_URL, {
      [`GET ${TEXT}/transcript`]: () => Response.json(transcript()),
    });
    const list = await words();
    expect(within(list).getByText(/may have been misheard/)).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
    expect(screen.getByText('Nothing has been said yet.')).toBeVisible();
    await user.click(within(list).getByRole('button', { name: '0:30 Show this in the replay' }));
    const slider = screen.getByRole('slider', { name: 'Time in the session' });
    expect(slider).toHaveAttribute('aria-valuetext', '0:30 of 2:00');
    const said = screen.getByRole('list', { name: 'What was said so far' });
    expect(within(said).getByText(SECOND.text)).toBeVisible();
    fireEvent.change(slider, { target: { value: '29000' } });
    expect(within(said).queryByText(SECOND.text)).not.toBeInTheDocument();
    expect(within(said).getByText(FIRST.text)).toBeVisible();
  });

  it('keeps a correction, uses it everywhere, and can go back', async () => {
    const bodies: unknown[] = [];
    const answer = (id: string, text: string | null) =>
      transcript({
        revision: 2,
        source: 'corrected',
        segments: [
          { ...FIRST, id, corrected_text: text },
          { ...SECOND, id: 'b2' },
        ],
      });
    const { user } = open(REVIEW_URL, {
      [`GET ${TEXT}/transcript`]: () => Response.json(transcript()),
      'PATCH /api/v1/transcript-segments/a1': async (request) => {
        bodies.push(await request.json());
        return Response.json(answer('b1', 'Can the list hold negatives?'));
      },
      'PATCH /api/v1/transcript-segments/b1': async (request) => {
        bodies.push(await request.json());
        return Response.json(answer('b1', null));
      },
    });
    const list = await words();
    await user.click(within(list).getByRole('button', { name: 'Correct what you said at 0:15' }));
    const field = within(list).getByRole('textbox', { name: 'What you said' });
    expect(field).toHaveFocus();
    await user.clear(field);
    await user.type(field, 'Can the list hold negatives?');
    await user.click(within(list).getByRole('button', { name: 'Save' }));
    expect(await within(list).findByText('Corrected by you')).toBeVisible();
    const correct = within(list).getByRole('button', { name: 'Correct what you said at 0:15' });
    await waitFor(() => {
      expect(correct).toHaveFocus();
    });
    const slider = screen.getByRole('slider', { name: 'Time in the session' });
    fireEvent.change(slider, { target: { value: '16000' } });
    const said = screen.getByRole('list', { name: 'What was said so far' });
    expect(within(said).getByText('Can the list hold negatives?')).toBeVisible();

    await user.click(correct);
    await user.click(within(list).getByRole('button', { name: 'Go back to what was heard' }));
    expect(await within(list).findByText(FIRST.text)).toBeVisible();
    expect(bodies).toEqual([
      { corrected_text: 'Can the list hold negatives?' },
      { corrected_text: null },
    ]);
  });

  it('says when a correction was not kept', async () => {
    const { user } = open(REVIEW_URL, {
      [`GET ${TEXT}/transcript`]: () => Response.json(transcript()),
      'PATCH /api/v1/transcript-segments/a2': () =>
        apiError(409, 'transcript_changed', 'This text has been changed since you opened it.'),
    });
    const list = await words();
    await user.click(within(list).getByRole('button', { name: 'Correct what you said at 0:30' }));
    await user.type(within(list).getByRole('textbox'), ' Yes.');
    await user.click(within(list).getByRole('button', { name: 'Save' }));
    expect(await within(list).findByText(/changed since you opened it/)).toBeVisible();
    expect(within(list).getByRole('textbox')).toHaveValue('It takes linear time. Yes.');
  });

  it('says when the server cannot do it, and when the day’s minutes are used up', async () => {
    const { user } = open(REVIEW_URL, {
      'GET /api/v1/me/consents': () => agreed('recording', 'transcription'),
      [`GET ${TEXT}/transcript`]: () =>
        Response.json({ ...NONE, status: 'failed', failure: 'unavailable' }),
      [`POST ${TEXT}/transcribe`]: () =>
        apiError(429, 'transcription_limit_reached', 'You can turn 60 minutes into text in a day.'),
    });
    expect(await screen.findByText(/cannot turn speech into text right now/)).toBeVisible();
    await user.click(await screen.findByRole('button', { name: 'Try again' }));
    expect(await screen.findByText(/60 minutes/)).toBeVisible();
    expect(screen.getByRole('list', { name: 'Feedback on each part' })).toBeVisible();
  });

  it('says that the voice was not read where the site cannot do it, and keeps text that was made', async () => {
    const off = open(REVIEW_URL, { [`GET ${TEXT}/transcript`]: () => Response.json(NONE) }, false);
    expect(await screen.findByText('What you said is not in the feedback below')).toBeVisible();
    expect(screen.getByText(/you can listen to it in the replay/)).toBeVisible();
    // There is nothing to press: it would not work.
    expect(screen.queryByRole('button', { name: /into text/ })).not.toBeInTheDocument();
    expect(await axeViolations(off.container, { page: true })).toEqual([]);
    off.unmount();
    open(REVIEW_URL, { [`GET ${TEXT}/transcript`]: () => Response.json(transcript()) }, false);
    expect(await words()).toBeVisible();
    expect(screen.queryByText(/is not in the feedback below/)).not.toBeInTheDocument();
  });

  it('says what the feedback was made from', async () => {
    open(REVIEW_URL, {
      [`GET ${TEXT}/transcript`]: () => Response.json(transcript()),
      [`GET ${SESSION}/review`]: () =>
        Response.json({ ...REVIEW, basis: { written: 0, spoken: 2, code: true, runs: 1 } }),
    });
    expect(
      await screen.findByText('Made from 2 sentences you said, your code, and 1 test run.'),
    ).toBeVisible();
  });

  it('says when a try failed, and that the voice is not in the feedback yet', async () => {
    open(REVIEW_URL, {
      'GET /api/v1/me/consents': () => agreed('recording', 'transcription'),
      [`GET ${TEXT}/transcript`]: () =>
        Response.json({ ...NONE, status: 'failed', failure: 'failed' }),
    });
    expect(await screen.findByText(/could not be turned into text/)).toBeVisible();
    expect(await screen.findByRole('button', { name: 'Try again' })).toBeEnabled();
  });
});

describe('knowing beforehand whether spoken words count', () => {
  const show = (ready: boolean, ...kinds: string[]) => {
    let given = kinds;
    const api = signedInAs(LEARNER, {
      'GET /health': flags(ready),
      'GET /api/v1/me/consents': () => agreed(...given),
      'POST /api/v1/me/consents': () => {
        given = [...given, 'transcription'];
        return agreed(...given);
      },
    });
    const view = renderRoutes([
      {
        path: '/',
        element: (
          <>
            <SpokenWordsNotice />
            <SpokenWordsLine />
          </>
        ),
      },
      { path: '/settings', element: <h1>Settings</h1> },
    ]);
    return { ...view, api, user: userEvent.setup() };
  };

  it('says that they do not, where the site cannot turn speech into text', async () => {
    const { container } = show(false, 'recording', 'transcription');
    expect(await screen.findByText('Your spoken words will not be in the feedback')).toBeVisible();
    expect(screen.getByText(/^For replay only/)).toBeVisible();
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('asks first, and says that they count once the learner agrees', async () => {
    const { api, user, container } = show(true, 'recording');
    expect(await screen.findByText('Your spoken words will not count yet')).toBeVisible();
    expect(await axeViolations(container)).toEqual([]);
    expect(api.calls.some(({ method }) => method === 'POST')).toBe(false);
    await user.click(
      screen.getByRole('button', { name: 'Agree to have recordings turned into text' }),
    );
    expect(await screen.findByText('Your spoken words will count in the feedback')).toBeVisible();
    expect(screen.getByText(/^What you say counts/)).toBeVisible();
  });
});

describe('waiting for the text', () => {
  it('waits, and the review can be opened without it', ASKS_AGAIN, async () => {
    let ready = false;
    const { router } = open(`/practice/session/${SESSION_ID}/processing`, {
      [`GET ${TEXT}/transcript`]: () =>
        Response.json(ready ? transcript() : { ...NONE, status: 'working' }),
    });
    expect(await screen.findByText('Turning what you said into text')).toBeVisible();
    expect(screen.getByRole('link', { name: 'Open the review now' })).toHaveAttribute(
      'href',
      REVIEW_URL,
    );
    expect(router.state.location.pathname).toContain('/processing');
    ready = true;
    await waitFor(
      () => {
        expect(router.state.location.pathname).toBe(REVIEW_URL);
      },
      { timeout: 6000 },
    );
  });
});

describe('agreeing in Settings', () => {
  it('can be given and taken back', async () => {
    let given = false;
    const { user } = open('/settings', {
      'GET /api/v1/me/consents': () => agreed('recording'),
      'POST /api/v1/me/consents': () => {
        given = !given;
        return given ? agreed('recording', 'transcription') : agreed('recording');
      },
    });
    await user.click(
      await screen.findByRole('button', { name: 'Agree to have recordings turned into text' }),
    );
    await user.click(
      await screen.findByRole('button', { name: 'Stop turning recordings into text' }),
    );
    expect(await screen.findByText(/your recordings stay as sound only/)).toBeVisible();
  });
});
