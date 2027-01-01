import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { ApiError, type ApiErrorKind } from '../../../lib/api/errors.ts';
import type { UploadState } from '../recorder/uploader.ts';
import { LEARNER, signedInAs } from '../../../test/api.ts';
import { renderWithRouter } from '../../../test/render.tsx';
import { SaveStatus } from './SaveStatus.tsx';
import { leaveOutMeaning } from './saveMessages.ts';

const problem = (kind: ApiErrorKind, message = 'The server said no.') =>
  new ApiError({ kind, status: 400, code: 'x', message, retryable: false });

type Stopped = Extract<UploadState, { kind: 'stopped' }>;
const stopped = (extra: Partial<Stopped> = {}): Stopped => ({
  kind: 'stopped',
  pending: 3,
  error: problem('invalid'),
  remedy: 'event',
  refused: 'candidate.note',
  ...extra,
});

function show(upload: UploadState) {
  const onRetry = vi.fn();
  const onLeaveOut = vi.fn();
  renderWithRouter(<SaveStatus upload={upload} onRetry={onRetry} onLeaveOut={onLeaveOut} />);
  return { onRetry, onLeaveOut, user: userEvent.setup() };
}

describe('whether the work is saved', () => {
  it.each([
    ['network', 'Not connected.'],
    ['rate_limited', 'Saving has to slow down for a moment.'],
    ['server', 'ThinkTrace is having trouble saving.'],
  ] as const)('%s: says that the work waits on this device, and why', (kind, why) => {
    show({ kind: 'waiting', pending: 2, error: problem(kind) });
    expect(screen.getByText('Kept on this device')).toBeVisible();
    expect(screen.getByRole('status')).toHaveTextContent(`${why} Your work is kept on this device`);
  });

  it('asks to keep the page open when this browser cannot store the newest edits', () => {
    show({ kind: 'unstored' });
    expect(screen.getByText('Newest edits not saved')).toBeVisible();
    expect(screen.getByRole('status')).toHaveTextContent('Keep the page open.');
  });

  it('offers to try again, or to go on without the one thing that was refused', async () => {
    const { onRetry, onLeaveOut, user } = show(stopped());
    expect(screen.getByRole('status')).toHaveTextContent(
      'The server said no. It stopped at one version of your notes',
    );
    await user.click(screen.getByRole('button', { name: 'Try saving again' }));
    await user.click(screen.getByRole('button', { name: 'Leave out one version of your notes' }));
    expect(onRetry).toHaveBeenCalledOnce();
    expect(onLeaveOut).toHaveBeenCalledOnce();
  });

  it('asks whoever is signed out to sign in, and goes on if another tab has done so', async () => {
    signedInAs(LEARNER);
    const { onRetry, user } = show(stopped({ error: problem('not_signed_in') }));
    await user.click(screen.getByRole('button', { name: 'Sign in to save it' }));
    await vi.waitFor(() => {
      expect(onRetry).toHaveBeenCalledOnce();
    });
  });
});

it('says what ending without the refused work means', () => {
  expect(leaveOutMeaning(stopped())).toContain('without one version of your notes');
  expect(leaveOutMeaning(stopped({ remedy: null, pending: 1 }))).toContain('The last step is left');
  expect(leaveOutMeaning(stopped({ remedy: null }))).toContain('The last 3 steps are left');
});
