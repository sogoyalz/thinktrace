import { render, screen } from '@testing-library/react';
import { StatusPage } from './StatusPage.tsx';

function mockFetch(impl: () => Promise<Response>) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(impl);
}

describe('StatusPage', () => {
  it('has a heading and starts by checking', () => {
    mockFetch(() => new Promise(() => undefined));
    render(<StatusPage />);
    expect(screen.getByRole('heading', { level: 1, name: 'System status' })).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent('Checking the API');
  });

  it('shows the API version when /health answers ok', async () => {
    const spy = mockFetch(() =>
      Promise.resolve(Response.json({ status: 'ok', service: 'thinktrace-api', version: '0.0.1' })),
    );
    render(<StatusPage apiBaseUrl="http://127.0.0.1:9999" />);
    expect(await screen.findByText(/The API is running \(version 0\.0\.1\)/)).toBeInTheDocument();
    expect(spy).toHaveBeenCalledWith('http://127.0.0.1:9999/health', expect.anything());
  });

  it('says unreachable when the API is down', async () => {
    mockFetch(() => Promise.reject(new TypeError('Failed to fetch')));
    render(<StatusPage />);
    expect(await screen.findByText(/unreachable/)).toBeInTheDocument();
  });

  it('says unreachable when /health returns an unexpected body', async () => {
    mockFetch(() => Promise.resolve(Response.json({ hello: 'world' })));
    render(<StatusPage />);
    expect(await screen.findByText(/unreachable/)).toBeInTheDocument();
  });

  it('says unreachable on an HTTP error status', async () => {
    mockFetch(() => Promise.resolve(new Response('nope', { status: 500 })));
    render(<StatusPage />);
    expect(await screen.findByText(/unreachable/)).toBeInTheDocument();
  });
});
