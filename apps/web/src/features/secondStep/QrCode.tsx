/** A QR code from the API's rows of "0" and "1". Always dark on light, or cameras cannot read it. */
const QUIET = 4; // the empty edge that the standard asks for

export function QrCode({
  rows,
  label,
}: {
  readonly rows: readonly string[];
  readonly label: string;
}) {
  const size = rows.length + 2 * QUIET;
  const dark = rows
    .flatMap((row, y) =>
      Array.from(row, (module, x) =>
        module === '1' ? `M${String(x + QUIET)} ${String(y + QUIET)}h1v1h-1z` : '',
      ),
    )
    .join('');
  return (
    <svg
      role="img"
      aria-label={label}
      viewBox={`0 0 ${String(size)} ${String(size)}`}
      shapeRendering="crispEdges"
      className="size-52 rounded-control"
    >
      <rect width={size} height={size} fill="#fff" />
      <path d={dark} fill="#000" />
    </svg>
  );
}
