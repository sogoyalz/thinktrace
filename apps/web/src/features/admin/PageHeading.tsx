import type { ReactNode } from 'react';

export function PageHeading({
  title,
  children,
}: {
  readonly title: string;
  readonly children?: ReactNode;
}) {
  return (
    <div className="flex max-w-prose flex-col gap-2">
      <h1 className="text-3xl">{title}</h1>
      {children && <p className="text-graphite">{children}</p>}
    </div>
  );
}
