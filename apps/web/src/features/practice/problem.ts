/** The loosely typed parts of a problem (content JSON), read safely for display. */

export interface Hint {
  readonly id: string;
  readonly level: number;
  readonly text: string;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/** Hints in the order they open: by level, then as listed. Malformed entries are skipped. */
export function parseHints(hints: readonly unknown[]): Hint[] {
  return hints
    .filter(isRecord)
    .flatMap((hint) =>
      typeof hint.id === 'string' && typeof hint.level === 'number' && typeof hint.text === 'string'
        ? [{ id: hint.id, level: hint.level, text: hint.text }]
        : [],
    )
    .sort((a, b) => a.level - b.level);
}

/** A list of short texts (constraints, assumptions); anything else is skipped. */
export function textList(values: readonly unknown[]): string[] {
  return values.filter((value): value is string => typeof value === 'string');
}

/** The input description: parameter name and what it holds. */
export function inputSpec(spec: Readonly<Record<string, unknown>>): [string, string][] {
  return Object.entries(spec).flatMap(([name, about]) =>
    typeof about === 'string' ? [[name, about] as [string, string]] : [],
  );
}

/** A value the way Python prints it: [1, 2], 'text', True, None, {'a': 1}. */
export function showValue(value: unknown): string {
  if (value === null || value === undefined) return 'None';
  if (value === true) return 'True';
  if (value === false) return 'False';
  if (typeof value === 'number') return String(value);
  if (typeof value === 'string')
    return `'${value.replaceAll('\\', '\\\\').replaceAll("'", "\\'")}'`;
  if (Array.isArray(value)) return `[${value.map(showValue).join(', ')}]`;
  if (isRecord(value)) {
    return `{${Object.entries(value)
      .map(([key, item]) => `${showValue(key)}: ${showValue(item)}`)
      .join(', ')}}`;
  }
  return JSON.stringify(value);
}
