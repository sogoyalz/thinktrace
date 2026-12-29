/** The frame keeps its shape from one visit to the next, so that pages do not move as they load. */
import { screen, waitFor } from '@testing-library/react';
import { Header } from '../../app/Header.tsx';
import { HEALTH, LEARNER, signedInAs } from '../../test/api.ts';
import { renderWithRouter } from '../../test/render.tsx';
import { useKeepShell } from './shell.ts';
import { VerifyEmailBanner } from './VerifyEmailBanner.tsx';

const KEY = 'thinktrace.shell';
const NEW_LEARNER = { ...LEARNER, email_verified: false };

function Frame() {
  useKeepShell();
  return (
    <>
      <Header />
      <VerifyEmailBanner />
    </>
  );
}

/** Opens the frame with a sign-in that is answered only when asked to. */
function open(user: typeof NEW_LEARNER | typeof LEARNER | null) {
  let answer: () => void = () => undefined;
  const asked = new Promise<void>((resolve) => {
    answer = resolve;
  });
  signedInAs(user, {
    'GET /api/v1/auth/me': async () => {
      await asked;
      return user === null
        ? Response.json({ error: { code: 'not_signed_in' } }, { status: 401 })
        : Response.json(user);
    },
    'GET /health': () => Response.json(HEALTH),
  });
  renderWithRouter(<Frame />);
  return { answer };
}

const dashboard = () => screen.queryAllByRole('link', { name: 'Dashboard', hidden: true });
const reminder = () => document.querySelector('section[aria-label^="Confirm your e-mail"]');

it('has the menu and the space for the reminder before the sign-in is known', async () => {
  localStorage.setItem(KEY, 'unconfirmed');
  const { answer } = open(NEW_LEARNER);
  expect(dashboard()).not.toHaveLength(0);
  expect(reminder()).toHaveClass('invisible');
  answer();
  expect(await screen.findByText(NEW_LEARNER.email, { selector: 'strong' })).toBeInTheDocument();
  expect(reminder()).not.toHaveClass('invisible');
});

it('keeps the shape for next time, and forgets it when nobody is signed in', async () => {
  const first = open(LEARNER);
  expect(dashboard()).toHaveLength(0);
  first.answer();
  await waitFor(() => {
    expect(localStorage.getItem(KEY)).toBe('signed in');
  });
  document.body.replaceChildren();

  const later = open(null);
  expect(dashboard()).not.toHaveLength(0);
  expect(reminder()).toBeNull();
  later.answer();
  await waitFor(() => {
    expect(dashboard()).toHaveLength(0);
  });
  expect(localStorage.getItem(KEY)).toBeNull();
});
