import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { axeViolations } from '../../test/axe.ts';
import { SearchBox } from './SearchBox.tsx';

function Search({ onSearch }: { readonly onSearch: (q: string) => void }) {
  const [value, setValue] = useState('');
  return (
    <SearchBox label="Search problems" value={value} onChange={setValue} onSearch={onSearch} />
  );
}

describe('SearchBox', () => {
  it('is a search landmark that searches on Enter', async () => {
    const user = userEvent.setup();
    const onSearch = vi.fn();
    const { container } = render(<Search onSearch={onSearch} />);
    expect(screen.getByRole('search')).toBeInTheDocument();
    await user.type(
      screen.getByRole('searchbox', { name: 'Search problems' }),
      '  two sum {Enter}',
    );
    expect(onSearch).toHaveBeenLastCalledWith('two sum');
    expect(await axeViolations(container)).toEqual([]);
  });

  it('clears with Escape or the clear button and searches again', async () => {
    const user = userEvent.setup();
    const onSearch = vi.fn();
    render(<Search onSearch={onSearch} />);
    const box = screen.getByRole('searchbox');
    await user.type(box, 'graphs');
    await user.keyboard('{Escape}');
    expect(box).toHaveValue('');
    expect(onSearch).toHaveBeenLastCalledWith('');

    await user.type(box, 'heaps');
    await user.click(screen.getByRole('button', { name: 'Clear search' }));
    expect(box).toHaveValue('');
    expect(box).toHaveFocus();
    expect(screen.queryByRole('button', { name: 'Clear search' })).not.toBeInTheDocument();
  });

  it('submits with the Search button', async () => {
    const user = userEvent.setup();
    const onSearch = vi.fn();
    render(<Search onSearch={onSearch} />);
    await user.type(screen.getByRole('searchbox'), 'dp');
    await user.click(screen.getByRole('button', { name: 'Search' }));
    expect(onSearch).toHaveBeenCalledWith('dp');
  });
});
