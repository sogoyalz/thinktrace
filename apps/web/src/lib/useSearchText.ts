/**
 * What is typed in a search box whose search is kept in the address. Typing is the learner's own
 * until they search. When the search itself changes, as with Back and Forward, the box follows, so
 * it never shows other words than the list below it was made for.
 */
import { useState } from 'react';

export function useSearchText(asked: string) {
  const [text, setText] = useState(asked);
  const [followed, setFollowed] = useState(asked);
  if (asked !== followed) {
    setFollowed(asked);
    setText(asked);
  }
  return [text, setText] as const;
}
