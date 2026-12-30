/** The replay library, one demo, the review of a session, and the page that waits for it. */
import { act, fireEvent, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { Finding, Review } from '../../features/review/api.ts';
import { apiError, type Handler, LEARNER, signedInAs } from '../../test/api.ts';
import { defined } from '../../test/defined.ts';
import { axeViolations } from '../../test/axe.ts';
import { PROBLEM, SESSION_ID, sessionDetail } from '../../test/practice.ts';
import { renderRoutes } from '../../test/render.tsx';
import { DEMO, EVENTS, finding, REVIEW } from '../../test/review.ts';
import { DemoPage } from './DemoPage.tsx';
import { DemosPage } from './DemosPage.tsx';
import { ProcessingPage } from './ProcessingPage.tsx';
import { ReviewPage } from './ReviewPage.tsx';

const SUMMARY = {
  id: DEMO.id,
  title: DEMO.title,
  category: DEMO.category,
  problem_id: DEMO.problem_id,
  group_id: DEMO.group_id,
  duration_ms: DEMO.duration_ms,
};
const demoPage = (items: object[]) => () =>
  Response.json({ items, page: 1, page_size: 50, total: items.length });
const RECORDING = {
  id: '0193b3a0-0000-7000-8000-00000000c001',
  session_id: SESSION_ID,
  attempt_id: null,
  segment_no: 1,
  mime: 'audio/webm',
  status: 'final',
  failure: null,
  bytes: 10,
  duration_ms: 5_000,
  created_at: '2026-12-17T10:05:00Z',
};
const SESSION = `/api/v1/sessions/${SESSION_ID}`;

function open(url: string, extra: Record<string, Handler> = {}, mayPlay = false) {
  const api = signedInAs(
    { ...LEARNER, can_play_audio: mayPlay },
    {
      'GET /api/v1/demos': demoPage([SUMMARY]),
      [`GET /api/v1/demos/${DEMO.id}`]: () => Response.json(DEMO),
      [`GET ${SESSION}`]: () =>
        Response.json(
          sessionDetail({
            status: 'review_ready',
            ended_at: '2026-12-17T10:02:00Z',
            duration_ms: 120_000,
          }),
        ),
      [`GET ${SESSION}/events`]: () => Response.json({ events: EVENTS, next_after_seq: null }),
      [`GET ${SESSION}/recordings`]: () => Response.json([]),
      [`GET ${SESSION}/review`]: () => Response.json(REVIEW),
      'GET /api/v1/problems/pair-sum': () => Response.json(PROBLEM),
      ...extra,
    },
  );
  const view = renderRoutes(
    [
      { path: '/demos', element: <DemosPage /> },
      { path: '/demos/:demoId', element: <DemoPage /> },
      { path: '/review/:sessionId', element: <ReviewPage /> },
      { path: '/practice/session/:sessionId/processing', element: <ProcessingPage /> },
    ],
    url,
  );
  return { ...view, api, user: userEvent.setup() };
}

const slider = () => screen.getByRole('slider', { name: 'Time in the session' });
const codeShown = () => screen.getByRole('group', { name: 'Code, in Python' });

describe('the replay library', () => {
  it('lists the examples by kind', async () => {
    const { container, user } = open('/demos');
    expect(await screen.findByRole('link', { name: 'Pair Sum' })).toHaveAttribute(
      'href',
      `/demos/${DEMO.id}`,
    );
    expect(screen.getByRole('heading', { name: 'A wrong start, put right' })).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
    await user.selectOptions(screen.getByRole('combobox', { name: 'Show' }), 'full-interview');
    expect(screen.queryByRole('link', { name: 'Pair Sum' })).not.toBeInTheDocument();
  });

  it('says when the list could not be loaded', async () => {
    open('/demos', { 'GET /api/v1/demos': () => apiError(500, 'broken') });
    expect(await screen.findByRole('alert')).toHaveTextContent('could not be loaded');
  });
});

describe('a demo', () => {
  it('moves through its moments, with words, code and tests together', async () => {
    const { container, user } = open(`/demos/${DEMO.id}`);
    await screen.findByRole('heading', { level: 1, name: DEMO.title });
    const said = screen.getByRole('list', { name: 'What was said so far' });
    expect(within(said).getAllByRole('listitem')).toHaveLength(1);
    expect(screen.getByText('No code yet.')).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);

    await user.click(screen.getByRole('button', { name: 'Next' }));
    expect(within(said).getByText('A map keeps the positions.')).toBeVisible();
    expect(codeShown()).toHaveTextContent('seen = {}');
    expect(screen.queryByText('1 of 1 tests passed')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Next' }));
    expect(screen.getByText('1 of 1 tests passed')).toBeVisible();
    expect(screen.getByRole('button', { name: 'Next' })).toHaveAttribute('aria-disabled', 'true');
    await user.click(screen.getByRole('button', { name: 'Previous' }));
    expect(slider()).toHaveAttribute('aria-valuetext', '0:03 of 0:10');
  });

  it('is scrubbed with the keyboard, five seconds at a time, and stays inside the session', async () => {
    const { user } = open(`/demos/${DEMO.id}`);
    await screen.findByRole('heading', { level: 1, name: DEMO.title });
    act(() => {
      slider().focus();
    });
    await user.keyboard('{ArrowRight}');
    expect(slider()).toHaveAttribute('aria-valuetext', '0:05 of 0:10');
    await user.keyboard('{ArrowRight}{ArrowRight}{ArrowRight}');
    expect(slider()).toHaveAttribute('aria-valuetext', '0:10 of 0:10');
    await user.keyboard('{ArrowLeft}{ArrowLeft}{ArrowLeft}');
    expect(slider()).toHaveAttribute('aria-valuetext', '0:00 of 0:10');
    fireEvent.change(slider(), { target: { value: '4000' } });
    expect(codeShown()).toHaveTextContent('seen = {}');
  });

  it('jumps to where a part of explaining can be seen, and takes the focus there', async () => {
    const { user } = open(`/demos/${DEMO.id}`);
    await user.click(await screen.findByRole('button', { name: 'Show testing at 0:10' }));
    expect(screen.getByRole('heading', { name: 'Replay' })).toHaveFocus();
    expect(screen.getByText('1 of 1 tests passed')).toBeVisible();
    expect(screen.getByText('Not shown in this example.')).toBeVisible();
  });

  it('plays as text to the end when there is no sound', async () => {
    const play = vi.spyOn(HTMLMediaElement.prototype, 'play');
    const { user } = open(`/demos/${DEMO.id}`);
    await screen.findByRole('heading', { level: 1, name: DEMO.title });
    expect(screen.queryByRole('button', { name: /^Sound/ })).not.toBeInTheDocument();
    fireEvent.change(slider(), { target: { value: '9000' } });
    await user.click(screen.getByRole('button', { name: 'Play' }));
    expect(
      await screen.findByRole('button', { name: 'Play again' }, { timeout: 3000 }),
    ).toBeVisible();
    expect(play).not.toHaveBeenCalled();
  });

  it('follows the sound: time waits for it, and moves with it', async () => {
    const elements: HTMLMediaElement[] = [];
    vi.spyOn(HTMLMediaElement.prototype, 'play').mockImplementation(function play(
      this: HTMLMediaElement,
    ) {
      elements.push(this);
      return Promise.resolve();
    });
    const { user } = open(`/demos/${DEMO.id}`, {}, true);
    await screen.findByRole('heading', { level: 1, name: DEMO.title });
    expect(elements).toHaveLength(0);
    await user.click(await screen.findByRole('button', { name: 'Play' }));
    await waitFor(() => {
      expect(elements).toHaveLength(1);
    });
    const [element] = elements;
    if (element === undefined) throw new Error('Nothing plays');
    expect(element.src).toContain('/api/v1/audio/ps-01');
    // Still loading: the replay waits.
    await new Promise((resolve) => setTimeout(resolve, 300));
    expect(slider()).toHaveAttribute('aria-valuetext', '0:00 of 0:10');
    element.currentTime = 1.5;
    await waitFor(() => {
      expect(slider()).toHaveAttribute('aria-valuetext', '0:01 of 0:10');
    });
    // Moved by hand: the next sound starts from that place.
    fireEvent.change(slider(), { target: { value: '4000' } });
    await waitFor(() => {
      expect(element.src).toContain('/api/v1/audio/ps-02');
    });
    expect(element.currentTime).toBeCloseTo(1);
    fireEvent.error(element);
    expect(await screen.findByText(/The sound could not be played/)).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Pause' }));
  });
});

describe('the review of a session', () => {
  it('replays the code and notes at the right times', async () => {
    const { container } = open(`/review/${SESSION_ID}`);
    await screen.findByRole('heading', { name: 'Replay' });
    expect(codeShown()).toHaveTextContent('pass');
    expect(screen.getByText('No notes yet.')).toBeVisible();
    fireEvent.change(slider(), { target: { value: '59000' } });
    expect(codeShown()).toHaveTextContent('pass');
    fireEvent.change(slider(), { target: { value: '60000' } });
    expect(codeShown()).toHaveTextContent('return [] (changed)');
    fireEvent.change(slider(), { target: { value: '90000' } });
    expect(screen.getByText('1 of 2 tests passed')).toBeVisible();
    expect(await screen.findByText('Did not pass: Example 1.')).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('leads from a finding to its moment', async () => {
    const { user } = open(`/review/${SESSION_ID}`);
    const list = await screen.findByRole('list', { name: 'Feedback on each part' });
    expect(within(list).getByText('Not observed')).toBeVisible();
    // The exercise is offered once, as the next thing to do, and not beside the finding.
    expect(screen.getByRole('link', { name: 'Start the exercise: Say the cost' })).toHaveAttribute(
      'href',
      '/drills/gym/gym-1',
    );
    await user.click(within(list).getByRole('button', { name: 'Show 0:20 in the replay' }));
    expect(screen.getByRole('heading', { name: 'Replay' })).toHaveFocus();
    expect(slider()).toHaveAttribute('aria-valuetext', '0:20 of 2:00');
    expect(screen.queryByText('No notes yet.')).not.toBeInTheDocument();
    expect(await screen.findByRole('link', { name: DEMO.title })).toBeVisible();
  });

  it('links to a drill by its number when its id would give the answer away', async () => {
    const drill = {
      module_id: 'consistency',
      item_id: 'self-pair-buggy',
      position: 4,
      title: 'The claim',
    };
    open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}/review`]: () =>
        Response.json({ ...REVIEW, findings: [finding({ suggested_drill: drill })] }),
    });
    expect(
      await screen.findByRole('link', { name: 'Start the exercise: “The claim”' }),
    ).toHaveAttribute('href', '/drills/consistency/5');
    // It may be false, so it does not stand there as if we said it.
    expect(screen.getByText(/Decide whether some code does what its author says:/)).toBeVisible();
  });

  it('offers each exercise once, and puts what was not observed together', async () => {
    const drill = { module_id: 'gym', item_id: 'gym-1', position: 0, title: 'Say the cost' };
    const other = { ...drill, item_id: 'gym-2', position: 1, title: 'Name the edge' };
    const part = (at: number, name: string, changes: Partial<Finding>) =>
      finding({
        id: `0193b3a0-0000-7000-8000-00000000f10${String(at)}`,
        criterion_id: name.toLowerCase(),
        criterion_name: name,
        ...changes,
      });
    const unseen: Partial<Finding> = { level: 'not_observed', evidence: [] };
    const { container } = open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}/review`]: () =>
        Response.json({
          ...REVIEW,
          findings: [
            part(1, 'Approach', {}),
            part(2, 'Testing', { ...unseen, suggested_drill: other }),
            part(3, 'Complexity', { ...unseen, suggested_drill: drill }),
            part(4, 'Correctness', { level: 'conflict', suggested_drill: drill }),
          ],
        } satisfies Review),
    });
    const list = await screen.findByRole('list', { name: 'Feedback on each part' });
    // What does not fit together comes first.
    expect(screen.getAllByRole('link', { name: 'Start the exercise: Say the cost' })).toHaveLength(
      1,
    );
    expect(screen.getByText(/about correctness and complexity:/)).toBeVisible();
    expect(screen.getByText('One more exercise')).toBeVisible();
    expect(screen.getAllByRole('link', { name: 'Name the edge', hidden: true })).toHaveLength(1);
    const together = within(list).getByRole('list', { name: 'Not observed' });
    expect(within(together).getAllByRole('listitem')).toHaveLength(2);
    expect(within(list).getAllByText('Not observed')).toHaveLength(1);
    // Each can still be called wrong on its own.
    expect(within(together).getByRole('button', { name: 'This is wrong: Testing' })).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('does not praise a reason, and gives an input to test it on, once and closed', async () => {
    const reason = finding({
      criterion_id: 'correctness',
      criterion_name: 'Correctness',
      kind: 'observed-gap',
      level: 'unchecked',
    });
    const { user, container } = open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}/review`]: () => Response.json({ ...REVIEW, findings: [reason] }),
    });
    const list = await screen.findByRole('list', { name: 'Feedback on each part' });
    expect(within(list).getByText('Not checked')).toBeVisible();
    expect(within(list).queryByText('Signs found')).not.toBeInTheDocument();
    expect(screen.getByText(/Try to find one where it is not/)).toBeVisible();
    const show = screen.getByText('Show me an input to try');
    expect(screen.getByText('nums = [3], target = 6')).not.toBeVisible();
    await user.click(show);
    expect(screen.getByText('nums = [3], target = 6')).toBeVisible();
    expect(screen.getByText(/storing a value before looking for its partner/)).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('keeps the input beside the reason when the question is about something else', async () => {
    const reason = finding({ criterion_id: 'correctness', level: 'unchecked' });
    const cost = finding({ id: 'f-2', criterion_id: 'complexity', level: 'conflict' });
    open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}/review`]: () => Response.json({ ...REVIEW, findings: [reason, cost] }),
    });
    const list = await screen.findByRole('list', { name: 'Feedback on each part' });
    expect(screen.getByText(/Count how often the innermost step/)).toBeVisible();
    expect(within(list).getAllByText('Show me an input to try')).toHaveLength(1);
    expect(screen.getAllByText('Show me an input to try')).toHaveLength(1);
  });

  it('says what to do next also when there is no exercise for it', async () => {
    open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}/review`]: () => Response.json({ ...REVIEW, findings: [finding()] }),
    });
    expect(await screen.findByRole('link', { name: 'Try the problem again' })).toHaveAttribute(
      'href',
      '/practice/pair-sum/setup',
    );
  });

  it('asks one question about the learner’s own words, and leads to their moment', async () => {
    const { user, container } = open(`/review/${SESSION_ID}`);
    const about = await screen.findByRole('list', { name: 'What the question is about' });
    expect(screen.getByText(/Does each step do what you say here\?/)).toBeVisible();
    expect(within(about).getByText('Remember each value in a map.')).toBeVisible();
    await user.click(within(about).getByRole('button', { name: 'Show 0:20 in the replay' }));
    expect(slider()).toHaveAttribute('aria-valuetext', '0:20 of 2:00');
    expect(await axeViolations(container, { page: true })).toEqual([]);
  });

  it('casts no doubt on a test run, only on words', async () => {
    const run = { kind: 'run', t_ms: 90_000, quote: null, revision: 2, run_id: null } as const;
    open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}/review`]: () =>
        Response.json({
          ...REVIEW,
          findings: [
            finding({ level: 'partly', evidence: [{ ...run, concept: null, source_id: null }] }),
          ],
        } satisfies Review),
    });
    const parts = await screen.findByRole('list', { name: 'Feedback on each part' });
    expect(within(parts).getByText('Some signs')).toBeVisible();
    expect(screen.queryByText(/Only fixed rules have read this/)).not.toBeInTheDocument();
  });

  it('leads back to the finding, and forgets the way once it is used', async () => {
    const { user } = open(`/review/${SESSION_ID}`);
    const list = await screen.findByRole('list', { name: 'Feedback on each part' });
    expect(screen.queryByRole('button', { name: 'Back to where you were' })).toBeNull();
    const show = within(list).getByRole('button', { name: 'Show 0:20 in the replay' });
    await user.click(show);
    await user.tab();
    await user.keyboard('{Enter}');
    expect(show).toHaveFocus();
    expect(screen.queryByRole('button', { name: 'Back to where you were' })).toBeNull();
  });

  it('leads back in Safari too, which does not focus a button that is clicked', async () => {
    const { user } = open(`/review/${SESSION_ID}`);
    const list = await screen.findByRole('list', { name: 'Feedback on each part' });
    const show = within(list).getByRole('button', { name: 'Show 0:20 in the replay' });
    fireEvent.click(show); // only the click: no focus comes with it
    await user.click(screen.getByRole('button', { name: 'Back to where you were' }));
    expect(show).toHaveFocus();
  });

  it('says that a result is from earlier code once the code has changed', async () => {
    const [last] = EVENTS.slice(-1);
    const later = {
      ...defined(EVENTS[3]),
      event_id: '0193b3a0-0000-7000-8000-000000000199',
      seq: 6,
      t_ms: 100_000,
      payload: { ...defined(EVENTS[3]).payload, source: 'the fix', revision: 3 },
    };
    open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}/events`]: () =>
        Response.json({
          events: [...EVENTS.slice(0, -1), later, { ...last, seq: 7 }],
          next_after_seq: null,
        }),
    });
    await screen.findByRole('heading', { name: 'Replay' });
    fireEvent.change(slider(), { target: { value: '90000' } });
    expect(screen.queryByText(/from earlier code/)).not.toBeInTheDocument();
    fireEvent.change(slider(), { target: { value: '100000' } });
    expect(codeShown()).toHaveTextContent('the fix');
    expect(screen.getByText('1 of 2 tests passed')).toBeVisible();
    expect(screen.getByText(/from earlier code/)).toBeVisible();
  });

  it('asks for a reason when a finding is wrong, and sends it', async () => {
    const id = finding().id;
    const { user, api } = open(`/review/${SESSION_ID}`, {
      [`POST /api/v1/findings/${id}/dispute`]: () =>
        Response.json({ id, dispute_status: 'open', dispute_reason: 'I did say it.' }),
    });
    await user.click(await screen.findByRole('button', { name: 'This is wrong: Approach' }));
    const dialog = screen.getByRole('dialog', { name: 'What is wrong with this feedback?' });
    await user.click(within(dialog).getByRole('button', { name: 'Send' }));
    expect(within(dialog).getByText('Say what is wrong.')).toBeVisible();
    await user.type(within(dialog).getByRole('textbox', { name: 'Your reason' }), 'I did say it.');
    await user.click(within(dialog).getByRole('button', { name: 'Send' }));
    expect(await screen.findByText(/Nobody has looked at it yet/)).toHaveTextContent(
      'I did say it.',
    );
    const sent = api.calls.filter(({ path }) => path.endsWith('/dispute'));
    expect(sent.map(({ body }) => JSON.parse(body) as unknown)).toEqual([
      { reason: 'I did say it.' },
    ]);
  });

  it('can ask for feedback when there is none', async () => {
    const { user } = open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}/review`]: () =>
        Response.json({ ...REVIEW, status: 'none', findings: [] } satisfies Review),
      [`POST ${SESSION}/evaluate`]: () => Response.json(REVIEW, { status: 202 }),
    });
    await user.click(await screen.findByRole('button', { name: 'Get feedback' }));
    expect(await screen.findByRole('list', { name: 'Feedback on each part' })).toBeVisible();
  });

  it('shows what was matched and what the rules cannot tell, and gives no score', async () => {
    const base = finding();
    const [proof] = base.evidence;
    const evidence = proof === undefined ? [] : [{ ...proof, concept: 'One pass with a map' }];
    const { user } = open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}/review`]: () =>
        Response.json({
          ...REVIEW,
          findings: [
            { ...base, evidence },
            {
              ...base,
              id: '0193b3a0-0000-7000-8000-00000000f009',
              criterion_id: 'complexity',
              criterion_name: 'Complexity',
              level: 'conflict',
            },
          ],
        } satisfies Review),
    });
    const list = await screen.findByRole('list', { name: 'Feedback on each part' });
    expect(within(list).getByText('Signs found')).toBeVisible();
    expect(within(list).getByText('Check this')).toBeVisible();
    expect(within(list).getByText('One pass with a map')).toBeVisible();
    const about = screen.getByRole('list', { name: 'What the question is about' });
    expect(within(about).queryByText(/Read as:/)).not.toBeInTheDocument();
    const [approach] = within(list).getAllByText(/What this can’t tell you/, {
      selector: 'summary',
    });
    await user.click(defined(approach));
    expect(within(list).getByText(/cannot tell whether your description is right/)).toBeVisible();
    expect(screen.getByText(/This is not a grade/)).toBeVisible();
    // Said without a click, and once however much was found.
    expect(screen.getAllByText(/Only fixed rules have read this/)).toHaveLength(1);
    expect(document.body.textContent).not.toMatch(/\b[0-3] (of|out of|\/) 3\b/);
  });

  it('offers new feedback in place of what the earlier rules said', async () => {
    const { user } = open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}/review`]: () =>
        Response.json({ ...REVIEW, status: 'outdated', findings: [] } satisfies Review),
      [`POST ${SESSION}/evaluate`]: () => Response.json(REVIEW, { status: 202 }),
    });
    expect(await screen.findByText(/feedback came from earlier rules/)).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Get feedback' }));
    expect(await screen.findByRole('list', { name: 'Feedback on each part' })).toBeVisible();
  });

  it.each([
    ['practice', '/practice/pair-sum/setup'],
    ['simulator', '/simulator?problem=pair-sum'],
  ] as const)('offers a new attempt after the feedback of a %s session', async (mode, path) => {
    open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}`]: () =>
        Response.json(sessionDetail({ mode, status: 'review_ready', duration_ms: 120_000 })),
    });
    expect(await screen.findByText(/what changed in my explanation\?/)).toBeVisible();
    const again = screen.getAllByRole('link', { name: 'Practise this problem again' });
    expect(again.map((link) => link.getAttribute('href'))).toEqual([path, path]);
  });

  it('sends a learner with an open session back to it', async () => {
    open(`/review/${SESSION_ID}`, { [`GET ${SESSION}`]: () => Response.json(sessionDetail()) });
    expect(await screen.findByRole('link', { name: 'Continue the session' })).toHaveAttribute(
      'href',
      `/practice/session/${SESSION_ID}`,
    );
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
  });

  it('reads a long session page by page', async () => {
    const { api } = open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}/events`]: (request) =>
        new URL(request.url).searchParams.get('after_seq') === '0'
          ? Response.json({ events: EVENTS.slice(0, 3), next_after_seq: 3 })
          : Response.json({ events: EVENTS.slice(3), next_after_seq: null }),
    });
    await screen.findByRole('heading', { name: 'Replay' });
    fireEvent.change(slider(), { target: { value: '120000' } });
    expect(codeShown()).toHaveTextContent('return []');
    expect(api.calls.filter(({ path }) => path.endsWith('/events'))).toHaveLength(2);
  });

  it('says so when the session is not there', async () => {
    open(`/review/${SESSION_ID}`, {
      [`GET ${SESSION}`]: () => apiError(404, 'session_not_found', 'There is no session here.'),
    });
    expect(await screen.findByRole('alert')).toHaveTextContent('There is no session here.');
  });
});

describe('waiting for the review', () => {
  it('opens the review when the recordings and the feedback are ready', async () => {
    let ready = false;
    const { router, container } = open(`/practice/session/${SESSION_ID}/processing`, {
      [`GET ${SESSION}/recordings`]: () =>
        Response.json([{ ...RECORDING, status: ready ? 'final' : 'processing' }]),
      [`GET ${SESSION}/review`]: () =>
        Response.json({ ...REVIEW, status: ready ? 'ready' : 'working' }),
    });
    expect(await screen.findByText('Preparing your recordings')).toBeVisible();
    expect(screen.getByRole('link', { name: 'Open the review now' })).toBeVisible();
    expect(await axeViolations(container, { page: true })).toEqual([]);
    ready = true;
    await waitFor(
      () => {
        expect(router.state.location.pathname).toBe(`/review/${SESSION_ID}`);
      },
      { timeout: 5000 },
    );
  });

  it('opens the review even when the feedback failed', async () => {
    const { router } = open(`/practice/session/${SESSION_ID}/processing`, {
      [`GET ${SESSION}/review`]: () => Response.json({ ...REVIEW, status: 'failed', findings: [] }),
    });
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/review/${SESSION_ID}`);
    });
    expect(await screen.findByRole('button', { name: 'Try again' })).toBeVisible();
  });
});
