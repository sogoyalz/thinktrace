import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axeViolations } from '../../test/axe.ts';
import { renderWithRouter } from '../../test/render.tsx';
import { Button } from './Button.tsx';
import { ButtonLink, ExternalLink, TextLink } from './Link.tsx';

describe('Button', () => {
  it('is a button that works with Enter and Space', async () => {
    const user = userEvent.setup();
    const onClick = vi.fn();
    render(<Button onClick={onClick}>Save changes</Button>);
    const button = screen.getByRole('button', { name: 'Save changes' });
    expect(button).toHaveAttribute('type', 'button');
    await user.tab();
    expect(button).toHaveFocus();
    await user.keyboard('{Enter}');
    await user.keyboard(' ');
    expect(onClick).toHaveBeenCalledTimes(2);
  });

  it('blocks clicks and says it is busy while loading', async () => {
    const user = userEvent.setup();
    const onClick = vi.fn();
    render(
      <Button loading onClick={onClick}>
        Saving
      </Button>,
    );
    const button = screen.getByRole('button', { name: 'Saving' });
    expect(button).toHaveAttribute('aria-disabled', 'true');
    expect(button).toHaveAttribute('aria-busy', 'true');
    await user.click(button);
    button.focus();
    await user.keyboard('{Enter}');
    await user.keyboard(' ');
    expect(onClick).not.toHaveBeenCalled();
  });

  it('keeps the focus while loading, and works again afterwards', async () => {
    const user = userEvent.setup();
    const onClick = vi.fn();
    const { rerender } = render(<Button onClick={onClick}>Run</Button>);
    await user.tab();
    rerender(
      <Button loading onClick={onClick}>
        Run
      </Button>,
    );
    const button = screen.getByRole('button', { name: 'Run' });
    expect(button).toHaveFocus();
    rerender(<Button onClick={onClick}>Run</Button>);
    expect(button).toHaveFocus();
    expect(button).not.toHaveAttribute('aria-disabled');
    await user.keyboard('{Enter}');
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it('is really disabled when it is not available, also while loading', () => {
    render(
      <Button disabled loading>
        Send
      </Button>,
    );
    expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled();
  });

  it('does not send a form again while it is loading', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn((event: { preventDefault: () => void }) => {
      event.preventDefault();
    });
    const form = (loading: boolean) => (
      <form onSubmit={onSubmit}>
        <input aria-label="Name" />
        <Button type="submit" loading={loading}>
          Send
        </Button>
      </form>
    );
    const { rerender } = render(form(true));
    await user.type(screen.getByRole('textbox', { name: 'Name' }), 'Asha{Enter}');
    await user.click(screen.getByRole('button', { name: 'Send' }));
    expect(onSubmit).not.toHaveBeenCalled();
    rerender(form(false));
    await user.type(screen.getByRole('textbox', { name: 'Name' }), '{Enter}');
    expect(onSubmit).toHaveBeenCalledTimes(1);
  });

  it('can submit a form', () => {
    render(
      <form aria-label="Example">
        <Button type="submit">Send</Button>
      </form>,
    );
    expect(screen.getByRole('button', { name: 'Send' })).toHaveAttribute('type', 'submit');
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <div>
        <Button>Primary</Button>
        <Button variant="secondary">Secondary</Button>
        <Button variant="ghost">Ghost</Button>
        <Button variant="danger">Delete</Button>
        <Button loading>Busy</Button>
      </div>,
    );
    expect(await axeViolations(container)).toEqual([]);
  });
});

describe('links', () => {
  it('TextLink and ButtonLink navigate inside the app with Enter', async () => {
    const user = userEvent.setup();
    const { router } = renderWithRouter(
      <div>
        <TextLink to="/login">Sign in</TextLink>
        <ButtonLink to="/login">Start practising</ButtonLink>
      </div>,
    );
    expect(screen.getByRole('link', { name: 'Start practising' })).toHaveAttribute(
      'href',
      '/login',
    );
    await user.tab();
    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveFocus();
    await user.keyboard('{Enter}');
    expect(router.state.location.pathname).toBe('/login');
  });

  it('ExternalLink says when it opens a new tab', () => {
    render(
      <div>
        <ExternalLink href="https://example.org" newTab>
          Python docs
        </ExternalLink>
        <ExternalLink href="https://example.org/same">Same tab</ExternalLink>
      </div>,
    );
    const newTab = screen.getByRole('link', { name: 'Python docs (opens in a new tab)' });
    expect(newTab).toHaveAttribute('target', '_blank');
    expect(newTab).toHaveAttribute('rel', 'noopener noreferrer');
    expect(screen.getByRole('link', { name: 'Same tab' })).not.toHaveAttribute('target');
  });
});
