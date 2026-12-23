/** The top of a page: its title and what goes with it, over a line, and a drawing. */
import type { ReactNode } from 'react';
import { SectionArt, type SectionArtKind } from './SectionArt.tsx';

interface BandProps {
  readonly art?: SectionArtKind;
  readonly children: ReactNode;
}

export function Band({ art, children }: BandProps) {
  return (
    <div className="flex items-end justify-between gap-12 border-b border-rule pb-6 sm:pb-8">
      <div className="flex max-w-prose min-w-0 flex-col items-start gap-3">{children}</div>
      {art && <SectionArt kind={art} className="hidden w-60 shrink-0 lg:block" />}
    </div>
  );
}
