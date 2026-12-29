import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ADMIN, apiError, type Handler, signedInAs } from '../../test/api.ts';
import { axeViolations } from '../../test/axe.ts';
import { renderWithRouter } from '../../test/render.tsx';
import { SecondStepCard } from './SecondStepCard.tsx';
import { SecondStepGate } from './SecondStepGate.tsx';
import type { SecondStep } from './api.ts';

const STEP = '/api/v1/me/second-step';
const CODES = ['aaaa-bbbb-cccc-dddd', 'eeee-ffff-gggg-hhhh'];
const APP = { key: 'ABCDEFGH234567', link: 'otpauth://totp/x', qr: ['101', '010', '111'] };

/** A server that remembers whether the second step is on, and takes 123456 as its code. */
function server(first: SecondStep, extra: Record<string, Handler> = {}) {
  let now = first;
  const takes = (then: () => Response): Handler => {
    return async (request) => {
      const { code } = (await request.json()) as { code: string };
      return code === '123456' ? then() : apiError(403, 'wrong_code', 'This code is not right.');
    };
  };
  const done: SecondStep = { ...first, state: 'done', recovery_codes_left: 10 };
  return signedInAs(ADMIN, {
    [`GET ${STEP}`]: () => Response.json(now),
    [`POST ${STEP}/set-up`]: () => Response.json(APP),
    [`POST ${STEP}/turn-on`]: takes(() => {
      now = done;
      return Response.json({ recovery_codes: CODES });
    }),
    [`POST ${STEP}/give`]: takes(() => {
      now = done;
      return new Response(null, { status: 204 });
    }),
    [`POST ${STEP}/recovery-codes`]: takes(() => Response.json({ recovery_codes: CODES })),
    [`POST ${STEP}/turn-off`]: takes(() => {
      now = { ...first, state: 'off', recovery_codes_left: 0 };
      return new Response(null, { status: 204 });
    }),
    ...extra,
  });
}

const NEEDED: SecondStep = { state: 'needed', required: true, recovery_codes_left: 10 };
const OFF: SecondStep = { state: 'off', required: true, recovery_codes_left: 0 };

const gate = () => renderWithRouter(<SecondStepGate>the admin pages</SecondStepGate>);
const codeField = () => screen.findByRole('textbox', { name: 'Code' });

describe('in front of the admin pages', () => {
  it('asks for a code, says when it is wrong, and then opens the page', async () => {
    server(NEEDED);
    const user = userEvent.setup();
    const { container } = gate();
    const field = await codeField();
    expect(screen.queryByText('the admin pages')).not.toBeInTheDocument();
    expect(field).toHaveAttribute('autocomplete', 'one-time-code');
    expect(await axeViolations(container)).toEqual([]);

    await user.type(field, '12{Enter}');
    expect(await screen.findByText('Enter the six digits your app shows now.')).toBeVisible();
    await user.type(field, '9999{Enter}');
    expect(await screen.findByText('This code is not right.')).toBeVisible();
    expect(field).toHaveValue('');
    await user.type(field, '123456{Enter}');
    expect(await screen.findByText('the admin pages')).toBeVisible();
  });

  it('leads through setting it up, and waits until the recovery codes are kept', async () => {
    server(OFF);
    const user = userEvent.setup();
    const { container } = gate();
    await user.click(await screen.findByRole('button', { name: 'Set up an app' }));
    expect(await screen.findByText('Enter your password.')).toBeVisible();
    await user.type(screen.getByLabelText('Your password'), 'a long passphrase{Enter}');
    expect(
      await screen.findByRole('img', { name: 'QR code for your authenticator app' }),
    ).toBeVisible();
    expect(screen.getByText('ABCD EFGH 2345 67')).toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);

    await user.type(await codeField(), '123456{Enter}');
    const codes = await screen.findByRole('list', { name: 'Recovery codes' });
    expect(
      within(codes)
        .getAllByRole('listitem')
        .map((item) => item.textContent),
    ).toEqual(CODES);
    expect(screen.queryByText('the admin pages')).not.toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
    await user.click(screen.getByRole('button', { name: 'I have kept them' }));
    expect(await screen.findByText('the admin pages')).toBeVisible();
  });

  it('opens at once where the site does not require it', async () => {
    server({ ...OFF, required: false });
    gate();
    expect(await screen.findByText('the admin pages')).toBeVisible();
  });
});

describe('in the settings', () => {
  it('replaces the recovery codes, and turns it off, each with a code', async () => {
    server({ ...NEEDED, recovery_codes_left: 1 });
    const user = userEvent.setup();
    const { container } = renderWithRouter(<SecondStepCard user={ADMIN} />);
    expect(await screen.findByText(/1 recovery code is left/)).toBeVisible();
    expect(await axeViolations(container)).toEqual([]);
    await user.click(screen.getByRole('button', { name: 'New recovery codes' }));
    await user.type(await codeField(), '123 456{Enter}');
    expect(await screen.findByText('This code is not right.')).toBeVisible();
    await user.type(await codeField(), '123456{Enter}');
    expect(await screen.findByText(CODES[0] ?? '')).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'I have kept them' }));

    await user.click(await screen.findByRole('button', { name: 'Turn it off' }));
    await user.type(await codeField(), '123456{Enter}');
    await waitFor(() => {
      expect(screen.getByText('Off')).toBeVisible();
    });
    expect(screen.getByRole('button', { name: 'Set up an app' })).toBeVisible();
  });
});
