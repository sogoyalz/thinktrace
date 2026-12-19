/** Code to read, not edit. */
interface CodeBlockProps {
  readonly label: string;
  readonly code: string;
  /** Show line numbers, when the page talks about lines. */
  readonly numbered?: boolean;
}

export function CodeBlock({ label, code, numbered = false }: CodeBlockProps) {
  return (
    <pre
      // Long lines scroll sideways, so the keyboard must be able to reach this.
      // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
      tabIndex={0}
      aria-label={label}
      role="group"
      className="overflow-x-auto rounded-control bg-sunken p-4 text-sm leading-relaxed"
    >
      <code>
        {numbered
          ? code
              .trimEnd()
              .split('\n')
              .map((line, at) => (
                // Lines never move, so their place is their key.
                <span key={at} className="block">
                  <span className="mr-4 inline-block w-6 text-right text-graphite select-none">
                    {at + 1}
                  </span>
                  {line}
                </span>
              ))
          : code.trimEnd()}
      </code>
    </pre>
  );
}
