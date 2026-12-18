/** Code to read, not edit. */
export function CodeBlock({ label, code }: { readonly label: string; readonly code: string }) {
  return (
    <pre
      // Long lines scroll sideways, so the keyboard must be able to reach this.
      // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
      tabIndex={0}
      aria-label={label}
      role="group"
      className="overflow-x-auto rounded-control bg-sunken p-4 text-sm leading-relaxed"
    >
      <code>{code.trimEnd()}</code>
    </pre>
  );
}
