/**
 * A small drawing of what a problem or a subject is about: the shape of the data, or the thing
 * itself. Always next to its name, so hidden from screen readers.
 */
import { cx } from '../../lib/cx.ts';

export type GlyphName = keyof typeof GLYPHS;

const box = (x: number, y: number, width: number, height = width) =>
  `M${String(x)} ${String(y)}h${String(width)}v${String(height)}h${String(-width)}z`;
const dot = (x: number, y: number, r: number) =>
  `M${String(x - r)} ${String(y)}a${String(r)} ${String(r)} 0 1 0 ${String(2 * r)} 0a${String(r)} ${String(r)} 0 1 0 ${String(-2 * r)} 0z`;

interface Drawing {
  /** Lines. */
  readonly line: string;
  /** The part to look at, filled. */
  readonly lit: string;
}

const drawing = (line: string, lit: string): Drawing => ({ line, lit });

/* Drawn on 48 by 48. */
const GLYPHS = {
  // The shapes that problems are made of.
  array: drawing(box(5, 18, 38, 12) + 'M14.5 18v12M24 18v12M33.5 18v12', box(24, 18, 9.5, 12)),
  counts: drawing('M6 40h36' + box(10, 28, 7, 12) + box(31, 22, 7, 18), box(20.5, 11, 7, 29)),
  hash: drawing(
    box(7, 8, 12, 32) + 'M7 18.7h12M7 29.3h12M19 13.5h9M19 34.5h9' + box(28, 29, 12, 11),
    box(28, 8, 12, 11),
  ),
  sets: drawing(
    dot(18, 24, 12) + dot(30, 24, 12),
    'M24 13.6a12 12 0 0 1 0 20.8a12 12 0 0 1 0-20.8z',
  ),
  stack: drawing('M10 12v28h28V12' + box(15, 30, 18, 6) + box(15, 21, 18, 6), box(15, 12, 18, 6)),
  queue: drawing(
    'M4 15h40M4 33h40' + box(17, 19, 8, 10) + box(28, 19, 8, 10) + 'M40 24h5M42.5 21l3 3-3 3',
    box(6, 19, 8, 10),
  ),
  list: drawing(
    dot(9, 24, 5) +
      dot(39, 24, 5) +
      'M14 24h5M29 24h5M17 21.5l2.5 2.5-2.5 2.5M32 21.5l2.5 2.5-2.5 2.5',
    dot(24, 24, 5),
  ),
  cycle: drawing(
    dot(8, 34, 4) +
      'M12 32l6-4' +
      dot(22, 26, 4) +
      dot(32, 38, 4) +
      'M25 21l4-6M35 17l2 4M38 29l-3 5M28 36l-4-6',
    dot(32, 12, 4) + dot(39, 25, 4),
  ),
  merge: drawing(
    'M5 12h12c8 0 6 12 14 12h12M5 36h12c8 0 6-12 14-12M38 19l5 5-5 5',
    dot(5.5, 12, 3) + dot(5.5, 36, 3),
  ),
  pointers: drawing(
    box(5, 12, 38, 11) +
      'M14.5 12v11M24 12v11M33.5 12v11M9.7 40V29M6.5 32l3.2-3.4L13 32M38.2 40V29M35 32l3.2-3.4 3.3 3.4',
    box(5, 12, 9.5, 11) + box(33.5, 12, 9.5, 11),
  ),
  window: drawing(
    box(4, 19, 40, 10) + 'M12 19v10M20 19v10M28 19v10M36 19v10' + box(12, 11, 24, 26),
    box(12, 19, 24, 10),
  ),
  halves: drawing(box(4, 10, 40, 8) + box(24, 21, 20, 8) + 'M24 10v8M34 21v8', box(34, 32, 10, 8)),
  steps: drawing('M5 41V33h10v-8h10v-8h10V9h8v32z', box(35, 9, 8, 8)),
  tree: drawing(
    'M21 13l-7 9M27 13l7 9M11 28l-4 7M15 28l3 7' +
      dot(12.5, 25, 4) +
      dot(6, 38, 3.5) +
      dot(19, 38, 3.5) +
      dot(35.5, 25, 4),
    dot(24, 10, 5),
  ),
  heap: drawing(
    'M24 9L10 23M24 9l14 14M10 23l-5 13M10 23l6 13M38 23l-6 13' +
      dot(10, 23, 4) +
      dot(38, 23, 4) +
      dot(5.5, 37, 3) +
      dot(17, 37, 3) +
      dot(31, 37, 3),
    dot(24, 10, 6),
  ),
  graph: drawing(
    'M12 12l24 5M12 12l3 24M36 17L15 36M36 17l1 20M15 36l22 1' +
      dot(12, 12, 4.5) +
      dot(15, 36, 4.5) +
      dot(37, 37, 4.5),
    dot(36, 17, 5),
  ),
  grid: drawing(
    box(7, 7, 34) + 'M18.3 7v34M29.7 7v34M7 18.3h34M7 29.7h34',
    'M7 7h11.3v22.7h22.7V41H18.3V29.7H7z',
  ),
  branches: drawing(
    'M8 24h8M16 24l10-12M16 24l10 12M26 12l10-5M26 12l10 5M26 36l10-5M26 36l10 5' +
      dot(39, 7, 3) +
      dot(39, 31, 3) +
      dot(39, 41, 3),
    dot(39, 17, 3.5) + dot(26, 12, 3.5) + dot(9, 24, 4),
  ),
  intervals: drawing(
    'M5 12h18M29 12h13M12 22h20M5 8v8M23 8v8M29 8v8M42 8v8M12 18v8M32 18v8',
    box(5, 32, 38, 7),
  ),

  // The subjects of questions and drills.
  chip: drawing(
    box(12, 12, 24) +
      'M18 12V6M24 12V6M30 12V6M18 42v-6M24 42v-6M30 42v-6M12 18H6M12 24H6M12 30H6M42 18h-6M42 24h-6M42 30h-6',
    box(19, 19, 10),
  ),
  threads: drawing('M5 13c12 0 12 22 38 22M5 24h38M5 35c12 0 12-22 38-22', dot(23.5, 24, 4.5)),
  database: drawing(
    'M9 12v24c0 3.5 6.7 6 15 6s15-2.5 15-6V12M9 20c0 3.5 6.7 6 15 6s15-2.5 15-6M9 28c0 3.5 6.7 6 15 6s15-2.5 15-6',
    'M9 12c0-3.5 6.7-6 15-6s15 2.5 15 6-6.7 6-15 6-15-2.5-15-6z',
  ),
  network: drawing(
    dot(24, 24, 18) + 'M6 24h36M24 6c-13 10-13 26 0 36M24 6c13 10 13 26 0 36',
    dot(24, 24, 4.5),
  ),
  objects: drawing(
    box(5, 30, 14, 11) + box(29, 30, 14, 11) + 'M12 30v-6h24v6M24 24v-6',
    box(16, 7, 16, 11),
  ),
  checks: drawing(
    'M22 14h20M22 25h20M22 36h20M6 24l3.5 3.5L16 20M6 35l3.5 3.5L16 31',
    dot(11, 13, 4.5),
  ),
  page: drawing('M11 5h19l8 8v30H11zM30 5v8h8M17 30h15M17 36h10', box(17, 17, 9, 8)),
  people: drawing(
    dot(16, 16, 6) + 'M5 39c0-8 4-13 11-13s11 5 11 13zM31 27c7 0 12 4 12 12h-9',
    dot(33, 17, 5),
  ),
  system: drawing(
    box(4, 18, 12) + box(32, 6, 12) + box(32, 30, 12) + 'M16 24h5M27 21l5-9M27 27l5 9',
    dot(24, 24, 4.5),
  ),
  speak: drawing(
    'M12 23a12 12 0 0 0 24 0M24 35v7M17 42h14',
    'M24 5a6 6 0 0 1 6 6v11a6 6 0 0 1-12 0V11a6 6 0 0 1 6-6z',
  ),
  timer: drawing(dot(24, 27, 15) + 'M19 6h10M24 6v6M36 13l3-3', 'M24 27V15a12 12 0 0 1 12 12z'),
  interrupt: drawing('M5 10h27v17H18l-7 7v-7H5z', 'M22 22h21v14h-5v6l-6-6H22z'),
  pressure: drawing(
    'M6 36a18 18 0 1 1 36 0M12 36h.01M16 25h.01M36 36h.01M24 36l9-13',
    dot(24, 36, 4),
  ),
  bug: drawing(
    'M17 14a7 7 0 0 1 14 0M14 25H5M43 25h-9M14 18l-6-5M34 18l6-5M15 34l-7 5M33 34l7 5M24 15v25',
    'M14 24a10 10 0 0 1 20 0v6a10 10 0 0 1-20 0z',
  ),
  review: drawing('M5 10h26M5 19h18M5 28h12M5 37h10M36 36l7 7', dot(29, 29, 10)),
  match: drawing('M5 12h26v14H16l-6 6v-6H5zM22 32v5h21V22h-6', box(11, 17, 14, 4)),
  compare: drawing(
    'M24 7v34M15 41h18M9 13h30M9 13L4 27h10zM39 13l-5 14h10z',
    'M34 27h10a5 5 0 0 1-10 0z',
  ),
} as const;

/** The drawing on a tile of its own colour. */
export function GlyphTile({
  name,
  className,
}: {
  readonly name: GlyphName;
  readonly className?: string;
}) {
  const { line, lit } = GLYPHS[name];
  return (
    <span
      aria-hidden="true"
      className={cx(
        'inline-flex size-12 shrink-0 items-center justify-center rounded-control bg-pen-soft text-pen',
        className,
      )}
    >
      <svg viewBox="0 0 48 48" focusable="false" className="size-8">
        <path d={lit} fill="var(--tt-mark)" />
        <path
          d={line + lit}
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </span>
  );
}
