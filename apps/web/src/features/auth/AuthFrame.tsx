/**
 * The page that every account form (sign up, sign in, reset) sits in: the form, and next to it on
 * a wide screen a panel with a drawing.
 */
import type { ReactNode } from 'react';
import { SectionArt } from '../../components/ui/SectionArt.tsx';

interface AuthFrameProps {
  readonly title: string;
  readonly intro?: ReactNode;
  readonly children?: ReactNode;
  /** Links to the neighbouring pages, below a rule. */
  readonly footer?: ReactNode;
}

export function AuthFrame({ title, intro, children, footer }: AuthFrameProps) {
  return (
    <div className="mx-auto grid w-full max-w-lg sm:overflow-hidden sm:rounded-dialog sm:border sm:border-rule sm:bg-surface lg:max-w-none lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <div className="flex flex-col gap-6 sm:p-9 lg:p-12">
        <div className="flex flex-col gap-2">
          <h1 className="text-3xl">{title}</h1>
          {intro !== undefined && <div className="flex flex-col gap-2 text-graphite">{intro}</div>}
        </div>
        {children}
        {footer !== undefined && (
          <div className="flex flex-col gap-2 border-t border-rule pt-4">{footer}</div>
        )}
      </div>
      <div className="studio hidden flex-col justify-between gap-12 border-l border-rule bg-paper p-12 lg:flex">
        <SectionArt kind="replay" className="w-full" />
        <p className="max-w-[16ch] text-4xl font-semibold tracking-[-0.025em]">
          Say it out loud. Then see what you said.
        </p>
      </div>
    </div>
  );
}
