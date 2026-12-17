import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { axeViolations } from '../../test/axe.ts';
import { Pagination } from './Pagination.tsx';
import { pageWindow } from './pageWindow.ts';

describe('pageWindow', () => {
  it('shows the ends and the pages near the current one', () => {
    expect(pageWindow(1, 1)).toEqual([1]);
    expect(pageWindow(1, 5)).toEqual([1, 2, 3, 4, 5]);
    expect(pageWindow(10, 20)).toEqual([1, 'gap', 8, 9, 10, 11, 12, 'gap', 20]);
    expect(pageWindow(1, 20)).toEqual([1, 2, 3, 'gap', 20]);
    expect(pageWindow(5, 9)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9]);
    expect(pageWindow(4, 10)).toEqual([1, 2, 3, 4, 5, 6, 'gap', 10]);
    expect(pageWindow(20, 20)).toEqual([1, 'gap', 18, 19, 20]);
  });
});

function Pages({ total = 120 }: { readonly total?: number }) {
  const [page, setPage] = useState(1);
  return (
    <Pagination
      page={page}
      pageSize={20}
      total={total}
      onPageChange={setPage}
      label="Problem pages"
    />
  );
}

describe('Pagination', () => {
  it('marks the current page and turns pages with the keyboard', async () => {
    const user = userEvent.setup();
    const { container } = render(<Pages />);
    expect(screen.getByRole('navigation', { name: 'Problem pages' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Page 1' })).toHaveAttribute('aria-current', 'page');
    expect(screen.getByRole('button', { name: 'Previous page' })).toBeDisabled();

    await user.tab();
    expect(screen.getByRole('button', { name: 'Page 1' })).toHaveFocus();
    await user.tab();
    await user.keyboard('{Enter}');
    expect(screen.getByRole('button', { name: 'Page 2' })).toHaveAttribute('aria-current', 'page');
    await user.click(screen.getByRole('button', { name: 'Next page' }));
    expect(screen.getByRole('button', { name: 'Page 3' })).toHaveAttribute('aria-current', 'page');
    await user.click(screen.getByRole('button', { name: 'Page 6' }));
    expect(screen.getByRole('button', { name: 'Next page' })).toBeDisabled();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('renders nothing for a single page', () => {
    const { container } = render(<Pages total={5} />);
    expect(container).toBeEmptyDOMElement();
  });
});
