import { act, fireEvent, render, screen } from '@testing-library/react';
import { WhenNear } from './WhenNear.tsx';

type Report = (entries: readonly { isIntersecting: boolean }[]) => void;

/** jsdom has no IntersectionObserver: this one says what the test tells it to. */
function fakeObserver() {
  const seen: { report: Report; disconnected: boolean } = {
    report: () => undefined,
    disconnected: false,
  };
  class Observer {
    constructor(report: Report) {
      seen.report = report;
    }
    observe() {
      seen.disconnected = false;
    }
    disconnect() {
      seen.disconnected = true;
    }
  }
  vi.stubGlobal('IntersectionObserver', Observer);
  return seen;
}

const part = <WhenNear fallback={<p>Coming</p>}>{<p>The part</p>}</WhenNear>;

afterEach(() => {
  vi.unstubAllGlobals();
});

it('shows the part once the reader comes near it', () => {
  const observer = fakeObserver();
  render(part);
  expect(screen.getByText('Coming')).toBeVisible();
  act(() => {
    observer.report([{ isIntersecting: false }]);
  });
  expect(screen.queryByText('The part')).not.toBeInTheDocument();
  act(() => {
    observer.report([{ isIntersecting: true }]);
  });
  expect(screen.getByText('The part')).toBeVisible();
  expect(observer.disconnected).toBe(true);
});

it('shows it as soon as the keyboard is used', () => {
  fakeObserver();
  render(part);
  fireEvent.keyDown(document.body, { key: 'Tab' });
  expect(screen.getByText('The part')).toBeVisible();
});

it('shows it at once in a browser that cannot tell', () => {
  render(part);
  expect(screen.getByText('The part')).toBeVisible();
});
