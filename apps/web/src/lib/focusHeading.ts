/** Moves the focus to the page's title after what was pressed has gone, as a new page does. */
export function focusHeading(): void {
  requestAnimationFrame(() => {
    const heading = document.querySelector<HTMLElement>('main h1');
    if (heading === null) return;
    heading.setAttribute('tabindex', '-1');
    heading.focus();
  });
}
