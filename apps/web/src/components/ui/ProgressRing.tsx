/** Progress drawn as the pen trace closing a circle, e.g. "12 of 30 problems solved". */
import { cx } from '../../lib/cx.ts';

interface ProgressRingProps {
  readonly value: number;
  readonly max: number;
  /** What is being counted, e.g. "Problems solved". */
  readonly label: string;
  readonly size?: number;
  readonly className?: string;
}

export function ProgressRing({ value, max, label, size = 88, className }: ProgressRingProps) {
  const safeMax = Math.max(1, max);
  const clamped = Math.min(Math.max(0, value), safeMax);
  const stroke = 7;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - clamped / safeMax);
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={safeMax}
      aria-valuenow={clamped}
      aria-valuetext={`${String(clamped)} of ${String(max)}`}
      className={cx('relative inline-flex shrink-0 items-center justify-center', className)}
      style={{ width: size, height: size }}
    >
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${String(size)} ${String(size)}`}
        aria-hidden="true"
        focusable="false"
      >
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="var(--tt-rule)"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="var(--tt-pen)"
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform={`rotate(-90 ${String(size / 2)} ${String(size / 2)})`}
          className="transition-[stroke-dashoffset] duration-700 ease-pen"
        />
      </svg>
      <span
        aria-hidden="true"
        className="absolute font-casual text-lg font-bold [font-variation-settings:'CASL'_1]"
      >
        {clamped}
        <span className="text-sm font-normal text-graphite">/{max}</span>
      </span>
    </div>
  );
}
