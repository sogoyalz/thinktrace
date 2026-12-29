import { render, screen, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { axeViolations } from '../../test/axe.ts';
import { AnswerCheck } from './AnswerCheck.tsx';
import { pointsFound } from './check.ts';

const LISTS = [
  { id: 'clarify', title: 'Questions to ask first', points: ['Do links expire?'] },
  { id: 'components', title: 'The main parts', points: ['a cache', 'a key-value store'] },
];

describe('AnswerCheck', () => {
  it('shows each point found with the learner’s own words', async () => {
    const check = {
      points: { clarify: [], components: [{ point: 1, quote: 'Codes go in a key-value store.' }] },
      readable: true,
      only_names: false,
      mistakes: [],
    };
    const { container } = render(<AnswerCheck check={check} lists={LISTS} />);
    expect(screen.getByText(/Words from 1 of 3 points turned up/)).toBeVisible();
    const found = screen.getByRole('list', { name: 'Points found' });
    expect(within(found).getAllByRole('listitem')).toHaveLength(1);
    expect(within(found).getByText('a key-value store')).toBeVisible();
    expect(within(found).getByText('Codes go in a key-value store.')).toBeVisible();
    expect(screen.queryByText('Worth a second look')).not.toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('says that finding nothing proves nothing', () => {
    render(
      <AnswerCheck
        check={{ points: { clarify: [] }, readable: true, only_names: false, mistakes: [] }}
        lists={LISTS}
      />,
    );
    expect(screen.getByText(/None of the points turned up/)).toBeVisible();
    expect(screen.getByText(/can miss a point you made in your own way/)).toBeVisible();
    expect(screen.queryByRole('list')).not.toBeInTheDocument();
  });

  it('shows words close to a mistake as a question, not a verdict', () => {
    const mistakes = [{ mistake: 'no plan for collisions', quote: 'Collisions never happen.' }];
    render(
      <AnswerCheck
        check={{ points: { clarify: [] }, readable: true, only_names: false, mistakes }}
        lists={LISTS}
      />,
    );
    const list = screen.getByRole('list', { name: 'Worth a second look' });
    expect(within(list).getByText('Collisions never happen.')).toBeVisible();
    expect(screen.getByText(/You may have meant something else/)).toBeVisible();
  });

  it('leaves out a point that this release of the content no longer has', () => {
    const points = { components: [{ point: 7, quote: 'Something.' }] };
    render(
      <AnswerCheck
        check={{ points, readable: true, only_names: false, mistakes: [] }}
        lists={LISTS}
      />,
    );
    expect(screen.queryByText('Something.')).not.toBeInTheDocument();
  });

  it('shows nothing when there were no words to look at', () => {
    const check = {
      choice: { expected: 'consistent', correct: true },
      readable: true,
      only_names: false,
      mistakes: [],
    };
    const { container } = render(<AnswerCheck check={check} lists={LISTS} />);
    expect(container).toBeEmptyDOMElement();
    expect(pointsFound(null)).toBeNull();
  });
});
