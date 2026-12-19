/** The top of a page: where it sits, its title, what it is for, and the main thing to do. */
import type { ReactNode } from 'react';
import { TextLink } from './Link.tsx';

interface PageHeaderProps {
  readonly title: string;
  /** The page above this one. */
  readonly parent?: { readonly to: string; readonly label: string };
  /** What the page is for, in a sentence or two. */
  readonly children?: ReactNode;
  /** The main action, to the right of the title on a wide screen. */
  readonly actions?: ReactNode;
}

export function PageHeader({ title, parent, children, actions }: PageHeaderProps) {
  return (
    <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between lg:gap-12">
      <div className="flex max-w-prose flex-col gap-2">
        {parent && (
          <p className="text-sm font-semibold">
            <TextLink to={parent.to}>{parent.label}</TextLink>
          </p>
        )}
        <h1 className="text-3xl">{title}</h1>
        {children !== undefined && (
          <div className="flex flex-col gap-2 text-graphite">{children}</div>
        )}
      </div>
      {actions !== undefined && <div className="shrink-0">{actions}</div>}
    </div>
  );
}
