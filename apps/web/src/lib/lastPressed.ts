/**
 * What was pressed last. Safari does not give the focus to a button that is tapped or clicked: it
 * goes to whatever around it can have it, often <main>. So document.activeElement alone cannot tell
 * a dialog where to put the focus back.
 */
let pressed: HTMLElement | null = null;

if (typeof document !== 'undefined') {
  document.addEventListener(
    'click',
    (event) => {
      const target = event.target instanceof Element ? event.target : null;
      pressed = target?.closest<HTMLElement>('button, a[href], summary, [role="button"]') ?? null;
    },
    { capture: true },
  );
}

/** The element with the focus, or what was pressed inside it. */
export function focusedOrPressed(): Element | null {
  const focused = document.activeElement;
  return pressed?.isConnected === true && focused?.contains(pressed) === true ? pressed : focused;
}
