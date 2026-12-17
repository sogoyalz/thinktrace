/** The mark: a pen trace that loops once (a thought) and runs on (the explanation). */
export function LogoMark({ size = 32 }: { readonly size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <path
        d="M3 22c4 0 6-3 8-7s4-9 8-9 5 4 3 7-6 4-8 2 0-6 4-6 6 4 7 8 2 6 4 6"
        fill="none"
        stroke="var(--tt-pen)"
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
