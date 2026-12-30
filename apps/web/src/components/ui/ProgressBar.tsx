/** How much of something is done, as a thin bar. The number is beside it, not only in its length. */
interface ProgressBarProps {
  readonly value: number;
  readonly max: number;
  /** What is being counted, e.g. "Problems solved". */
  readonly label: string;
}

export function ProgressBar({ value, max, label }: ProgressBarProps) {
  const safeMax = Math.max(1, max);
  const clamped = Math.min(Math.max(0, value), safeMax);
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={safeMax}
      aria-valuenow={clamped}
      aria-valuetext={`${String(clamped)} of ${String(max)}`}
      className="h-1.5 overflow-hidden rounded-full bg-rule"
    >
      <div
        className="h-full rounded-full bg-pen transition-[width] duration-500 ease-pen forced-color-adjust-none"
        style={{ width: `${String((clamped / safeMax) * 100)}%` }}
      />
    </div>
  );
}
