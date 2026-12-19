/** The narrow single-column page that every account form (sign up, sign in, reset) sits in. */
import type { ReactNode } from 'react';

interface AuthFrameProps {
  readonly title: string;
  readonly intro?: ReactNode;
  readonly children?: ReactNode;
  /** Links to the neighbouring pages, below a rule. */
  readonly footer?: ReactNode;
}

export function AuthFrame({ title, intro, children, footer }: AuthFrameProps) {
  return (
    <div className="mx-auto flex w-full max-w-lg flex-col gap-6 sm:mt-4 sm:rounded-panel sm:border sm:border-rule sm:bg-surface sm:p-9">
      <div className="flex flex-col gap-2">
        <h1 className="text-3xl">{title}</h1>
        {intro !== undefined && <div className="flex flex-col gap-2 text-graphite">{intro}</div>}
      </div>
      {children}
      {footer !== undefined && (
        <div className="flex flex-col gap-2 border-t border-rule pt-4">{footer}</div>
      )}
    </div>
  );
}
