/** The hand-drawn underline under the current page's nav link. It draws itself once when the page changes. */
export function PenUnderline() {
  return (
    <svg
      className="pointer-events-none absolute inset-x-2 -bottom-0.5 h-2 w-[calc(100%-1rem)]"
      viewBox="0 0 100 8"
      preserveAspectRatio="none"
      aria-hidden="true"
      focusable="false"
    >
      <path
        d="M2 5.5C20 2.5 38 6.5 56 4s30-1 42 1"
        fill="none"
        stroke="var(--tt-pen)"
        strokeWidth="2.4"
        strokeLinecap="round"
        vectorEffect="non-scaling-stroke"
        pathLength={100}
        style={{ strokeDasharray: 100, ['--tt-trace-length' as string]: 100 }}
        className="animate-[tt-draw_420ms_var(--ease-pen)_both]"
      />
    </svg>
  );
}
