import type { ComponentPropsWithRef, ReactNode } from 'react';
import { Link as RouterLink, type LinkProps as RouterLinkProps } from 'react-router';
import { cx } from '../../lib/cx.ts';
import { type ButtonSize, type ButtonVariant, ROW_LINK, buttonClasses } from './styles.ts';

const TEXT_LINK =
  'text-pen underline decoration-1 underline-offset-[0.2em] hover:decoration-2 visited:text-pen';

interface TextLinkProps extends RouterLinkProps {
  readonly children: ReactNode;
}

/** A link inside the app (client-side navigation). */
export function TextLink({ className, children, ...rest }: TextLinkProps) {
  return (
    <RouterLink className={cx(TEXT_LINK, className)} {...rest}>
      {children}
    </RouterLink>
  );
}

/** The main link of a list row: the whole row opens it (see ROW in styles.ts). */
export function RowLink({ className, children, ...rest }: TextLinkProps) {
  return (
    <RouterLink className={cx(ROW_LINK, className)} {...rest}>
      {children}
    </RouterLink>
  );
}

interface ExternalLinkProps extends Omit<ComponentPropsWithRef<'a'>, 'target' | 'rel'> {
  readonly href: string;
  readonly newTab?: boolean;
}

/** A link to another site. In a new tab, screen readers are told so. */
export function ExternalLink({ newTab = false, className, children, ...rest }: ExternalLinkProps) {
  return (
    <a
      className={cx(TEXT_LINK, className)}
      {...(newTab ? { target: '_blank', rel: 'noopener noreferrer' } : { rel: 'noopener' })}
      {...rest}
    >
      {children}
      {newTab && (
        <>
          {' '}
          <span className="sr-only">(opens in a new tab)</span>
        </>
      )}
    </a>
  );
}

interface ButtonLinkProps extends RouterLinkProps {
  readonly variant?: ButtonVariant;
  readonly size?: ButtonSize;
}

/** Navigation that looks like a button ("Start practising"). Still a link to assistive technology. */
export function ButtonLink({
  variant = 'primary',
  size = 'md',
  className,
  ...rest
}: ButtonLinkProps) {
  return <RouterLink className={buttonClasses(variant, size, className)} {...rest} />;
}
