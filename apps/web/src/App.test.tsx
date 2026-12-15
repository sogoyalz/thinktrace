import { render, screen } from '@testing-library/react';
import { App } from './App.tsx';

function mockFetch(impl: () => Promise<Response>) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(impl);
}

describe('App', () => {
  it('renders the page heading inside the main landmark', () => {
    mockFetch(() => new Promise(() => undefined));
    render(<App />);
    expect(screen.getByRole('main')).toContainElement(
      screen.getByRole('heading', { level: 1, name: 'ThinkTrace' }),
    );
    expect(screen.getByRole('status')).toHaveTextContent('Checking the local API');
  });

  it('shows the API version when /health answers ok', async () => {
    const spy = mockFetch(() =>
      Promise.resolve(Response.json({ status: 'ok', service: 'thinktrace-api', version: '0.0.1' })),
    );
    render(<App apiBaseUrl="http://127.0.0.1:9999" />);
    expect(await screen.findByText(/Local API is running \(version 0\.0\.1\)/)).toBeInTheDocument();
    expect(spy).toHaveBeenCalledWith('http://127.0.0.1:9999/health', expect.anything());
  });

  it('says unreachable when the API is down', async () => {
    mockFetch(() => Promise.reject(new TypeError('Failed to fetch')));
    render(<App />);
    expect(await screen.findByText(/unreachable/)).toBeInTheDocument();
  });

  it('says unreachable when /health returns an unexpected body', async () => {
    mockFetch(() => Promise.resolve(Response.json({ hello: 'world' })));
    render(<App />);
    expect(await screen.findByText(/unreachable/)).toBeInTheDocument();
  });

  it('says unreachable on an HTTP error status', async () => {
    mockFetch(() => Promise.resolve(new Response('nope', { status: 500 })));
    render(<App />);
    expect(await screen.findByText(/unreachable/)).toBeInTheDocument();
  });
});
