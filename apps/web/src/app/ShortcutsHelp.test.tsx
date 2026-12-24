import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { signedInAs } from '../test/api.ts';
import { axeViolations } from '../test/axe.ts';
import { loadPages } from '../test/pages.ts';
import { renderRoutes } from '../test/render.tsx';
import { routes } from './routes.ts';

await loadPages(routes);

it('lists the keyboard shortcuts from the bottom of a page, and gives the focus back', async () => {
  signedInAs(null);
  const user = userEvent.setup();
  const { container } = renderRoutes(routes, '/about');
  const button = await screen.findByRole('button', { name: 'Keyboard shortcuts' });
  await user.click(button);
  const dialog = screen.getByRole('dialog', { name: 'Keyboard shortcuts' });
  expect(within(dialog).getByRole('heading', { name: 'In the code editor' })).toBeVisible();
  expect(await axeViolations(container, { page: true })).toEqual([]);
  await user.click(within(dialog).getByRole('button', { name: 'Close' }));
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  expect(button).toHaveFocus();
});
