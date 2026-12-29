import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiError, type Handler, LEARNER, SETTINGS, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { renderWithRouter } from '../../test/render.tsx';
import { useSettings } from './settings.ts';
import { zoneOffer } from './zone.ts';
import { ZoneQuestion } from './ZoneQuestion.tsx';

const PATCH = 'PATCH /api/v1/me/settings';

function browserIn(zone: string | null) {
  const usual = new Intl.DateTimeFormat().resolvedOptions();
  vi.spyOn(Intl.DateTimeFormat.prototype, 'resolvedOptions').mockReturnValue({
    ...usual,
    timeZone: zone ?? '',
  });
}

/** Shows that the settings have arrived, so that "no question" is an answer and not a wait. */
function SavedZone() {
  return <p>saved zone: {useSettings().data?.timezone}</p>;
}

function setup(timezone: string, handlers: Record<string, Handler> = {}) {
  const api = signedInAs(LEARNER, {
    'GET /api/v1/me/settings': () => Response.json({ ...SETTINGS, timezone }),
    ...handlers,
  });
  return { api, ...renderWithRouter(<ZoneQuestion />), user: userEvent.setup() };
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe('what is offered', () => {
  const winter = new Date('2026-12-29T18:00:00Z');
  const summer = new Date('2026-07-01T18:00:00Z');

  it.each([
    ['Asia/Kolkata', winter, '05:30'],
    ['America/New_York', winter, '19:00'],
    ['Europe/London', summer, '01:00'],
  ])('%s: a day in UTC starts at another time there', (zone, now, startsAt) => {
    browserIn(zone);
    expect(zoneOffer('UTC', now)).toEqual({ zone, startsAt });
  });

  it.each([
    ['UTC', 'Etc/UTC'],
    ['UTC', 'Europe/London'], // the same day as in UTC, in winter
    ['UTC', null],
    ['Asia/Tokyo', 'Asia/Kolkata'], // chosen: never asked about
  ])('nothing for an account on %s in a browser on %s', (saved, zone) => {
    browserIn(zone);
    expect(zoneOffer(saved, winter)).toBeNull();
  });
});

describe('the question', () => {
  it('changes nothing until it is answered, then saves the zone', async () => {
    browserIn('Asia/Kolkata');
    const { api, container, user } = setup('UTC', {
      [PATCH]: () => Response.json({ ...SETTINGS, timezone: 'Asia/Kolkata' }),
    });
    const yes = await screen.findByRole('button', { name: 'Yes, use Asia/Kolkata' });
    expect(screen.getByText(/a new day starts at 05:30 on your clock/)).toBeVisible();
    expect(await axeViolations(container)).toEqual([]);
    expect(api.calls.filter((call) => call.method === 'PATCH')).toHaveLength(0);
    await user.click(yes);
    await waitFor(() => {
      expect(screen.queryByRole('region', { name: 'Your time zone' })).not.toBeInTheDocument();
    });
    const sent = api.calls.filter((call) => call.method === 'PATCH');
    expect(sent.map((call) => JSON.parse(call.body) as unknown)).toEqual([
      { timezone: 'Asia/Kolkata' },
    ]);
  });

  it('is not asked again in this browser once UTC is kept', async () => {
    browserIn('Asia/Kolkata');
    const { api, user, unmount } = setup('UTC');
    await user.click(await screen.findByRole('button', { name: 'Keep UTC' }));
    expect(screen.queryByRole('region', { name: 'Your time zone' })).not.toBeInTheDocument();
    unmount();
    expect(api.calls.filter((call) => call.method === 'PATCH')).toHaveLength(0);

    signedInAs(LEARNER, {
      'GET /api/v1/me/settings': () => Response.json({ ...SETTINGS, timezone: 'UTC' }),
    });
    renderWithRouter(
      <>
        <ZoneQuestion />
        <SavedZone />
      </>,
    );
    expect(await screen.findByText('saved zone: UTC')).toBeVisible();
    expect(screen.queryByRole('region', { name: 'Your time zone' })).not.toBeInTheDocument();
  });

  it('says so when it was not saved, and can be answered again', async () => {
    browserIn('Asia/Kolkata');
    const { user } = setup('UTC', {
      [PATCH]: () => apiError(503, 'unavailable', 'The service is busy.'),
    });
    await user.click(await screen.findByRole('button', { name: 'Yes, use Asia/Kolkata' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('That was not saved');
    expect(screen.getByRole('button', { name: 'Yes, use Asia/Kolkata' })).toBeVisible();
  });
});
