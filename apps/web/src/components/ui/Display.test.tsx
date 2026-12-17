import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ApiError } from '../../lib/api/errors.ts';
import { axeViolations } from '../../test/axe.ts';
import { Badge } from './Badge.tsx';
import { Card } from './Card.tsx';
import { EmptyState } from './EmptyState.tsx';
import { ErrorState } from './ErrorState.tsx';
import { Icon } from './Icon.tsx';
import { ProgressRing } from './ProgressRing.tsx';
import { Skeleton } from './Skeleton.tsx';

describe('Card and Badge', () => {
  it('uses the heading level it is given', async () => {
    const { container } = render(
      <Card title="Due for review" headingLevel={3} aside={<Badge tone="warning">3 due</Badge>}>
        <p>Three questions are ready to practise again.</p>
      </Card>,
    );
    expect(screen.getByRole('heading', { level: 3, name: 'Due for review' })).toBeInTheDocument();
    expect(screen.getByText('3 due')).toBeInTheDocument();
    expect(container.querySelector('section')).not.toBeNull();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('can be an untitled group', () => {
    const { container } = render(<Card as="div">Plain</Card>);
    expect(screen.queryByRole('heading')).not.toBeInTheDocument();
    expect(container.firstElementChild?.tagName).toBe('DIV');
  });
});

describe('Icon', () => {
  it('is hidden from assistive technology', () => {
    const { container } = render(<Icon name="check" />);
    expect(container.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
  });
});

describe('ProgressRing', () => {
  it('reports progress in words', async () => {
    const { container } = render(<ProgressRing value={12} max={30} label="Problems solved" />);
    const ring = screen.getByRole('progressbar', { name: 'Problems solved' });
    expect(ring).toHaveAttribute('aria-valuenow', '12');
    expect(ring).toHaveAttribute('aria-valuemax', '30');
    expect(ring).toHaveAttribute('aria-valuetext', '12 of 30');
    expect(await axeViolations(container)).toEqual([]);
  });

  it('keeps the value in range', () => {
    render(<ProgressRing value={45} max={30} label="Done" />);
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '30');
  });
});

describe('Skeleton', () => {
  it('announces one label instead of empty shapes', () => {
    render(<Skeleton label="Loading problems" lines={4} />);
    expect(screen.getByRole('status')).toHaveTextContent('Loading problems');
  });
});

describe('EmptyState', () => {
  it('says what is missing and what to do', async () => {
    const { container } = render(
      <EmptyState title="No sessions yet" action={<button type="button">Pick a problem</button>}>
        Finish a practice session and it shows up here.
      </EmptyState>,
    );
    expect(screen.getByRole('heading', { level: 2, name: 'No sessions yet' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Pick a problem' })).toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
  });
});

describe('ErrorState', () => {
  it('shows the API message and a retry button', async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();
    const error = new ApiError({
      kind: 'unavailable',
      status: 503,
      code: 'x',
      message: 'Back in a minute.',
      retryable: true,
    });
    const { container } = render(<ErrorState error={error} onRetry={onRetry} />);
    expect(screen.getByRole('alert')).toHaveTextContent('Back in a minute.');
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    expect(onRetry).toHaveBeenCalledOnce();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('never shows the text of unexpected errors', () => {
    render(<ErrorState error={new Error('Cannot read properties of undefined')} />);
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Something went wrong on our side. Try again.',
    );
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
  });
});
