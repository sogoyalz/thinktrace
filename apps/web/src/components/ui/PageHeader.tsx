/**
 * The top of a section's page: where the page sits, its title, what it is for, the main thing to
 * do and a drawing.
 */
import type { ReactNode } from 'react';
import { Band } from './Band.tsx';
import { TextLink } from './Link.tsx';
import type { SectionArtKind } from './SectionArt.tsx';

interface PageHeaderProps {
  readonly title: string;
  readonly art?: SectionArtKind;
  /** The page above this one. */
  readonly parent?: { readonly to: string; readonly label: string };
  /** What the page is for, in a sentence or two. */
  readonly children?: ReactNode;
  /** The main action. */
  readonly actions?: ReactNode;
}

export function PageHeader({ title, art, parent, children, actions }: PageHeaderProps) {
  return (
    <Band {...(art && { art })}>
      {parent && (
        <p className="text-sm font-semibold">
          <TextLink to={parent.to}>{parent.label}</TextLink>
        </p>
      )}
      <h1 className="text-4xl">{title}</h1>
      {children !== undefined && (
        <div className="flex flex-col gap-2 text-graphite">{children}</div>
      )}
      {actions !== undefined && <div className="mt-2">{actions}</div>}
    </Band>
  );
}
