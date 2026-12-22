/**
 * Text the server can store. A null character, and half of a surrogate pair (what is left when
 * an emoji is cut in two), are valid in a JavaScript string but not in the database. A program
 * can print either. Each becomes U+FFFD, the character for "something unreadable was here".
 * The API does the same (thinktrace_api/text_safety.py); doing it here first keeps the copy on
 * this device and the server's the same.
 */
const UNSTORABLE = /[\0\p{Surrogate}]/gu; // with the u flag, only surrogates that stand alone

export function storableText(text: string): string {
  return text.replace(UNSTORABLE, '\uFFFD');
}

/** Code: null characters are taken out, so that it never grows past its size limit. */
export function storableCode(source: string): string {
  return storableText(source.replaceAll('\0', ''));
}

/** The same for every string and key inside a value made of plain objects and arrays. */
export function storableValue<T>(value: T): T {
  if (typeof value === 'string') return storableText(value) as T;
  if (Array.isArray(value)) return value.map((item: unknown) => storableValue(item)) as T;
  if (typeof value === 'object' && value !== null) {
    return Object.fromEntries(
      Object.entries(value).map(([key, item]) => [
        storableText(key),
        storableValue(item as unknown),
      ]),
    ) as T;
  }
  return value;
}
