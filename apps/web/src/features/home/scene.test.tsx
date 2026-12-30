import { act, render, screen } from '@testing-library/react';
import { useSeen } from './scene.ts';

function Picture() {
  return <div ref={useSeen<HTMLDivElement>()} data-testid="picture" />;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

it('plays a picture when it comes on the screen, once', () => {
  let report: (entries: { isIntersecting: boolean }[]) => void = () => undefined;
  const disconnect = vi.fn();
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      disconnect = disconnect;
      observe = vi.fn();
      constructor(callback: typeof report) {
        report = callback;
      }
    },
  );
  render(<Picture />);
  const picture = screen.getByTestId('picture');
  act(() => {
    report([{ isIntersecting: false }]);
  });
  expect(picture).not.toHaveAttribute('data-seen');
  act(() => {
    report([{ isIntersecting: true }]);
  });
  expect(picture).toHaveAttribute('data-seen');
  expect(disconnect).toHaveBeenCalledOnce();
});

it('shows the picture at once where the browser cannot tell', () => {
  vi.stubGlobal('IntersectionObserver', undefined);
  render(<Picture />);
  expect(screen.getByTestId('picture')).toHaveAttribute('data-seen');
});
