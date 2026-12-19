import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ToastRegion } from '../../components/ui/Toast.tsx';
import { useToasts } from '../../stores/toasts.ts';
import { apiError, LEARNER, signedInAs } from '../../test/api.ts';
import { renderWithRouter } from '../../test/render.tsx';
import { ReportClip } from './ReportClip.tsx';

const PATH = '/api/v1/audio/course-01-01/report';

function page() {
  return (
    <>
      <ReportClip clipId="course-01-01" />
      <ToastRegion />
    </>
  );
}

beforeEach(() => {
  useToasts.getState().clear();
});

it('asks what is wrong, then sends it', async () => {
  const mock = signedInAs(LEARNER, {
    [`POST ${PATH}`]: () => Response.json({ asset_id: 'course-01-01' }, { status: 201 }),
  });
  const user = userEvent.setup();
  renderWithRouter(page());
  await user.click(await screen.findByRole('button', { name: /Report a problem/ }));
  const dialog = within(await screen.findByRole('dialog'));
  await user.click(dialog.getByRole('button', { name: 'Send report' }));
  expect(dialog.getByText('Choose what is wrong.')).toBeInTheDocument();
  await user.click(dialog.getByRole('radio', { name: 'Wrong or missing words' }));
  await user.type(dialog.getByRole('textbox', { name: /Details/ }), 'Says "fist"');
  await user.click(dialog.getByRole('button', { name: 'Send report' }));
  expect(await screen.findByText('Report sent. Thank you.')).toBeInTheDocument();
  const sent = mock.calls.filter((made) => made.path === PATH);
  expect(sent.map((made) => JSON.parse(made.body) as unknown)).toEqual([
    { reason: 'wrong_word', note: 'Says "fist"' },
  ]);
});

it('keeps the words when sending fails', async () => {
  signedInAs(LEARNER, { [`POST ${PATH}`]: () => apiError(503, 'unavailable', 'Try again soon.') });
  const user = userEvent.setup();
  renderWithRouter(page());
  await user.click(await screen.findByRole('button', { name: /Report a problem/ }));
  const dialog = within(await screen.findByRole('dialog'));
  await user.click(dialog.getByRole('radio', { name: 'Something else' }));
  await user.type(dialog.getByRole('textbox', { name: /Details/ }), 'Odd');
  await user.click(dialog.getByRole('button', { name: 'Send report' }));
  expect(await dialog.findByRole('alert')).toHaveTextContent('Try again soon.');
  expect(dialog.getByRole('textbox', { name: /Details/ })).toHaveValue('Odd');
});

it('is not offered to visitors', async () => {
  signedInAs(null);
  renderWithRouter(
    <>
      <h1>Page</h1>
      {page()}
    </>,
  );
  await screen.findByRole('heading', { name: 'Page' });
  expect(screen.queryByRole('button', { name: /Report a problem/ })).not.toBeInTheDocument();
});
