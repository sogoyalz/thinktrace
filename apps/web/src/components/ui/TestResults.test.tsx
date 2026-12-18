import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axeViolations } from '../../test/axe.ts';
import { type TestResult, TestResults } from './TestResults.tsx';
import { defined } from '../../test/defined.ts';

const RESULTS: TestResult[] = [
  { id: '1', name: 'example 1', status: 'passed' },
  { id: '2', name: 'empty list', status: 'failed', input: '[]', expected: '[]', actual: 'None' },
  { id: '3', name: 'large input', status: 'timeout', message: 'Stopped after 2 seconds.' },
  { id: '4', name: 'case 4', status: 'failed', hidden: true, expected: 'secret', actual: 'x' },
];

describe('TestResults', () => {
  it('summarises and labels each result in words', async () => {
    const { container } = render(<TestResults results={RESULTS} />);
    expect(screen.getByRole('region', { name: 'Test results' })).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent('1 of 4 tests passed');
    const items = screen.getAllByRole('listitem');
    expect(within(defined(items[0])).getByText('Passed')).toBeInTheDocument();
    expect(within(defined(items[2])).getByText('Took too long')).toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
  });

  it('opens failure details', async () => {
    // <details> opens with Enter and Space in browsers; jsdom only models the click.
    const user = userEvent.setup();
    render(<TestResults results={RESULTS} />);
    const summaries = screen.getAllByText('Show details');
    expect(summaries).toHaveLength(2);
    expect(screen.getByText('None')).not.toBeVisible();
    await user.click(defined(summaries[0]));
    expect(screen.getByText('None')).toBeVisible();
    expect(screen.getByText('Got')).toBeInTheDocument();
  });

  it('shows hidden tests without their contents', () => {
    render(<TestResults results={RESULTS} />);
    expect(screen.getByText('Hidden test: case 4')).toBeInTheDocument();
    expect(screen.queryByText('secret')).not.toBeInTheDocument();
  });

  it('shows what a test printed, even when it passed, and marks tests that did not run', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <TestResults
        results={[
          { id: 'a', name: 'example 1', status: 'passed', output: 'checking 3\n' },
          { id: 'b', name: 'example 2', status: 'not_run' },
          { id: 'c', name: 'case 3', status: 'passed', hidden: true, output: 'secret print' },
        ]}
      />,
    );
    const items = screen.getAllByRole('listitem');
    expect(within(defined(items[1])).getByText('Not run')).toBeInTheDocument();
    expect(within(defined(items[1])).queryByText('Show details')).not.toBeInTheDocument();
    expect(screen.getAllByText('Show details')).toHaveLength(1);
    await user.click(screen.getByText('Show details'));
    expect(screen.getByText('Printed')).toBeVisible();
    expect(screen.getByText('checking 3')).toBeVisible();
    expect(screen.queryByText('secret print')).not.toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
  });
});
